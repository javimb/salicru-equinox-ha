import json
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
INVERTER_SERIAL = "SN0000000000"
INVERTER_MODEL = "EQX2 6002-T"
DEVICE_IOT_ID = "IOT0000000001"
DEVICE_FIRMWARE = "1.2.3"

MEASUREMENT_SENSORS = {
    "plant_power": ("kW", "power", "measurement", 3, "1.73"),
    "daily_generation": ("kWh", "energy", "total_increasing", 2, "6.4"),
    "daily_consumption": ("kWh", "energy", "total_increasing", 2, "3.2"),
    "import_energy": ("kWh", "energy", "total_increasing", 2, "101.5"),
    "export_energy": ("kWh", "energy", "total_increasing", 2, "55.2"),
    "self_consumption": ("kWh", "energy", "total_increasing", 2, "2.1"),
    "grid_power": ("kW", "power", "measurement", 3, "-1.15"),
    "plant_demand": ("kW", "power", "measurement", 3, "0.95"),
}

DIAGNOSTIC_SENSORS = ("alarm_count", "alarms", "plant_status", "last_update")

FIXED_PLANT_SENSOR_KEYS = (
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


def _timestamp_ms(offset: timedelta = timedelta(seconds=-60)) -> int:
    return int((datetime.now(UTC) + offset).timestamp() * 1000)


def _real_time(**overrides) -> dict:
    payload = {
        "timestamp": _timestamp_ms(),
        "isUpdated": True,
        "dailyGeneration": 6.4,
        "dailyConsumption": 3.2,
        "selfConsumption": 2.1,
        "importEnergy": 101.5,
        "exportEnergy": 55.2,
        "powerDailyGeneration": 1.73,
        "powerDailyConsumption": 0.95,
        "powerSelfConsumption": 0.5,
        "gridPower": -1.15,
        "inverterAlarms": [],
        "invertersProps": [
            {"serialNumber": INVERTER_SERIAL, "outputPower": 1.73},
        ],
    }
    payload.update(overrides)
    return payload


def _plant(**overrides) -> dict:
    payload = {
        "status": "NORMAL",
        "devices": [
            {
                "iotId": DEVICE_IOT_ID,
                "status": "ONLINE",
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": INVERTER_SERIAL, "model": INVERTER_MODEL}],
            }
        ],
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


def _entity_id(hass: HomeAssistant, unique_id: str) -> str | None:
    return er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)


def _state(hass: HomeAssistant, key: str):
    entity_id = _entity_id(hass, f"{PLANT_ID}_{key}")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    return state


def _plant_device(hass: HomeAssistant, entry: MockConfigEntry):
    device_entry = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, str(PLANT_ID)), entry.entry_id
    )
    assert device_entry is not None
    assert (DOMAIN, str(PLANT_ID)) in device_entry.identifiers
    return device_entry


async def test_fixed_plant_catalog_without_inverters(hass, monkeypatch):
    plant = {"status": "NORMAL", "devices": [{"inverters": []}]}
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(invertersProps=[])],
        plant=[plant],
    )
    registry = er.async_get(hass)
    sensor_entries = [
        registry_entry
        for registry_entry in er.async_entries_for_config_entry(
            registry, entry.entry_id
        )
        if registry_entry.domain == "sensor"
    ]

    assert len(sensor_entries) == 12
    assert {entry_.unique_id for entry_ in sensor_entries} == {
        f"{PLANT_ID}_{key}" for key in FIXED_PLANT_SENSOR_KEYS
    }

    await _unload_entry(hass, entry)


async def test_entity_names_resolve_from_translations(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)
    registry = er.async_get(hass)

    expected_names = {
        "plant_power": "Plant power",
        "daily_generation": "Daily generation",
        "alarms": "Alarms",
        "last_update": "Last update",
    }
    for key, expected_name in expected_names.items():
        state = _state(hass, key)
        registry_entry = registry.async_get(state.entity_id)
        assert registry_entry is not None, key
        assert registry_entry.original_name == expected_name, key
        assert state.attributes["friendly_name"] == f"Home Plant {expected_name}", key

    await _unload_entry(hass, entry)


