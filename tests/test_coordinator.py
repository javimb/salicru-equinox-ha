import json
from datetime import UTC, datetime, timedelta

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.salicru_equinox.api import (
    SalicruAuthError,
    SalicruConnectionError,
    SalicruPlantError,
)
from custom_components.salicru_equinox.const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_PLANT_ID,
    CONF_POLL_INTERVAL,
    DOMAIN,
)
from custom_components.salicru_equinox.coordinator import (
    SalicruEquinoxCoordinator,
    SalicruEquinoxData,
    SalicruInverterPower,
    resolve_poll_interval,
)

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")

TIMESTAMP_MS = 1798375990724
TIMESTAMP_UTC = datetime(2026, 12, 27, 12, 53, 10, 724000, tzinfo=UTC)

REAL_TIME_PAYLOAD = {
    "dailyGeneration": 6.4,
    "dailyConsumption": 4.2,
    "selfConsumption": 1.8,
    "importEnergy": 2.5,
    "exportEnergy": 3.1,
    "powerDailyGeneration": 450.0,
    "powerDailyConsumption": 300.5,
    "powerSelfConsumption": 120.5,
    "gridPower": -80.0,
    "timestamp": TIMESTAMP_MS,
    "inverterAlarms": [{"code": 1}],
    "errorMessages": "[]",
    "invertersProps": [{"serialNumber": "SN0000000000", "outputPower": 455.5}],
}

PLANT_PAYLOAD = {
    "status": "NORMAL",
    "devices": [
        {
            "iotId": "dev-001",
            "status": "ONLINE",
            "firmware": "1.2.3",
            "inverters": [{"sn": "SN0000000000", "model": "EQX2 6002-T"}],
        }
    ],
}

ALL_FLOAT_FIELDS = (
    "daily_generation",
    "daily_consumption",
    "self_consumption",
    "import_energy",
    "export_energy",
    "power_daily_generation",
    "power_daily_consumption",
    "power_self_consumption",
    "grid_power",
)


def test_complete_payloads_parse_all_fields():
    data = SalicruEquinoxData.from_payloads(123, REAL_TIME_PAYLOAD, PLANT_PAYLOAD)

    assert data.plant_id == 123
    assert data.timestamp == TIMESTAMP_UTC
    assert data.daily_generation == 6.4
    assert data.daily_consumption == 4.2
    assert data.self_consumption == 1.8
    assert data.import_energy == 2.5
    assert data.export_energy == 3.1
    assert data.power_daily_generation == 450.0
    assert data.power_daily_consumption == 300.5
    assert data.power_self_consumption == 120.5
    assert data.grid_power == -80.0
    assert data.inverter_alarms == [{"code": 1}]
    assert data.error_messages == []
    assert data.plant_status == "NORMAL"

    device = data.devices[0]
    assert device.iot_id == "dev-001"
    assert device.status == "ONLINE"
    assert device.firmware == "1.2.3"
    inverter = device.inverters[0]
    assert inverter.sn == "SN0000000000"
    assert inverter.model == "EQX2 6002-T"

    prop = data.inverters_props[0]
    assert prop.serial_number == "SN0000000000"
    assert prop.output_power == 455.5


def test_error_messages_json_list_decodes():
    payload = {**REAL_TIME_PAYLOAD, "errorMessages": json.dumps([{"message": "oops"}])}
    data = SalicruEquinoxData.from_payloads(123, payload, PLANT_PAYLOAD)
    assert data.error_messages == [{"message": "oops"}]


def test_empty_payloads_yield_none_scalars_and_empty_collections():
    data = SalicruEquinoxData.from_payloads(123, {}, {})

    assert data.plant_id == 123
    assert data.timestamp is None
    for field in ALL_FLOAT_FIELDS:
        assert getattr(data, field) is None
    assert data.inverter_alarms == []
    assert data.error_messages == []
    assert data.plant_status is None
    assert data.devices == []
    assert data.inverters_props == []


