from datetime import UTC, datetime, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import salicru_equinox
from custom_components.salicru_equinox.api import SalicruConnectionError
from custom_components.salicru_equinox.const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_PLANT_ID,
    DOMAIN,
)

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")

PLANT_ID = 123
UNIQUE_ID = f"{PLANT_ID}_plant_connected"
INVERTER_SERIAL = "SN0000000000"
INVERTER_MODEL = "EQX2 6002-T"
DEVICE_IOT_ID = "IOT0000000001"
DEVICE_FIRMWARE = "1.2.3"


def _timestamp_ms(offset: timedelta = timedelta(seconds=-60)) -> int:
    return int((datetime.now(UTC) + offset).timestamp() * 1000)


def _real_time(**overrides) -> dict:
    payload = {
        "timestamp": _timestamp_ms(),
        "isUpdated": True,
        "inverterAlarms": [],
        "invertersProps": [
            {"serialNumber": INVERTER_SERIAL, "outputPower": 1.73},
        ],
    }
    payload.update(overrides)
    return payload


def _device(**overrides) -> dict:
    payload = {
        "iotId": DEVICE_IOT_ID,
        "status": "CONNECTED",
        "firmware": DEVICE_FIRMWARE,
        "inverters": [{"sn": INVERTER_SERIAL, "model": INVERTER_MODEL}],
    }
    payload.update(overrides)
    return payload


def _plant(**overrides) -> dict:
    payload = {
        "status": "NORMAL",
        "devices": [_device()],
    }
    payload.update(overrides)
    return payload


class FakeClient:
    def __init__(self, real_time=None, plant=None, reauth=None):
        self._real_time = list(real_time if real_time is not None else [_real_time()])
        self._plant = list(plant if plant is not None else [_plant()])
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


async def _setup_entry(hass: HomeAssistant, monkeypatch, *, real_time=None, plant=None):
    client = FakeClient(real_time=real_time, plant=plant)
    monkeypatch.setattr(
        salicru_equinox, "SalicruEquinoxApiClient", lambda email, password: client
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home Plant",
        data={
            CONF_EMAIL: "user@example.com",
            CONF_PASSWORD: "secret",
            CONF_PLANT_ID: PLANT_ID,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id) is True
    await hass.async_block_till_done()
    return entry, client


async def _unload_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id) is True
    await hass.async_block_till_done()


def _entity_id(hass: HomeAssistant) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, UNIQUE_ID
    )


def _state(hass: HomeAssistant):
    entity_id = _entity_id(hass)
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    return state


async def test_on_with_single_connected_device(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)

    assert _state(hass).state == "on"

    await _unload_entry(hass, entry)


async def test_on_with_two_connected_devices(hass, monkeypatch):
    plant = _plant(
        devices=[
            _device(iotId="IOT0000000001"),
            _device(
                iotId="IOT0000000002",
                inverters=[{"sn": "SN0000000002", "model": INVERTER_MODEL}],
            ),
        ]
    )
    entry, _ = await _setup_entry(hass, monkeypatch, plant=[plant])

    assert _state(hass).state == "on"

    await _unload_entry(hass, entry)


@pytest.mark.parametrize(
    "failing_device",
    [
        _device(
            iotId="IOT0000000002",
            status="DISCONNECTED",
            inverters=[{"sn": "SN0000000002", "model": INVERTER_MODEL}],
        ),
        _device(
            iotId="IOT0000000002",
            status="OFFLINE",
            inverters=[{"sn": "SN0000000002", "model": INVERTER_MODEL}],
        ),
        _device(
            iotId="IOT0000000002",
            status=None,
            inverters=[{"sn": "SN0000000002", "model": INVERTER_MODEL}],
        ),
        {
            "iotId": "IOT0000000002",
            "firmware": DEVICE_FIRMWARE,
            "inverters": [],
        },
    ],
    ids=["disconnected", "offline", "null-status", "missing-status"],
)
async def test_off_when_any_device_not_connected(
    hass, monkeypatch, failing_device
):
    plant = _plant(
        devices=[
            _device(iotId="IOT0000000001"),
            failing_device,
        ]
    )
    entry, _ = await _setup_entry(hass, monkeypatch, plant=[plant])

    assert _state(hass).state == "off"

    await _unload_entry(hass, entry)


@pytest.mark.parametrize(
    "plant",
    [
        _plant(devices=[]),
        _plant(devices=None),
        {"status": "NORMAL"},
    ],
    ids=["empty", "null", "missing"],
)
async def test_off_when_plant_has_no_devices(hass, monkeypatch, plant):
    entry, _ = await _setup_entry(hass, monkeypatch, plant=[plant])

    assert _state(hass).state == "off"

    await _unload_entry(hass, entry)


async def test_off_and_available_when_timestamp_stale(hass, monkeypatch):
    real_time = _real_time(timestamp=_timestamp_ms(timedelta(hours=-3)))
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    state = _state(hass)
    assert state.state == "off"
    assert state.state != "unavailable"

    await _unload_entry(hass, entry)


@pytest.mark.parametrize(
    "real_time",
    [
        _real_time(timestamp=None),
        {"isUpdated": True, "inverterAlarms": []},
    ],
    ids=["null", "missing"],
)
async def test_off_and_available_when_timestamp_unusable(
    hass, monkeypatch, real_time
):
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    state = _state(hass)
    assert state.state == "off"
    assert state.state != "unavailable"

    await _unload_entry(hass, entry)


async def test_unavailable_after_failed_refresh(hass, monkeypatch):
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(), SalicruConnectionError("network")],
        plant=[_plant()],
    )

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    assert _state(hass).state == "unavailable"

    await _unload_entry(hass, entry)


async def test_on_with_warning_plant_and_heartbeat_no_alarms(hass, monkeypatch):
    device = _device(status="CONNECTED", hasHeartbeat=True)
    plant = _plant(status="WARNING", devices=[device])
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(inverterAlarms=[])],
        plant=[plant],
    )

    assert _state(hass).state == "on"

    await _unload_entry(hass, entry)


async def test_metadata_and_plant_device_binding(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)

    state = _state(hass)
    assert state.attributes["device_class"] == "connectivity"

    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(state.entity_id)
    assert entity_entry is not None
    assert entity_entry.unique_id == UNIQUE_ID

    device_entry = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, str(PLANT_ID)), entry.entry_id
    )
    assert device_entry is not None
    assert entity_entry.device_id == device_entry.id
    assert device_entry.name == "Home Plant"
    assert device_entry.manufacturer == "Salicru"
    assert device_entry.model == INVERTER_MODEL
    assert device_entry.sw_version == DEVICE_FIRMWARE
    assert device_entry.serial_number == DEVICE_IOT_ID

    await _unload_entry(hass, entry)


async def test_entity_name_resolves_from_translations(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)

    state = _state(hass)
    entity_entry = er.async_get(hass).async_get(state.entity_id)
    assert entity_entry is not None
    assert entity_entry.original_name == "Plant connected"
    assert "Plant connected" in state.attributes["friendly_name"]

    await _unload_entry(hass, entry)