async def test_measurement_and_energy_sensors_have_metadata_and_states(
    hass, monkeypatch
):
    entry, _ = await _setup_entry(hass, monkeypatch)
    registry = er.async_get(hass)

    for key, (unit, device_class, state_class, precision, expected) in (
        MEASUREMENT_SENSORS.items()
    ):
        state = _state(hass, key)
        assert state.state == expected, key
        assert state.attributes["unit_of_measurement"] == unit, key
        assert state.attributes["device_class"] == device_class, key
        assert state.attributes["state_class"] == state_class, key
        registry_entry = registry.async_get(state.entity_id)
        assert registry_entry is not None, key
        sensor_options = registry_entry.options.get("sensor", {})
        assert sensor_options.get("suggested_display_precision") == precision, key

    await _unload_entry(hass, entry)


async def test_plant_power_falls_back_to_inverter_output_sum(hass, monkeypatch):
    real_time = _real_time(
        powerDailyGeneration=None,
        invertersProps=[
            {"serialNumber": "A", "outputPower": 1.0},
            {"serialNumber": "B", "outputPower": None},
            {"serialNumber": "C", "outputPower": 2.0},
        ],
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    assert _state(hass, "plant_power").state == "3.0"

    await _unload_entry(hass, entry)


async def test_plant_power_is_unknown_without_power_values(hass, monkeypatch):
    real_time = _real_time(
        powerDailyGeneration=None,
        invertersProps=[{"serialNumber": "A", "outputPower": None}],
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    assert _state(hass, "plant_power").state == "unknown"

    await _unload_entry(hass, entry)


async def test_is_updated_false_still_exposes_values(hass, monkeypatch):
    real_time = _real_time(isUpdated=False)
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    state = _state(hass, "daily_generation")
    assert state.state == "6.4"
    assert _state(hass, "plant_power").state == "1.73"

    await _unload_entry(hass, entry)


async def test_stale_snapshot_makes_measurement_sensors_unavailable(
    hass, monkeypatch
):
    real_time = _real_time(timestamp=_timestamp_ms(timedelta(hours=-3)))
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    for key in MEASUREMENT_SENSORS:
        assert _state(hass, key).state == "unavailable", key

    await _unload_entry(hass, entry)


async def test_failed_refresh_makes_measurement_sensors_unavailable(
    hass, monkeypatch
):
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(), SalicruConnectionError("network")],
        plant=[_plant()],
    )

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    for key in MEASUREMENT_SENSORS:
        assert _state(hass, key).state == "unavailable", key

    await _unload_entry(hass, entry)


async def test_plant_sensor_unique_ids(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)
    registry = er.async_get(hass)

    for key in MEASUREMENT_SENSORS:
        unique_id = f"{PLANT_ID}_{key}"
        entity_id = _entity_id(hass, unique_id)
        assert entity_id is not None, key
        assert registry.async_get(entity_id).unique_id == unique_id

    await _unload_entry(hass, entry)


async def test_plant_device_info(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)

    device_entry = _plant_device(hass, entry)
    assert device_entry.name == "Home Plant"
    assert device_entry.manufacturer == "Salicru"
    assert device_entry.model == INVERTER_MODEL
    assert device_entry.sw_version == DEVICE_FIRMWARE
    assert device_entry.serial_number == DEVICE_IOT_ID

    await _unload_entry(hass, entry)


async def test_plant_device_serial_number_falls_back_to_inverter_sn(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "status": "ONLINE",
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": INVERTER_SERIAL, "model": INVERTER_MODEL}],
            }
        ]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[_real_time()], plant=[plant]
    )

    device_entry = _plant_device(hass, entry)
    assert device_entry.serial_number == INVERTER_SERIAL

    await _unload_entry(hass, entry)