def test_null_payload_values_behave_like_missing():
    real_time = dict.fromkeys(REAL_TIME_PAYLOAD)
    plant = dict.fromkeys(PLANT_PAYLOAD)
    data = SalicruEquinoxData.from_payloads(123, real_time, plant)

    assert data.timestamp is None
    for field in ALL_FLOAT_FIELDS:
        assert getattr(data, field) is None
    assert data.inverter_alarms == []
    assert data.error_messages == []
    assert data.plant_status is None
    assert data.devices == []
    assert data.inverters_props == []


def test_non_dict_payloads_are_treated_as_empty():
    data = SalicruEquinoxData.from_payloads(123, "garbage", ["not", "a", "dict"])

    assert data.timestamp is None
    for field in ALL_FLOAT_FIELDS:
        assert getattr(data, field) is None
    assert data.inverter_alarms == []
    assert data.error_messages == []
    assert data.plant_status is None
    assert data.devices == []
    assert data.inverters_props == []


def test_malformed_real_time_fields_do_not_raise():
    real_time = {
        "dailyGeneration": True,
        "dailyConsumption": "not-a-number",
        "selfConsumption": float("nan"),
        "importEnergy": 10**400,
        "exportEnergy": float("inf"),
        "powerDailyGeneration": {"nested": 1},
        "powerDailyConsumption": None,
        "powerSelfConsumption": "3.25",
        "gridPower": False,
        "timestamp": "garbage",
        "inverterAlarms": "not-a-list",
        "errorMessages": "{invalid json",
    }
    data = SalicruEquinoxData.from_payloads(123, real_time, {})

    assert data.daily_generation is None
    assert data.daily_consumption is None
    assert data.self_consumption is None
    assert data.import_energy is None
    assert data.export_energy is None
    assert data.power_daily_generation is None
    assert data.power_daily_consumption is None
    assert data.power_self_consumption == 3.25
    assert data.grid_power is None
    assert data.timestamp is None
    assert data.inverter_alarms == []
    assert data.error_messages == []


def test_non_list_json_error_messages_yield_empty_list():
    payload = {**REAL_TIME_PAYLOAD, "errorMessages": json.dumps({"not": "a list"})}
    data = SalicruEquinoxData.from_payloads(123, payload, PLANT_PAYLOAD)
    assert data.error_messages == []


def test_inverters_props_only_in_plant_payload_is_ignored():
    real_time = {
        key: value for key, value in REAL_TIME_PAYLOAD.items() if key != "invertersProps"
    }
    plant = {
        **PLANT_PAYLOAD,
        "invertersProps": [{"serialNumber": "SN0000000000", "outputPower": 455.5}],
    }
    data = SalicruEquinoxData.from_payloads(123, real_time, plant)
    assert data.inverters_props == []


def test_boolean_timestamp_is_rejected():
    payload = {**REAL_TIME_PAYLOAD, "timestamp": True}
    data = SalicruEquinoxData.from_payloads(123, payload, PLANT_PAYLOAD)
    assert data.timestamp is None


def test_non_dict_device_and_inverter_entries_preserve_positions():
    plant = {
        "status": "NORMAL",
        "devices": [
            "not-a-dict",
            {
                "iotId": "dev-001",
                "status": "ONLINE",
                "firmware": "1.2.3",
                "inverters": ["bad-inverter", {"sn": "SN0000000000", "model": "EQX2 6002-T"}],
            },
        ],
    }
    real_time = {
        **REAL_TIME_PAYLOAD,
        "invertersProps": [42, {"serialNumber": "SN0000000000", "outputPower": 455.5}],
    }
    data = SalicruEquinoxData.from_payloads(123, real_time, plant)

    assert len(data.devices) == 2
    placeholder = data.devices[0]
    assert placeholder.iot_id is None
    assert placeholder.status is None
    assert placeholder.firmware is None
    assert placeholder.inverters == []

    device = data.devices[1]
    assert device.iot_id == "dev-001"
    assert len(device.inverters) == 2
    bad_inverter = device.inverters[0]
    assert bad_inverter.sn is None
    assert bad_inverter.model is None
    assert device.inverters[1].sn == "SN0000000000"

    assert len(data.inverters_props) == 2
    assert data.inverters_props[0] == SalicruInverterPower(None, None)
    assert data.inverters_props[1].output_power == 455.5


