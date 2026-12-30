"""Tests for the Salicru Equinox user config flow."""

import asyncio
from unittest.mock import patch

import probatio
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType, InvalidData

from custom_components.salicru_equinox import config_flow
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

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")

USER_INPUT = {
    CONF_EMAIL: "user@example.com",
    CONF_PASSWORD: "secret",
    CONF_PLANT_ID: 123,
}


@pytest.fixture
def fake_api(monkeypatch):
    """Patch the API client so flow tests never touch the network."""

    class FakeClient:
        instances = []
        plant = {"name": "Test Plant"}
        real_time = {"dailyGeneration": 6.4}
        plant_error = None
        real_time_error = None
        hang = False

        def __init__(self, email, password):
            self.email = email
            self.password = password
            self.calls = []
            self.closed = False
            FakeClient.instances.append(self)

        async def get_plant(self, plant_id):
            self.calls.append(("get_plant", plant_id))
            if FakeClient.hang:
                await asyncio.Event().wait()
            if FakeClient.plant_error is not None:
                raise FakeClient.plant_error
            return FakeClient.plant

        async def get_real_time(self, plant_id):
            self.calls.append(("get_real_time", plant_id))
            if FakeClient.real_time_error is not None:
                raise FakeClient.real_time_error
            return FakeClient.real_time

        async def close(self):
            self.closed = True

    monkeypatch.setattr(
        "custom_components.salicru_equinox.config_flow.SalicruEquinoxApiClient",
        FakeClient,
    )

    class SetupFakeClient:
        # Creating an entry triggers integration setup; keep its client out of
        # the flow call log asserted by these tests.
        def __init__(self, email, password):
            pass

        async def get_real_time(self, plant_id):
            return {"dailyGeneration": 6.4}

        async def get_plant(self, plant_id):
            return {"name": "Test Plant"}

        async def reauthenticate(self):
            pass

        async def close(self):
            pass

    monkeypatch.setattr(
        "custom_components.salicru_equinox.SalicruEquinoxApiClient",
        SetupFakeClient,
    )
    return FakeClient


async def _start_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_user_flow_creates_entry(hass, fake_api):
    result = await _start_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Test Plant"
    assert result["data"] == USER_INPUT

    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].unique_id == "123"
    assert entries[0].data == USER_INPUT

    client = fake_api.instances[-1]
    assert client.email == "user@example.com"
    assert client.password == "secret"
    assert client.calls == [("get_plant", 123), ("get_real_time", 123)]
    assert client.closed is True


async def test_plant_id_is_stripped_and_coerced(hass, fake_api):
    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={**USER_INPUT, CONF_PLANT_ID: " 123 "},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PLANT_ID] == 123
    assert hass.config_entries.async_entries(DOMAIN)[0].unique_id == "123"
    assert fake_api.instances[-1].calls == [("get_plant", 123), ("get_real_time", 123)]


@pytest.mark.parametrize("plant_id", ["abc", "0", "-1"])
async def test_schema_rejects_invalid_plant_id(hass, fake_api, plant_id):
    result = await _start_flow(hass)

    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={**USER_INPUT, CONF_PLANT_ID: plant_id},
        )

    assert hass.config_entries.async_entries(DOMAIN) == []
    assert fake_api.instances == []


@pytest.mark.parametrize(
    ("error", "expected_error"),
    [
        (SalicruAuthError("bad credentials"), "invalid_auth"),
        (SalicruPlantError("plant not found"), "invalid_plant"),
        (SalicruConnectionError("network down"), "cannot_connect"),
    ],
)
async def test_user_flow_maps_api_errors(
    hass, fake_api, error, expected_error
):
    fake_api.plant_error = error

    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": expected_error}
    assert hass.config_entries.async_entries(DOMAIN) == []
    assert fake_api.instances[-1].closed is True


async def test_user_flow_maps_real_time_error_and_closes_client(hass, fake_api):
    fake_api.real_time_error = SalicruAuthError("expired token")

    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert hass.config_entries.async_entries(DOMAIN) == []
    client = fake_api.instances[-1]
    assert client.calls == [("get_plant", 123), ("get_real_time", 123)]
    assert client.closed is True


async def test_connection_test_timeout_maps_to_cannot_connect(
    hass, fake_api, monkeypatch
):
    monkeypatch.setattr(config_flow, "CONNECTION_TEST_TIMEOUT", 0.01)
    fake_api.hang = True

    result = await _start_flow(hass)
    # Guard the test loop so a missing timeout fails instead of hanging.
    async with asyncio.timeout(1):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=USER_INPUT
        )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "cannot_connect"}
    assert hass.config_entries.async_entries(DOMAIN) == []
    assert fake_api.instances[-1].closed is True