async def test_plant_device_serial_number_omitted_when_both_missing(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "status": "ONLINE",
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"model": INVERTER_MODEL}],
            }
        ]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[_real_time()], plant=[plant]
    )

    device_entry = _plant_device(hass, entry)
    assert device_entry.serial_number is None

    await _unload_entry(hass, entry)


async def test_alarm_sensors_with_non_empty_alarms(hass, monkeypatch):
    alarms = [{"code": "A1", "message": "Demo alarm"}]
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(inverterAlarms=alarms)],
        plant=[_plant()],
    )

    assert _state(hass, "alarm_count").state == "1"
    assert _state(hass, "alarms").state == json.dumps(alarms, ensure_ascii=False)
    assert json.loads(_state(hass, "alarms").state) == alarms

    await _unload_entry(hass, entry)


async def test_alarm_sensors_with_empty_alarms(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)

    assert _state(hass, "alarm_count").state == "0"
    assert _state(hass, "alarms").state == "unknown"

    await _unload_entry(hass, entry)


@pytest.mark.parametrize("status", ["NORMAL", "WARNING", "OFFLINE"])
async def test_plant_status_passes_through(hass, monkeypatch, status):
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[_real_time()], plant=[_plant(status=status)]
    )

    assert _state(hass, "plant_status").state == status

    await _unload_entry(hass, entry)


async def test_last_update_reports_snapshot_timestamp(hass, monkeypatch):
    # HA renders timestamp states at whole-second precision.
    timestamp_ms = _timestamp_ms(timedelta(minutes=-2)) // 1000 * 1000
    expected = datetime.fromtimestamp(timestamp_ms / 1000, tz=UTC)
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(timestamp=timestamp_ms)],
        plant=[_plant()],
    )

    state = _state(hass, "last_update")
    assert datetime.fromisoformat(state.state) == expected
    assert state.attributes["device_class"] == "timestamp"
    assert "unit_of_measurement" not in state.attributes
    assert "state_class" not in state.attributes

    await _unload_entry(hass, entry)


async def test_diagnostic_sensor_metadata_and_unique_ids(hass, monkeypatch):
    entry, _ = await _setup_entry(hass, monkeypatch)
    registry = er.async_get(hass)

    for key in DIAGNOSTIC_SENSORS:
        state = _state(hass, key)
        assert "unit_of_measurement" not in state.attributes, key
        registry_entry = registry.async_get(state.entity_id)
        assert registry_entry is not None, key
        assert registry_entry.unique_id == f"{PLANT_ID}_{key}", key
        assert registry_entry.entity_category == "diagnostic", key

    await _unload_entry(hass, entry)


async def test_stale_snapshot_keeps_alarm_diagnostics_available(
    hass, monkeypatch
):
    alarms = [{"code": "A1", "message": "Demo alarm"}]
    real_time = _real_time(
        timestamp=_timestamp_ms(timedelta(hours=-3)), inverterAlarms=alarms
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[_plant()]
    )

    assert _state(hass, "alarm_count").state == "1"
    assert json.loads(_state(hass, "alarms").state) == alarms
    assert _state(hass, "plant_status").state == "NORMAL"
    assert _state(hass, "last_update").state == "unavailable"

    await _unload_entry(hass, entry)


async def test_missing_timestamp_keeps_diagnostic_sensors_available(
    hass, monkeypatch
):
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(timestamp=None)],
        plant=[_plant()],
    )

    assert _state(hass, "alarm_count").state == "0"
    assert _state(hass, "alarms").state == "unknown"
    assert _state(hass, "plant_status").state == "NORMAL"
    assert _state(hass, "last_update").state == "unavailable"

    await _unload_entry(hass, entry)


async def test_failed_refresh_makes_diagnostic_sensors_unavailable(
    hass, monkeypatch
):
    entry, _ = await _setup_entry(
        hass,
        monkeypatch,
        real_time=[_real_time(), SalicruConnectionError("network")],
        plant=[_plant()],
    )

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    for key in DIAGNOSTIC_SENSORS:
        assert _state(hass, key).state == "unavailable", key

    await _unload_entry(hass, entry)