def _snapshot_at(when: datetime) -> SalicruEquinoxData:
    payload = {**REAL_TIME_PAYLOAD, "timestamp": when.timestamp() * 1000}
    return SalicruEquinoxData.from_payloads(123, payload, PLANT_PAYLOAD)


def test_is_stale_missing_timestamp():
    data = SalicruEquinoxData.from_payloads(123, {}, {})
    assert data.is_stale() is True


def test_is_stale_older_than_two_hours():
    base = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
    data = _snapshot_at(base)
    assert data.is_stale(now=base + timedelta(hours=2, seconds=1)) is True


def test_is_stale_exactly_two_hours_is_fresh():
    base = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
    data = _snapshot_at(base)
    assert data.is_stale(now=base + timedelta(hours=2)) is False


def test_is_stale_five_minutes_is_fresh():
    base = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
    data = _snapshot_at(base)
    assert data.is_stale(now=base + timedelta(minutes=5)) is False


def test_is_stale_treats_naive_now_as_utc():
    base = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
    data = _snapshot_at(base)
    assert data.is_stale(now=datetime(2026, 12, 27, 12, 5)) is False


def test_is_stale_overnight_advancing_sequence_is_fresh():
    times = [
        datetime(2026, 12, 27, 21, 34, tzinfo=UTC),
        datetime(2026, 12, 27, 23, 30, tzinfo=UTC),
        datetime(2026, 12, 28, 0, 30, tzinfo=UTC),
        datetime(2026, 12, 28, 9, 30, tzinfo=UTC),
    ]
    for when in times:
        data = _snapshot_at(when)
        assert data.is_stale(now=when) is False


class FakeClient:
    def __init__(self, real_time=None, plant=None, reauth=None):
        self._real_time = list(real_time if real_time is not None else [REAL_TIME_PAYLOAD])
        self._plant = list(plant if plant is not None else [PLANT_PAYLOAD])
        self._reauth = list(reauth if reauth is not None else [None])
        self.calls = []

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


def _make_entry(hass, options=None):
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


def _make_coordinator(hass, client, options=None):
    entry = _make_entry(hass, options)
    return SalicruEquinoxCoordinator(hass, entry, client=client)


async def test_coordinator_successful_refresh_calls_both_endpoints(hass):
    client = FakeClient()
    coordinator = _make_coordinator(hass, client)

    data = await coordinator._async_update_data()

    assert client.calls == [("get_real_time", 123), ("get_plant", 123)]
    assert isinstance(data, SalicruEquinoxData)
    assert data == SalicruEquinoxData.from_payloads(123, REAL_TIME_PAYLOAD, PLANT_PAYLOAD)
    assert coordinator.client is client
    assert coordinator.plant_id == 123


async def test_coordinator_initial_refresh_failure_raises_update_failed(hass):
    client = FakeClient(plant=[SalicruPlantError("403"), SalicruPlantError("403")])
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

    await coordinator.async_refresh()

    assert coordinator.data is None
    assert coordinator.last_update_success is False


async def test_coordinator_failure_after_success_keeps_previous_data(hass):
    client = FakeClient(
        real_time=[REAL_TIME_PAYLOAD, SalicruConnectionError("network")],
        plant=[PLANT_PAYLOAD, PLANT_PAYLOAD],
    )
    coordinator = _make_coordinator(hass, client)

    await coordinator.async_refresh()
    assert coordinator.last_update_success is True
    previous = coordinator.data
    assert isinstance(previous, SalicruEquinoxData)

    await coordinator.async_refresh()
    assert coordinator.data is previous
    assert coordinator.last_update_success is False


