#!/usr/bin/env python3
"""Manual smoke test for the Salicru EQUINOX integration.

Runs a live NextAuth login and data fetch against the cloud API, then feeds the
real payloads through the integration's parsing, sensor, binary-sensor, and
availability layer. It also checks the client's error mapping offline.

Credentials are read from ``SALICRU_EMAIL``, ``SALICRU_PASSWORD`` and
``SALICRU_PLANT_ID`` environment variables. An optional repo-root
``.env.local`` file is loaded first; existing environment variables take
precedence. ``.env.local`` is gitignored — start from
``.env.local.example``.

Prints a small, sanitised summary and per-check results — never the password,
the ``raw-token``, tokens, owner email/address, serial numbers, or full
response bodies (the payloads contain PII such as the owner email and address).

What it exercises:

* ``api.py``: CSRF + login, authenticated GETs, session reuse, forced
  reauthentication, plant-error mapping, and connection-error mapping.
* ``coordinator.py``: ``SalicruEquinoxData.from_payloads``, staleness, and
  ``resolve_poll_interval``.
* ``config_flow.py``: the ``plant_id`` input schema (strip, coerce, positive).
* ``sensor.py`` / ``binary_sensor.py``: ``build_entities``, sensor values,
  the availability truth table for fresh/stale/failed refreshes, and the
  ``plant_connected`` binary sensor.

Requires the test virtualenv from ``requirements_test.txt`` (aiohttp + Home
Assistant). Usage (from the repo root):

  cp .env.local.example .env.local   # edit it; gitignored
  .venv/bin/python scripts/smoke_test.py

Or pass the variables inline (they override ``.env.local``):

  SALICRU_EMAIL=you@example.com \
  SALICRU_PASSWORD='...' \
  SALICRU_PLANT_ID=123 \
  .venv/bin/python scripts/smoke_test.py

The Plant ID is the number in the web URL:
  https://equinox.salicru.com/plant/<plant_id>/measures

Exit codes: 0 success, 1 API error (auth / connection / plant), 2 usage error,
3 failed validation check.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

# Make the repo root importable so `custom_components` resolves no matter the CWD.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import probatio

import custom_components.salicru_equinox.api as api_module  # noqa: E402
from custom_components.salicru_equinox.api import (  # noqa: E402
    RELOGIN_MARGIN_SECONDS,
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruEquinoxApiClient,
    SalicruPlantError,
)
from custom_components.salicru_equinox.binary_sensor import (  # noqa: E402
    PlantConnectedBinarySensor,
)
from custom_components.salicru_equinox.config_flow import (  # noqa: E402
    STEP_USER_DATA_SCHEMA,
)
from custom_components.salicru_equinox.const import (  # noqa: E402
    CONF_POLL_INTERVAL,
    MIN_POLL_INTERVAL,
    POLL_INTERVAL,
    STALE_THRESHOLD,
)
from custom_components.salicru_equinox.coordinator import (  # noqa: E402
    SalicruEquinoxData,
    resolve_poll_interval,
)
from custom_components.salicru_equinox.sensor import (  # noqa: E402
    SalicruInverterPowerSensor,
    build_entities,
)

USAGE = (
    "usage: SALICRU_EMAIL=... SALICRU_PASSWORD=... SALICRU_PLANT_ID=<id> "
    "python scripts/smoke_test.py"
)

ENV_LOCAL_PATH = Path(__file__).resolve().parents[1] / ".env.local"

FIXED_SENSOR_KEYS = frozenset(
    (
        "plant_power",
        "daily_generation",
        "daily_consumption",
        "import_energy",
        "export_energy",
        "self_consumption",
        "grid_power",
        "plant_demand",
        "alarm_count",
        "alarms",
        "plant_status",
        "last_update",
    )
)
DIAGNOSTIC_KEYS = frozenset(("alarm_count", "alarms", "plant_status"))
STALENESS_SENSITIVE_KEYS = FIXED_SENSOR_KEYS - DIAGNOSTIC_KEYS
# Unreachable local address for the offline connection-error check.
UNREACHABLE_URL = "http://127.0.0.1:1"


class _Checks:
    """Collect PASS/FAIL validation checks and print them at the end."""

    def __init__(self) -> None:
        self._results: list[tuple[str, bool, str]] = []
        self._passed = 0
        self._failed = 0

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        result = bool(ok)
        self._results.append((name, result, detail))
        if result:
            self._passed += 1
        else:
            self._failed += 1
        return result

    def report(self) -> int:
        for name, ok, detail in self._results:
            tag = "[ok]" if ok else "[FAIL]"
            line = f"{tag} {name}"
            if detail:
                line += f": {detail}"
            print(line)
        print(f"summary: {self._passed} passed, {self._failed} failed")
        return self._failed


def _load_env_local(path: Path | None = None) -> None:
    """Load ``KEY=VALUE`` pairs from ``.env.local`` without overriding env."""
    env_path = path if path is not None else ENV_LOCAL_PATH
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    except OSError as exc:
        print(
            f"warning: cannot read {env_path.name}: {exc}",
            file=sys.stderr,
        )
        return
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line.removeprefix("export ").strip()
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or not key:
            print(
                f"warning: ignoring malformed line {line_number} in {env_path.name}",
                file=sys.stderr,
            )
            continue
        value = value.strip()
        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in ("'", '"')
        ):
            value = value[1:-1]
        if key not in os.environ:
            os.environ[key] = value


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"error: missing environment variable {name}\n{USAGE}", file=sys.stderr)
        raise SystemExit(2)
    return value


def _plant_id() -> int:
    raw = _required_env("SALICRU_PLANT_ID")
    try:
        plant_id = int(raw)
    except ValueError:
        print(
            f"error: SALICRU_PLANT_ID must be a positive integer, got {raw!r}",
            file=sys.stderr,
        )
        raise SystemExit(2)
    if plant_id <= 0:
        print(f"error: SALICRU_PLANT_ID must be positive, got {plant_id}", file=sys.stderr)
        raise SystemExit(2)
    return plant_id


def _field_age(data: SalicruEquinoxData, now: datetime) -> float | None:
    if data.timestamp is None:
        return None
    return (now - data.timestamp).total_seconds()


def _expected_inverter_sensor_count(data: SalicruEquinoxData) -> int:
    """Mirror ``build_entities`` inverter matching to check the inventory."""
    count = 0
    index = 0
    for device in data.devices:
        for inverter in device.inverters:
            matched = any(
                inverter.sn is not None and prop.serial_number == inverter.sn
                for prop in data.inverters_props
            ) or 0 <= index < len(data.inverters_props)
            if matched:
                count += 1
            index += 1
    return count


async def _run() -> int:
    _load_env_local()
    email = _required_env("SALICRU_EMAIL")
    password = _required_env("SALICRU_PASSWORD")
    plant_id = _plant_id()
    checks = _Checks()

    client = SalicruEquinoxApiClient(email=email, password=password)
    try:
        plant = await client.get_plant(plant_id)
        checks.check(
            "plant endpoint",
            isinstance(plant, dict),
            f"type={type(plant).__name__}",
        )
        real_time = await client.get_real_time(plant_id)
        checks.check(
            "real-time endpoint",
            isinstance(real_time, dict),
            f"type={type(real_time).__name__}",
        )

        token1 = client._token()
        exp1 = client._token_exp()
        now = time.time()
        checks.check(
            "auth token",
            bool(token1) and exp1 is not None and exp1 > now,
            f"JWT exp in {int(exp1 - now)}s"
            if exp1 is not None
            else "missing or invalid JWT exp",
        )

        real_time_again = await client.get_real_time(plant_id)
        token_after_reuse = client._token()
        reuse_expected = (
            exp1 is not None and exp1 - time.time() > RELOGIN_MARGIN_SECONDS
        )
        if reuse_expected:
            checks.check(
                "session reuse",
                token_after_reuse == token1 and isinstance(real_time_again, dict),
                "token reused across requests",
            )
        else:
            checks.check(
                "session reuse",
                isinstance(real_time_again, dict),
                "token renewed near expiry",
            )

        await client.reauthenticate()
        token2 = client._token()
        exp2 = client._token_exp()
        now = time.time()
        checks.check(
            "reauthentication",
            bool(token2) and exp2 is not None and exp2 > now,
            f"fresh JWT exp in {int(exp2 - now)}s"
            if exp2 is not None
            else "missing or invalid JWT exp",
        )
        real_time_after = await client.get_real_time(plant_id)
        plant_after = await client.get_plant(plant_id)
        checks.check(
            "post-reauthentication fetch",
            isinstance(real_time_after, dict) and isinstance(plant_after, dict),
            "realTime and plant endpoints OK",
        )

        try:
            await client.get_plant(plant_id + 1_000_000_000)
        except SalicruPlantError:
            checks.check("inaccessible plant error mapping", True, "SalicruPlantError")
        except SalicruApiError as exc:
            checks.check(
                "inaccessible plant error mapping",
                False,
                f"got {type(exc).__name__} instead of SalicruPlantError",
            )
        else:
            checks.check(
                "inaccessible plant error mapping",
                False,
                "request unexpectedly succeeded",
            )
    finally:
        await client.close()

    # Offline connection-error check uses a temporary unreachable base URL.
    original_base = api_module.BASE_URL
    original_api = api_module.API_URL
    bad_client: SalicruEquinoxApiClient | None = None
    try:
        api_module.BASE_URL = UNREACHABLE_URL
        api_module.API_URL = UNREACHABLE_URL
        bad_client = SalicruEquinoxApiClient(email=email, password=password)
        try:
            await bad_client.get_plant(plant_id)
        except SalicruConnectionError:
            checks.check("connection error mapping", True, "SalicruConnectionError")
        except SalicruApiError as exc:
            checks.check(
                "connection error mapping",
                False,
                f"got {type(exc).__name__} instead of SalicruConnectionError",
            )
        else:
            checks.check(
                "connection error mapping",
                False,
                "request unexpectedly succeeded",
            )
    finally:
        api_module.BASE_URL = original_base
        api_module.API_URL = original_api
        if bad_client is not None:
            await bad_client.close()

    plant_payload = plant if isinstance(plant, dict) else {}
    real_time_payload = real_time if isinstance(real_time, dict) else {}
    data = SalicruEquinoxData.from_payloads(plant_id, real_time_payload, plant_payload)

    now_dt = datetime.now(UTC)
    age = _field_age(data, now_dt)
    fresh = not data.is_stale(now_dt)
    checks.check(
        "sample freshness",
        data.timestamp is not None and fresh,
        f"age={age:.1f}s"
        if age is not None
        else "missing sample timestamp",
    )

    numeric_values = {
        "dailyGeneration": data.daily_generation,
        "dailyConsumption": data.daily_consumption,
        "selfConsumption": data.self_consumption,
        "importEnergy": data.import_energy,
        "exportEnergy": data.export_energy,
        "powerDailyGeneration": data.power_daily_generation,
        "powerDailyConsumption": data.power_daily_consumption,
        "powerSelfConsumption": data.power_self_consumption,
        "gridPower": data.grid_power,
    }
    missing_fields = [name for name, value in numeric_values.items() if value is None]
    checks.check(
        "parsed numeric fields",
        not missing_fields,
        f"present={len(numeric_values) - len(missing_fields)}/{len(numeric_values)}"
        + (f" missing={missing_fields}" if missing_fields else ""),
    )

    checks.check(
        "plant status parsed",
        isinstance(data.plant_status, str) and bool(data.plant_status),
        f"status={data.plant_status!r}",
    )

    raw_alarms = real_time_payload.get("inverterAlarms")
    expected_alarm_count = len(raw_alarms) if isinstance(raw_alarms, list) else 0
    checks.check(
        "alarm parsing",
        len(data.inverter_alarms) == expected_alarm_count,
        f"count={len(data.inverter_alarms)}",
    )

    raw_devices = plant_payload.get("devices")
    expected_device_count = len(raw_devices) if isinstance(raw_devices, list) else 0
    raw_props = real_time_payload.get("invertersProps")
    expected_props_count = len(raw_props) if isinstance(raw_props, list) else 0
    checks.check(
        "devices and inverters parsed",
        len(data.devices) == expected_device_count
        and len(data.inverters_props) == expected_props_count,
        f"devices={len(data.devices)} invertersProps={len(data.inverters_props)}",
    )

    checks.check(
        "poll interval options",
        resolve_poll_interval({}) == POLL_INTERVAL
        and resolve_poll_interval({CONF_POLL_INTERVAL: 5}) == MIN_POLL_INTERVAL
        and resolve_poll_interval({CONF_POLL_INTERVAL: "bad"}) == POLL_INTERVAL
        and resolve_poll_interval({CONF_POLL_INTERVAL: True}) == POLL_INTERVAL,
        f"default={POLL_INTERVAL}s min={MIN_POLL_INTERVAL}s",
    )

    def _schema_rejects(payload: dict[str, object]) -> bool:
        try:
            STEP_USER_DATA_SCHEMA(payload)
        except probatio.Invalid:
            return True
        return False

    checks.check(
        "config flow schema",
        STEP_USER_DATA_SCHEMA(
            {"email": email, "password": password, "plant_id": f" {plant_id} "}
        )
        == {"email": email, "password": password, "plant_id": plant_id}
        and _schema_rejects(
            {"email": email, "password": password, "plant_id": "0"}
        )
        and _schema_rejects(
            {"email": email, "password": password, "plant_id": "not-an-int"}
        ),
        "plant_id strips and coerces; rejects non-positive and non-integer",
    )

    empty = SalicruEquinoxData.from_payloads(plant_id, {}, {})
    checks.check(
        "defensive empty payload parsing",
        empty.timestamp is None
        and empty.is_stale()
        and all(getattr(empty, attr) is None for attr in (
            "daily_generation",
            "daily_consumption",
            "self_consumption",
            "import_energy",
            "export_energy",
            "power_daily_generation",
            "power_daily_consumption",
            "power_self_consumption",
            "grid_power",
        ))
        and empty.inverter_alarms == []
        and empty.error_messages == []
        and empty.devices == []
        and empty.inverters_props == [],
        "no exception; scalars None and collections empty",
    )

    # Print a sanitised summary before running through the entity layer.
    plant_name = plant_payload.get("name")
    device_statuses = [device.status for device in data.devices]
    connected_now = bool(data.devices) and all(
        device.status == "CONNECTED" for device in data.devices
    )
    inverter_count = sum(len(device.inverters) for device in data.devices)
    models = sorted(
        {
            inverter.model
            for device in data.devices
            for inverter in device.inverters
            if inverter.model
        }
    )
    firmwares = sorted({device.firmware for device in data.devices if device.firmware})

    print(
        f"plant: name={plant_name!r} status={data.plant_status!r} "
        f"devices={len(data.devices)} connected={connected_now}"
    )
    print(
        f"realTime: powerDailyGeneration={data.power_daily_generation!r} kW "
        f"gridPower={data.grid_power!r} kW"
    )
    timestamp_text = (
        f"{data.timestamp.isoformat()!r}" if data.timestamp else "None"
    )
    age_text = f"{age:.1f}s" if age is not None else "n/a"
    print(f"realTime: timestamp={timestamp_text} age={age_text}")
    print(
        f"realTime: dailyGeneration={data.daily_generation!r} kWh "
        f"dailyConsumption={data.daily_consumption!r} kWh "
        f"selfConsumption={data.self_consumption!r} kWh "
        f"importEnergy={data.import_energy!r} kWh "
        f"exportEnergy={data.export_energy!r} kWh"
    )
    print(
        f"realTime: powerDailyConsumption={data.power_daily_consumption!r} kW "
        f"powerSelfConsumption={data.power_self_consumption!r} kW "
        f"alarms={len(data.inverter_alarms)} "
        f"errorMessages={len(data.error_messages)}"
    )
    print(
        f"devices: statuses={device_statuses!r} inverters={inverter_count} "
        f"models={models!r} firmware={firmwares!r}"
    )

    # Entity layer without a running Home Assistant instance.
    entry_title = (
        plant_name
        if isinstance(plant_name, str) and plant_name.strip()
        else f"Salicru Equinox {plant_id}"
    )
    entry = SimpleNamespace(
        title=entry_title,
        data={"plant_id": plant_id},
        options={CONF_POLL_INTERVAL: POLL_INTERVAL},
        runtime_data=None,
    )
    coordinator = SimpleNamespace(
        plant_id=plant_id,
        entry=entry,
        data=data,
        last_update_success=True,
    )
    entry.runtime_data = coordinator
    entities = build_entities(entry, data)
    connected_sensor = PlantConnectedBinarySensor(coordinator)

    plant_entities = [
        entity
        for entity in entities
        if not isinstance(entity, SalicruInverterPowerSensor)
    ]
    inverter_entities = [
        entity
        for entity in entities
        if isinstance(entity, SalicruInverterPowerSensor)
    ]
    entities_by_key = {entity.translation_key: entity for entity in plant_entities}
    found_keys = set(entities_by_key)
    expected_inverter_entities = _expected_inverter_sensor_count(data)

    print(
        f"entities: {len(plant_entities)} plant sensors, "
        f"{len(inverter_entities)} inverter sensor(s), 1 binary sensor"
    )

    checks.check(
        "entity inventory",
        found_keys == FIXED_SENSOR_KEYS
        and len(inverter_entities) == expected_inverter_entities,
        f"plant={len(plant_entities)} inverter={len(inverter_entities)}",
    )

    device_info = entities_by_key["plant_power"].device_info
    device_ok = device_info.get("manufacturer") == "Salicru"
    if data.devices:
        first_device = data.devices[0]
        first_inverter = (
            first_device.inverters[0] if first_device.inverters else None
        )
        if first_inverter is not None and first_inverter.model:
            device_ok = device_ok and device_info.get("model") == first_inverter.model
        if first_device.firmware:
            device_ok = (
                device_ok and device_info.get("sw_version") == first_device.firmware
            )
    checks.check(
        "plant device info",
        device_ok,
        f"manufacturer={device_info.get('manufacturer')!r} "
        f"model={device_info.get('model')!r} "
        f"sw_version={device_info.get('sw_version')!r}",
    )

    values = [
        prop.output_power
        for prop in data.inverters_props
        if prop.output_power is not None
    ]
    plant_power_expected = (
        data.power_daily_generation
        if data.power_daily_generation is not None
        else (sum(values) if values else None)
    )
    expected_values = {
        "plant_power": plant_power_expected,
        "daily_generation": data.daily_generation,
        "daily_consumption": data.daily_consumption,
        "import_energy": data.import_energy,
        "export_energy": data.export_energy,
        "self_consumption": data.self_consumption,
        "grid_power": data.grid_power,
        "plant_demand": data.power_daily_consumption,
        "alarm_count": len(data.inverter_alarms),
        "alarms": (
            json.dumps(data.inverter_alarms, ensure_ascii=False)
            if data.inverter_alarms
            else None
        ),
        "plant_status": data.plant_status,
        "last_update": data.timestamp,
    }
    value_mismatches = [
        key
        for key, expected in expected_values.items()
        if entities_by_key[key].native_value != expected
    ]
    inverter_mismatches: list[str] = []
    for entity in inverter_entities:
        serial = entity.extra_state_attributes.get("serialNumber")
        prop = next(
            (
                item
                for item in data.inverters_props
                if item.serial_number == serial
            ),
            None,
        )
        if prop is None or entity.native_value != prop.output_power:
            inverter_mismatches.append(type(entity).__name__)
    checks.check(
        "entity values",
        not value_mismatches and not inverter_mismatches,
        f"plant mismatches={value_mismatches} inverter mismatches={inverter_mismatches}",
    )

    # Fresh/successful refresh: availability follows data freshness.
    expected_available = {
        key: (not data.is_stale()) if key in STALENESS_SENSITIVE_KEYS else True
        for key in FIXED_SENSOR_KEYS
    }
    availability_mismatches = [
        key
        for key in FIXED_SENSOR_KEYS
        if entities_by_key[key].available != expected_available[key]
    ]
    availability_mismatches.extend(
        "inverter_power"
        for entity in inverter_entities
        if entity.available != (not data.is_stale())
    )
    checks.check(
        "entity availability",
        not availability_mismatches,
        f"fresh={not data.is_stale()} mismatches={availability_mismatches}",
    )

    expected_connected = (
        not data.is_stale()
        and bool(data.devices)
        and all(device.status == "CONNECTED" for device in data.devices)
    )
    checks.check(
        "plant connected state",
        connected_sensor.is_on == expected_connected
        and connected_sensor.available is True,
        f"is_on={connected_sensor.is_on} devices={len(data.devices)}",
    )

    # Synthetic stale sample: measurements unavailable, diagnostics available,
    # plant_connected off but available.
    coordinator.data = replace(
        data,
        timestamp=datetime.now(UTC) - STALE_THRESHOLD - timedelta(seconds=1),
    )
    stale_data = coordinator.data
    stale_mismatches = [
        key
        for key in FIXED_SENSOR_KEYS
        if entities_by_key[key].available != (key in DIAGNOSTIC_KEYS)
    ]
    stale_mismatches.extend(
        "inverter_power"
        for entity in inverter_entities
        if entity.available != (not stale_data.is_stale())
    )
    checks.check(
        "stale sample availability",
        not stale_mismatches
        and connected_sensor.available is True
        and connected_sensor.is_on is False,
        f"mismatches={stale_mismatches} "
        f"plant_connected={connected_sensor.is_on}",
    )

    # Restore fresh data with a failed refresh: every entity unavailable.
    coordinator.data = data
    coordinator.last_update_success = False
    failed_ok = all(entity.available is False for entity in entities) and (
        connected_sensor.available is False
    )
    coordinator.last_update_success = True
    checks.check(
        "failed refresh availability",
        failed_ok,
        f"all {len(entities)} sensors + binary sensor unavailable",
    )

    return checks.report()


def main() -> int:
    try:
        failures = asyncio.run(_run())
    except SalicruAuthError as exc:
        print(f"auth failed: {exc}", file=sys.stderr)
        return 1
    except SalicruPlantError as exc:
        print(f"plant not accessible: {exc}", file=sys.stderr)
        return 1
    except SalicruConnectionError as exc:
        print(f"connection failed: {exc}", file=sys.stderr)
        return 1
    except SalicruApiError as exc:
        print(f"api error: {exc}", file=sys.stderr)
        return 1
    return 3 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