def _state_by_unique_id(hass: HomeAssistant, unique_id: str):
    entity_id = _entity_id(hass, unique_id)
    assert entity_id is not None, unique_id
    state = hass.states.get(entity_id)
    assert state is not None, unique_id
    return state


def _inverter_device(hass: HomeAssistant, entry: MockConfigEntry, identifier: str):
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, identifier), entry.entry_id
    )


async def test_inverter_power_sensors_match_props_by_serial(hass, monkeypatch):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [
                    {"sn": "SN1", "model": "EQX2 6002-T"},
                    {"sn": "SN2", "model": "EQX2 5000-T"},
                ],
            }
        ]
    )
    real_time = _real_time(
        invertersProps=[
            {"serialNumber": "SN2", "outputPower": 2.25},
            {"serialNumber": "SN1", "outputPower": 1.5},
        ]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )
    registry = er.async_get(hass)

    expected = {
        f"{PLANT_ID}_SN1_inverter_power": ("1.5", "SN1"),
        f"{PLANT_ID}_SN2_inverter_power": ("2.25", "SN2"),
    }
    for unique_id, (value, serial_number) in expected.items():
        state = _state_by_unique_id(hass, unique_id)
        assert state.state == value, unique_id
        assert state.attributes["unit_of_measurement"] == "kW", unique_id
        assert state.attributes["device_class"] == "power", unique_id
        assert state.attributes["state_class"] == "measurement", unique_id
        assert state.attributes["serialNumber"] == serial_number, unique_id
        registry_entry = registry.async_get(state.entity_id)
        assert registry_entry is not None, unique_id
        assert registry_entry.unique_id == unique_id
        sensor_options = registry_entry.options.get("sensor", {})
        assert sensor_options.get("suggested_display_precision") == 3, unique_id

    await _unload_entry(hass, entry)


async def test_inverter_subdevice_info(hass, monkeypatch):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": "SN1", "model": "EQX2 6002-T"}],
            }
        ]
    )
    real_time = _real_time(
        invertersProps=[{"serialNumber": "SN1", "outputPower": 1.5}]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    device_entry = _inverter_device(hass, entry, f"{PLANT_ID}_SN1")
    assert device_entry is not None
    assert device_entry.identifiers == {(DOMAIN, f"{PLANT_ID}_SN1")}
    assert device_entry.name == "Inverter SN1"
    assert device_entry.manufacturer == "Salicru"
    assert device_entry.model == "EQX2 6002-T"
    assert device_entry.serial_number == "SN1"
    assert device_entry.via_device_id == _plant_device(hass, entry).id

    await _unload_entry(hass, entry)


async def test_inverter_power_uses_index_fallback_when_serial_unmatched(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": "SNX", "model": INVERTER_MODEL}],
            }
        ]
    )
    real_time = _real_time(
        invertersProps=[{"serialNumber": "OTHER", "outputPower": 4.2}]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    state = _state_by_unique_id(hass, f"{PLANT_ID}_SNX_inverter_power")
    assert state.state == "4.2"
    assert state.attributes["serialNumber"] == "OTHER"

    await _unload_entry(hass, entry)


async def test_unmatched_inverter_produces_no_sensor_or_subdevice(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [
                    {"sn": "SN1", "model": INVERTER_MODEL},
                    {"sn": "SN9", "model": INVERTER_MODEL},
                ],
            }
        ]
    )
    real_time = _real_time(
        invertersProps=[{"serialNumber": "SN1", "outputPower": 1.5}]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    assert _entity_id(hass, f"{PLANT_ID}_SN9_inverter_power") is None
    assert _inverter_device(hass, entry, f"{PLANT_ID}_SN9") is None
    assert _entity_id(hass, f"{PLANT_ID}_SN1_inverter_power") is not None

    await _unload_entry(hass, entry)


async def test_inverter_without_serial_uses_index_identity(hass, monkeypatch):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": None, "model": INVERTER_MODEL}],
            }
        ]
    )
    real_time = _real_time(
        invertersProps=[{"serialNumber": "PROPS-SN", "outputPower": 3.1}]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    state = _state_by_unique_id(hass, f"{PLANT_ID}_0_inverter_power")
    assert state.state == "3.1"
    device_entry = _inverter_device(hass, entry, f"{PLANT_ID}_0")
    assert device_entry is not None
    assert device_entry.name == "Inverter 0"
    assert device_entry.serial_number is None
    assert device_entry.model == INVERTER_MODEL
    assert device_entry.via_device_id == _plant_device(hass, entry).id

    await _unload_entry(hass, entry)


async def test_inverter_matching_flattens_across_devices_in_order(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": "IOT0000000001",
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": "SN1", "model": INVERTER_MODEL}],
            },
            {
                "iotId": "IOT0000000002",
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": "SN2", "model": INVERTER_MODEL}],
            },
        ]
    )
    real_time = _real_time(
        invertersProps=[
            {"serialNumber": "PROPS-A", "outputPower": 1.1},
            {"serialNumber": "PROPS-B", "outputPower": 2.2},
        ]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    assert _state_by_unique_id(hass, f"{PLANT_ID}_SN1_inverter_power").state == "1.1"
    assert _state_by_unique_id(hass, f"{PLANT_ID}_SN2_inverter_power").state == "2.2"

    await _unload_entry(hass, entry)


async def test_stale_snapshot_makes_inverter_power_sensors_unavailable(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": "SN1", "model": INVERTER_MODEL}],
            }
        ]
    )
    real_time = _real_time(
        timestamp=_timestamp_ms(timedelta(hours=-3)),
        invertersProps=[{"serialNumber": "SN1", "outputPower": 1.5}],
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[real_time], plant=[plant]
    )

    state = _state_by_unique_id(hass, f"{PLANT_ID}_SN1_inverter_power")
    assert state.state == "unavailable"

    await _unload_entry(hass, entry)