async def test_coordinator_connection_error_does_not_reauthenticate(hass):
    client = FakeClient(real_time=[SalicruConnectionError("network")])
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

    assert ("reauthenticate",) not in client.calls


async def test_coordinator_auth_error_reauthenticates_and_retries(hass):
    client = FakeClient(
        real_time=[SalicruAuthError("401"), REAL_TIME_PAYLOAD],
        plant=[PLANT_PAYLOAD, PLANT_PAYLOAD],
    )
    coordinator = _make_coordinator(hass, client)

    data = await coordinator._async_update_data()

    assert client.calls == [
        ("get_real_time", 123),
        ("reauthenticate",),
        ("get_real_time", 123),
        ("get_plant", 123),
    ]
    assert data == SalicruEquinoxData.from_payloads(123, REAL_TIME_PAYLOAD, PLANT_PAYLOAD)


async def test_coordinator_auth_error_reauth_auth_failure_raises_auth_failed(hass):
    client = FakeClient(
        real_time=[SalicruAuthError("401"), REAL_TIME_PAYLOAD],
        reauth=[SalicruAuthError("401")],
    )
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(ConfigEntryAuthFailed):
        await coordinator._async_update_data()

    assert client.calls.count(("reauthenticate",)) == 1
    assert client.calls.count(("get_real_time", 123)) == 1


async def test_coordinator_auth_error_reauth_connection_failure_raises_update_failed(hass):
    client = FakeClient(
        real_time=[SalicruAuthError("401"), REAL_TIME_PAYLOAD],
        reauth=[SalicruConnectionError("network")],
    )
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

    assert client.calls.count(("reauthenticate",)) == 1


@pytest.mark.parametrize(
    "real_time,plant",
    [
        ([SalicruAuthError("401"), SalicruAuthError("401")], [PLANT_PAYLOAD]),
        ([SalicruAuthError("401"), REAL_TIME_PAYLOAD], [SalicruPlantError("404")]),
        ([SalicruAuthError("401"), SalicruConnectionError("network")], [PLANT_PAYLOAD]),
    ],
    ids=["auth", "plant", "connection"],
)
async def test_coordinator_retry_failure_raises_update_failed_without_second_reauth(
    hass, real_time, plant
):
    client = FakeClient(real_time=real_time, plant=plant)
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

    assert client.calls.count(("reauthenticate",)) == 1


async def test_coordinator_plant_error_does_not_reauthenticate(hass):
    client = FakeClient(plant=[SalicruPlantError("403")])
    coordinator = _make_coordinator(hass, client)

    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

    assert ("reauthenticate",) not in client.calls


@pytest.mark.parametrize(
    "options,expected",
    [
        ({}, 300),
        ({CONF_POLL_INTERVAL: 120}, 120),
        ({CONF_POLL_INTERVAL: 30}, 60),
        ({CONF_POLL_INTERVAL: 60}, 60),
        ({CONF_POLL_INTERVAL: "abc"}, 300),
        ({CONF_POLL_INTERVAL: None}, 300),
        ({CONF_POLL_INTERVAL: True}, 300),
        ({CONF_POLL_INTERVAL: float("inf")}, 300),
    ],
)
def test_resolve_poll_interval(options, expected):
    assert resolve_poll_interval(options) == expected


@pytest.mark.parametrize(
    "options,expected_seconds",
    [
        ({}, 300),
        ({CONF_POLL_INTERVAL: 120}, 120),
        ({CONF_POLL_INTERVAL: 30}, 60),
    ],
)
async def test_coordinator_update_interval_from_options(hass, options, expected_seconds):
    coordinator = _make_coordinator(hass, FakeClient(), options=options)

    assert coordinator.update_interval == timedelta(seconds=expected_seconds)
