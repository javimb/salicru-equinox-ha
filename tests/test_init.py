from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import salicru_equinox
from custom_components.salicru_equinox.api import SalicruAuthError, SalicruConnectionError
from custom_components.salicru_equinox.const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_PLANT_ID,
    CONF_POLL_INTERVAL,
    DOMAIN,
)

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")

REAL_TIME_PAYLOAD = {"dailyGeneration": 6.4, "timestamp": 1798375990724}
PLANT_PAYLOAD = {"status": "NORMAL"}


class FakeClient:
    def __init__(self, real_time=None, plant=None, reauth=None):
        self._real_time = list(real_time if real_time is not None else [REAL_TIME_PAYLOAD])
        self._plant = list(plant if plant is not None else [PLANT_PAYLOAD])
        self._reauth = list(reauth if reauth is not None else [None])
        self.calls = []
        self.closed = False

    @staticmethod
    def _resolve(outcomes):
        result = outcomes.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result

    async def get_real_time(self, plant_id):
        self.calls.append(("get_real_time", plant_id))
        return self._resolve(self._real_time)

    async def get_plant(self, plant_id):
        self.calls.append(("get_plant", plant_id))
        return self._resolve(self._plant)

    async def reauthenticate(self):
        self.calls.append(("reauthenticate",))
        return self._resolve(self._reauth)

    async def close(self):
        self.calls.append(("close",))
        self.closed = True


def _make_entry(hass: HomeAssistant, options=None) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_EMAIL: "user@example.com",
            CONF_PASSWORD: "secret",
            CONF_PLANT_ID: 123,
        },
        options=options or {},
    )
    entry.add_to_hass(hass)
    return entry


def _patch_client(monkeypatch, client: FakeClient) -> None:
    monkeypatch.setattr(
        salicru_equinox, "SalicruEquinoxApiClient", lambda email, password: client
    )


async def test_setup_loads_entry_with_coordinator_and_platforms(hass, monkeypatch):
    client = FakeClient()
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.client is client
    assert entry.runtime_data.data.daily_generation == 6.4
    assert client.calls.count(("get_real_time", 123)) == 1
    assert client.calls.count(("get_plant", 123)) == 1
    assert client.closed is False

    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()


async def test_setup_auth_failure_closes_client_and_does_not_load(hass, monkeypatch):
    client = FakeClient(
        real_time=[SalicruAuthError("401")],
        reauth=[SalicruAuthError("401")],
    )
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is False
    await hass.async_block_till_done()

    assert client.closed is True
    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_setup_connection_failure_closes_client_and_retries(hass, monkeypatch):
    client = FakeClient(real_time=[SalicruConnectionError("network")])
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is False
    await hass.async_block_till_done()

    assert client.closed is True
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload_closes_client_and_shuts_down_coordinator(hass, monkeypatch):
    client = FakeClient()
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED
    assert client.closed is True
    assert coordinator._shutdown_requested is True
    assert coordinator._unsub_refresh is None


async def test_setup_forward_failure_closes_client_and_shuts_down_coordinator(
    hass, monkeypatch
):
    client = FakeClient()
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)
    original = hass.config_entries.async_forward_entry_setups

    async def _fail_forward(entry, platforms):
        raise RuntimeError("forward failed")

    monkeypatch.setattr(
        hass.config_entries, "async_forward_entry_setups", _fail_forward
    )
    try:
        assert await hass.config_entries.async_setup(entry.entry_id) is False
        await hass.async_block_till_done()
    finally:
        monkeypatch.setattr(
            hass.config_entries, "async_forward_entry_setups", original
        )

    assert client.closed is True
    assert entry.runtime_data._shutdown_requested is True
    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_unload_platform_failure_keeps_coordinator_and_client(
    hass, monkeypatch
):
    client = FakeClient()
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    original = hass.config_entries.async_unload_platforms

    async def _fail_unload(entry, platforms):
        return False

    monkeypatch.setattr(hass.config_entries, "async_unload_platforms", _fail_unload)
    try:
        assert await salicru_equinox.async_unload_entry(hass, entry) is False

        assert entry.state is ConfigEntryState.LOADED
        assert client.closed is False
        assert coordinator._shutdown_requested is False
    finally:
        monkeypatch.setattr(
            hass.config_entries, "async_unload_platforms", original
        )

    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()


async def test_options_update_applies_interval_and_refreshes(hass, monkeypatch):
    client = FakeClient(
        real_time=[REAL_TIME_PAYLOAD, REAL_TIME_PAYLOAD],
        plant=[PLANT_PAYLOAD, PLANT_PAYLOAD],
    )
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert client.calls.count(("get_real_time", 123)) == 1

    hass.config_entries.async_update_entry(entry, options={CONF_POLL_INTERVAL: 120})
    await hass.async_block_till_done()

    assert coordinator.update_interval == timedelta(seconds=120)
    assert client.calls.count(("get_real_time", 123)) == 2
    assert client.calls.count(("get_plant", 123)) == 2

    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()


async def test_options_update_clamps_interval(hass, monkeypatch):
    client = FakeClient(
        real_time=[REAL_TIME_PAYLOAD, REAL_TIME_PAYLOAD],
        plant=[PLANT_PAYLOAD, PLANT_PAYLOAD],
    )
    _patch_client(monkeypatch, client)
    entry = _make_entry(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()
    coordinator = entry.runtime_data

    hass.config_entries.async_update_entry(entry, options={CONF_POLL_INTERVAL: 30})
    await hass.async_block_till_done()

    assert coordinator.update_interval == timedelta(seconds=60)

    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()