async def test_duplicate_plant_aborts_already_configured(hass, fake_api):
    MockConfigEntry(
        domain=DOMAIN,
        unique_id="123",
        data=USER_INPUT,
    ).add_to_hass(hass)

    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert fake_api.instances[-1].closed is True


@pytest.mark.parametrize(
    "plant_payload",
    [{}, {"name": None}, {"name": ""}, {"name": "   "}],
)
async def test_title_falls_back_when_plant_name_missing(
    hass, fake_api, plant_payload
):
    fake_api.plant = plant_payload

    result = await _start_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=USER_INPUT
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Salicru Equinox 123"


REAUTH_ENTRY_DATA = {
    CONF_EMAIL: "user@example.com",
    CONF_PASSWORD: "old",
    CONF_PLANT_ID: 123,
}


async def _start_reauth(hass, entry):
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_REAUTH,
            "entry_id": entry.entry_id,
        },
        data=entry.data,
    )


async def test_reauth_confirm_prefills_email_and_has_no_password_default(
    hass, fake_api
):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="123", data=REAUTH_ENTRY_DATA
    )
    entry.add_to_hass(hass)

    result = await _start_reauth(hass, entry)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    schema = result["data_schema"]
    assert schema({CONF_PASSWORD: "secret"}) == {
        CONF_EMAIL: "user@example.com",
        CONF_PASSWORD: "secret",
    }
    with pytest.raises(probatio.Invalid):
        schema({})


async def test_reauth_success_updates_entry_and_schedules_reload(hass, fake_api):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="123", data=REAUTH_ENTRY_DATA
    )
    entry.add_to_hass(hass)
    result = await _start_reauth(hass, entry)

    with patch.object(
        hass.config_entries, "async_schedule_reload"
    ) as schedule_reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={
                CONF_EMAIL: "new@example.com",
                CONF_PASSWORD: "new-secret",
            },
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {
        CONF_EMAIL: "new@example.com",
        CONF_PASSWORD: "new-secret",
        CONF_PLANT_ID: 123,
    }
    schedule_reload.assert_called_once_with(entry.entry_id)
    client = fake_api.instances[-1]
    assert client.email == "new@example.com"
    assert client.password == "new-secret"
    assert client.calls == [("get_plant", 123), ("get_real_time", 123)]
    assert client.closed is True


@pytest.mark.parametrize(
    ("error", "expected_error"),
    [
        (SalicruAuthError("bad credentials"), "invalid_auth"),
        (SalicruPlantError("plant not found"), "invalid_plant"),
        (SalicruConnectionError("network down"), "cannot_connect"),
        (TimeoutError(), "cannot_connect"),
    ],
)
async def test_reauth_failure_maps_error_and_preserves_entry(
    hass, fake_api, error, expected_error
):
    fake_api.plant_error = error
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="123", data=REAUTH_ENTRY_DATA
    )
    entry.add_to_hass(hass)
    original_data = dict(entry.data)
    result = await _start_reauth(hass, entry)

    with patch.object(
        hass.config_entries, "async_schedule_reload"
    ) as schedule_reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={
                CONF_EMAIL: "new@example.com",
                CONF_PASSWORD: "new-secret",
            },
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {"base": expected_error}
    assert entry.data == original_data
    schedule_reload.assert_not_called()
    assert fake_api.instances[-1].closed is True


def _options_entry(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id="123", data=USER_INPUT)
    entry.add_to_hass(hass)
    return entry


async def test_options_form_defaults_poll_interval_to_300(hass):
    entry = _options_entry(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["data_schema"]({}) == {CONF_POLL_INTERVAL: 300}


async def test_options_form_prefills_saved_poll_interval(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="123",
        data=USER_INPUT,
        options={CONF_POLL_INTERVAL: 120},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["data_schema"]({}) == {CONF_POLL_INTERVAL: 120}


async def test_options_submit_updates_entry_poll_interval(hass):
    entry = _options_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_POLL_INTERVAL: 120}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_POLL_INTERVAL: 120}
    assert entry.options == {CONF_POLL_INTERVAL: 120}


async def test_options_rejects_poll_interval_below_minimum(hass):
    entry = _options_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_POLL_INTERVAL: 59}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    assert result["errors"] == {CONF_POLL_INTERVAL: "invalid_poll_interval"}
    assert entry.options == {}


async def test_options_accepts_minimum_poll_interval(hass):
    entry = _options_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_POLL_INTERVAL: 60}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_POLL_INTERVAL: 60}
    assert entry.options == {CONF_POLL_INTERVAL: 60}
