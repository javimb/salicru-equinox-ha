"""Tests for the manual live smoke-test script."""

from __future__ import annotations

import base64
import json
import os
import time
from datetime import UTC, datetime, timedelta

import pytest
from aioresponses import CallbackResult

from custom_components.salicru_equinox.api import (
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruPlantError,
)
from custom_components.salicru_equinox.const import API_URL, BASE_URL
from scripts import smoke_test

CSRF_URL = f"{BASE_URL}/api/auth/csrf"
LOGIN_URL = f"{BASE_URL}/api/auth/callback/credentials"
PLANT_ID = 123
PLANT_URL = f"{API_URL}/plants/{PLANT_ID}"
REAL_TIME_URL = f"{API_URL}/plants/{PLANT_ID}/realTime"
BAD_PLANT_URL = f"{API_URL}/plants/{PLANT_ID + 1_000_000_000}"


def _make_jwt(exp: float) -> str:
    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).decode().rstrip("=")

    header = b64(b'{"alg":"RS256","typ":"JWT"}')
    payload = b64(json.dumps({"exp": exp}).encode())
    return f"{header}.{payload}.signature"


def _timestamp_ms(offset: timedelta = timedelta(seconds=-10)) -> int:
    return int((datetime.now(UTC) + offset).timestamp() * 1000)


def _real_time(timestamp_ms: int) -> dict:
    return {
        "timestamp": timestamp_ms,
        "isUpdated": True,
        "dailyGeneration": 6.4,
        "dailyConsumption": 4.2,
        "selfConsumption": 1.8,
        "importEnergy": 2.5,
        "exportEnergy": 3.1,
        "powerDailyGeneration": 1.73,
        "powerDailyConsumption": 0.8,
        "powerSelfConsumption": 0.5,
        "gridPower": -1.15,
        "inverterAlarms": [],
        "errorMessages": "[]",
        "invertersProps": [
            {"serialNumber": "SN0000000000", "outputPower": 1.73},
        ],
    }


def _plant() -> dict:
    return {
        "name": "Casa",
        "status": "NORMAL",
        "owner": {"email": "private-owner@example.com"},
        "address": "1 Private Street",
        "devices": [
            {
                "iotId": "IOT0000000001",
                "status": "CONNECTED",
                "firmware": "1.2.3",
                "inverters": [
                    {"sn": "SN0000000000", "model": "EQX2 6002-T"},
                ],
            }
        ],
    }


def _route_live_flow(aioresponses, *, timestamp_ms: int) -> dict:
    """Register auth and API responses for a full smoke-test run."""
    tokens = [_make_jwt(time.time() + 3600), _make_jwt(time.time() + 7200)]
    state = {"logins": 0}

    def login_cb(url, **kwargs):
        token = tokens[state["logins"]]
        state["logins"] += 1
        return CallbackResult(
            status=200, headers={"Set-Cookie": f"raw-token={token}; Path=/"}
        )

    aioresponses.get(CSRF_URL, payload={"csrfToken": "csrf-abc"}, repeat=True)
    aioresponses.post(LOGIN_URL, callback=login_cb, repeat=True)
    aioresponses.get(PLANT_URL, payload=_plant(), repeat=True)
    aioresponses.get(REAL_TIME_URL, payload=_real_time(timestamp_ms), repeat=True)
    aioresponses.get(BAD_PLANT_URL, status=404)
    return {"state": state, "tokens": tokens}


@pytest.fixture
def smoke_env(monkeypatch, tmp_path):
    monkeypatch.setattr(smoke_test, "ENV_LOCAL_PATH", tmp_path / ".env.local")
    monkeypatch.setenv("SALICRU_EMAIL", "smoke-user@example.com")
    monkeypatch.setenv("SALICRU_PASSWORD", "super-secret-pw")
    monkeypatch.setenv("SALICRU_PLANT_ID", str(PLANT_ID))


async def test_run_exercises_live_flow_and_sanitizes_output(
    aioresponses, capsys, smoke_env
):
    routes = _route_live_flow(aioresponses, timestamp_ms=_timestamp_ms())

    failures = await smoke_test._run()

    out = capsys.readouterr().out
    assert failures == 0
    assert routes["state"]["logins"] == 2
    assert "[FAIL]" not in out
    assert "summary: " in out and "0 failed" in out
    assert "plant: name='Casa' status='NORMAL'" in out
    assert "realTime: dailyGeneration=6.4" in out
    assert "entities:" in out
    assert "[ok] config flow schema" in out
    for secret in (
        "smoke-user@example.com",
        "super-secret-pw",
        "private-owner@example.com",
        "1 Private Street",
        *routes["tokens"],
    ):
        assert secret not in out


