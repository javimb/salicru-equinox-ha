"""Config flow for the Salicru Equinox integration."""

import asyncio
from collections.abc import Mapping
from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback

from .api import (
    SalicruAuthError,
    SalicruConnectionError,
    SalicruEquinoxApiClient,
    SalicruPlantError,
)
from .const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_PLANT_ID,
    CONF_POLL_INTERVAL,
    DOMAIN,
    MIN_POLL_INTERVAL,
    POLL_INTERVAL,
)

# Bound the connection test so a stalled cloud endpoint cannot block setup.
CONNECTION_TEST_TIMEOUT = 15

STEP_USER_DATA_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_EMAIL): str,
        probatio.Required(CONF_PASSWORD): str,
        probatio.Required(CONF_PLANT_ID): probatio.All(
            probatio.Strip,
            probatio.Coerce(int),
            probatio.Positive(),
        ),
    }
)


class SalicruEquinoxConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Salicru Equinox."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow for this integration."""
        return SalicruEquinoxOptionsFlow()

    async def _async_validate(
        self, email: str, password: str, plant_id: int
    ) -> dict[str, Any]:
        """Validate credentials and plant access, always closing the client."""
        client = SalicruEquinoxApiClient(email, password)
        try:
            async with asyncio.timeout(CONNECTION_TEST_TIMEOUT):
                plant = await client.get_plant(plant_id)
                await client.get_real_time(plant_id)
            return plant
        finally:
            await client.close()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial user step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL]
            password = user_input[CONF_PASSWORD]
            plant_id = user_input[CONF_PLANT_ID]
            try:
                plant = await self._async_validate(email, password, plant_id)
            except SalicruAuthError:
                errors["base"] = "invalid_auth"
            except SalicruPlantError:
                errors["base"] = "invalid_plant"
            except (SalicruConnectionError, TimeoutError):
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(
                    str(plant_id), raise_on_progress=False
                )
                self._abort_if_unique_id_configured()
                plant_name = plant.get("name")
                title = (
                    plant_name
                    if isinstance(plant_name, str) and plant_name.strip()
                    else f"Salicru Equinox {plant_id}"
                )
                return self.async_create_entry(
                    title=title,
                    data={
                        CONF_EMAIL: email,
                        CONF_PASSWORD: password,
                        CONF_PLANT_ID: plant_id,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication for an existing entry."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Validate new credentials against the existing entry plant."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL]
            password = user_input[CONF_PASSWORD]
            try:
                await self._async_validate(
                    email, password, entry.data[CONF_PLANT_ID]
                )
            except SalicruAuthError:
                errors["base"] = "invalid_auth"
            except SalicruPlantError:
                errors["base"] = "invalid_plant"
            except (SalicruConnectionError, TimeoutError):
                errors["base"] = "cannot_connect"
            else:
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={
                        **entry.data,
                        CONF_EMAIL: email,
                        CONF_PASSWORD: password,
                    },
                )
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_EMAIL, default=entry.data.get(CONF_EMAIL, "")
                    ): str,
                    probatio.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )


class SalicruEquinoxOptionsFlow(OptionsFlow):
    """Handle options for an existing Salicru Equinox entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the options form."""
        current = self.config_entry.options.get(CONF_POLL_INTERVAL, POLL_INTERVAL)
        errors: dict[str, str] = {}
        if user_input is not None:
            interval = user_input[CONF_POLL_INTERVAL]
            if interval < MIN_POLL_INTERVAL:
                errors[CONF_POLL_INTERVAL] = "invalid_poll_interval"
            else:
                return self.async_create_entry(
                    title="", data={CONF_POLL_INTERVAL: interval}
                )

        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_POLL_INTERVAL, default=current
                    ): probatio.Coerce(int),
                }
            ),
            errors=errors,
        )
