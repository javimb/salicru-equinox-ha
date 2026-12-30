"""Salicru Equinox integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import SalicruEquinoxApiClient
from .const import CONF_EMAIL, CONF_PASSWORD
from .coordinator import SalicruEquinoxCoordinator, resolve_poll_interval

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    coordinator: SalicruEquinoxCoordinator = entry.runtime_data
    coordinator.update_interval = timedelta(seconds=resolve_poll_interval(entry.options))
    await coordinator.async_request_refresh()


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = SalicruEquinoxApiClient(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
    coordinator = SalicruEquinoxCoordinator(hass, entry, client=client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await coordinator.async_shutdown()
        await client.close()
        raise

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        await coordinator.async_shutdown()
        await client.close()
        raise
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False
    coordinator: SalicruEquinoxCoordinator = entry.runtime_data
    await coordinator.async_shutdown()
    await coordinator.client.close()
    return True