async def test_run_reads_credentials_from_env_local(
    aioresponses, capsys, monkeypatch, tmp_path
):
    env_file = tmp_path / ".env.local"
    env_file.write_text(
        "SALICRU_EMAIL=file-user@example.com\n"
        "SALICRU_PASSWORD=file-secret\n"
        "SALICRU_PLANT_ID=123\n"
    )
    monkeypatch.setattr(smoke_test, "ENV_LOCAL_PATH", env_file)
    for name in ("SALICRU_EMAIL", "SALICRU_PASSWORD", "SALICRU_PLANT_ID"):
        monkeypatch.delenv(name, raising=False)
    _route_live_flow(aioresponses, timestamp_ms=_timestamp_ms())

    failures = await smoke_test._run()

    out = capsys.readouterr().out
    assert failures == 0
    assert "file-user@example.com" not in out
    assert "file-secret" not in out


async def test_run_reports_stale_live_sample_as_failure(
    aioresponses, capsys, smoke_env
):
    stale_ts = _timestamp_ms(timedelta(hours=-3))
    _route_live_flow(aioresponses, timestamp_ms=stale_ts)

    failures = await smoke_test._run()

    out = capsys.readouterr().out
    assert failures >= 1
    assert "[FAIL] sample freshness" in out


def _fake_run(result: int | None = None, exc: BaseException | None = None):
    async def _run():
        if exc is not None:
            raise exc
        assert result is not None
        return result

    return _run


def test_main_returns_success_when_no_checks_fail(monkeypatch):
    monkeypatch.setattr(smoke_test, "_run", _fake_run(0))
    assert smoke_test.main() == 0


def test_main_returns_check_failure_code(monkeypatch):
    monkeypatch.setattr(smoke_test, "_run", _fake_run(2))
    assert smoke_test.main() == 3


@pytest.mark.parametrize(
    "error",
    [
        SalicruAuthError("bad auth"),
        SalicruPlantError("bad plant"),
        SalicruConnectionError("bad connection"),
        SalicruApiError("api error"),
    ],
)
def test_main_maps_api_errors_to_exit_1(monkeypatch, error):
    monkeypatch.setattr(smoke_test, "_run", _fake_run(exc=error))
    assert smoke_test.main() == 1


def test_plant_id_rejects_invalid_values(monkeypatch):
    monkeypatch.setenv("SALICRU_PLANT_ID", "abc")
    with pytest.raises(SystemExit) as excinfo:
        smoke_test._plant_id()
    assert excinfo.value.code == 2

    monkeypatch.setenv("SALICRU_PLANT_ID", "0")
    with pytest.raises(SystemExit) as excinfo:
        smoke_test._plant_id()
    assert excinfo.value.code == 2


def test_load_env_local_reads_values_without_overriding_env(
    tmp_path, monkeypatch
):
    env_file = tmp_path / ".env.local"
    env_file.write_text(
        "# local credentials\n"
        'SALICRU_EMAIL="file-user@example.com"\n'
        "export SALICRU_PASSWORD='file-secret'\n"
        "SALICRU_PLANT_ID=456\n"
    )
    monkeypatch.setattr(smoke_test, "ENV_LOCAL_PATH", env_file)
    monkeypatch.setenv("SALICRU_EMAIL", "env-user@example.com")
    monkeypatch.delenv("SALICRU_PASSWORD", raising=False)
    monkeypatch.delenv("SALICRU_PLANT_ID", raising=False)

    smoke_test._load_env_local()

    assert os.environ["SALICRU_EMAIL"] == "env-user@example.com"
    assert os.environ["SALICRU_PASSWORD"] == "file-secret"
    assert os.environ["SALICRU_PLANT_ID"] == "456"


def test_load_env_local_missing_file_is_ignored(tmp_path, monkeypatch):
    monkeypatch.setattr(smoke_test, "ENV_LOCAL_PATH", tmp_path / ".env.local")
    monkeypatch.delenv("SALICRU_EMAIL", raising=False)
    smoke_test._load_env_local()
    assert "SALICRU_EMAIL" not in os.environ


def test_load_env_local_ignores_malformed_line(tmp_path, monkeypatch, capsys):
    env_file = tmp_path / ".env.local"
    env_file.write_text("not-an-assignment\nSALICRU_EMAIL=ok@example.com\n")
    monkeypatch.setattr(smoke_test, "ENV_LOCAL_PATH", env_file)
    monkeypatch.delenv("SALICRU_EMAIL", raising=False)

    smoke_test._load_env_local()

    assert os.environ["SALICRU_EMAIL"] == "ok@example.com"
    assert "malformed line 1" in capsys.readouterr().err