async def test_inverter_power_sensor_reads_latest_snapshot_after_refresh(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": None, "model": INVERTER_MODEL}],
            }
        ]
    )
    initial = _real_time(
        invertersProps=[{"serialNumber": "PROPS-A", "outputPower": 1.5}]
    )
    refreshed = _real_time(
        invertersProps=[{"serialNumber": "PROPS-B", "outputPower": 2.75}]
    )
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[initial, refreshed], plant=[plant, plant]
    )

    state = _state_by_unique_id(hass, f"{PLANT_ID}_0_inverter_power")
    assert state.state == "1.5"
    assert state.attributes["serialNumber"] == "PROPS-A"

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    state = _state_by_unique_id(hass, f"{PLANT_ID}_0_inverter_power")
    assert state.state == "2.75"
    assert state.attributes["serialNumber"] == "PROPS-B"

    await _unload_entry(hass, entry)


async def test_inverter_power_sensor_unknown_when_props_stop_matching(
    hass, monkeypatch
):
    plant = _plant(
        devices=[
            {
                "iotId": DEVICE_IOT_ID,
                "firmware": DEVICE_FIRMWARE,
                "inverters": [{"sn": INVERTER_SERIAL, "model": INVERTER_MODEL}],
            }
        ]
    )
    initial = _real_time(
        invertersProps=[
            {"serialNumber": INVERTER_SERIAL, "outputPower": 1.5},
        ]
    )
    refreshed = _real_time(invertersProps=[])
    entry, _ = await _setup_entry(
        hass, monkeypatch, real_time=[initial, refreshed], plant=[plant, plant]
    )

    state = _state_by_unique_id(
        hass, f"{PLANT_ID}_{INVERTER_SERIAL}_inverter_power"
    )
    assert state.state == "1.5"
    assert state.attributes["serialNumber"] == INVERTER_SERIAL

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    state = _state_by_unique_id(
        hass, f"{PLANT_ID}_{INVERTER_SERIAL}_inverter_power"
    )
    assert state.state == "unknown"
    assert "serialNumber" not in state.attributes

    await _unload_entry(hass, entry)
