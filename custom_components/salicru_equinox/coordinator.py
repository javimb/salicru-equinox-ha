"""Data model, snapshot parsing, and coordinator for the Salicru Equinox integration."""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SalicruApiError,
    SalicruAuthError,
    SalicruConnectionError,
    SalicruEquinoxApiClient,
)
from .const import (
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_PLANT_ID,
    CONF_POLL_INTERVAL,
    DOMAIN,
    MIN_POLL_INTERVAL,
    POLL_INTERVAL,
    STALE_THRESHOLD,
)

_LOGGER = logging.getLogger(__name__)


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _as_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _parse_timestamp(value: Any) -> datetime | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return datetime.fromtimestamp(float(value) / 1000, tz=UTC)
    except (OSError, OverflowError, ValueError):
        return None


def _parse_error_messages(value: Any) -> list[Any]:
    if isinstance(value, list):
        return list(value)
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except ValueError:
            return []
        return decoded if isinstance(decoded, list) else []
    return []


def _parse_alarms(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def _parse_inverters(value: Any) -> list[SalicruInverter]:
    if not isinstance(value, list):
        return []
    inverters: list[SalicruInverter] = []
    for item in value:
        if isinstance(item, dict):
            inverters.append(
                SalicruInverter(sn=_as_str(item.get("sn")), model=_as_str(item.get("model")))
            )
        else:
            inverters.append(SalicruInverter(sn=None, model=None))
    return inverters


def _parse_devices(value: Any) -> list[SalicruDevice]:
    if not isinstance(value, list):
        return []
    devices: list[SalicruDevice] = []
    for item in value:
        if isinstance(item, dict):
            devices.append(
                SalicruDevice(
                    iot_id=_as_str(item.get("iotId")),
                    status=_as_str(item.get("status")),
                    firmware=_as_str(item.get("firmware")),
                    inverters=_parse_inverters(item.get("inverters")),
                )
            )
        else:
            devices.append(SalicruDevice(iot_id=None, status=None, firmware=None, inverters=[]))
    return devices


def _parse_inverter_props(value: Any) -> list[SalicruInverterPower]:
    if not isinstance(value, list):
        return []
    props: list[SalicruInverterPower] = []
    for item in value:
        if isinstance(item, dict):
            props.append(
                SalicruInverterPower(
                    serial_number=_as_str(item.get("serialNumber")),
                    output_power=_as_float(item.get("outputPower")),
                )
            )
        else:
            props.append(SalicruInverterPower(serial_number=None, output_power=None))
    return props


@dataclass(frozen=True)
class SalicruInverter:
    sn: str | None
    model: str | None


@dataclass(frozen=True)
class SalicruDevice:
    iot_id: str | None
    status: str | None
    firmware: str | None
    inverters: list[SalicruInverter]


@dataclass(frozen=True)
class SalicruInverterPower:
    serial_number: str | None
    output_power: float | None


@dataclass(frozen=True)
class SalicruEquinoxData:
    plant_id: int
    timestamp: datetime | None
    daily_generation: float | None
    daily_consumption: float | None
    self_consumption: float | None
    import_energy: float | None
    export_energy: float | None
    power_daily_generation: float | None
    power_daily_consumption: float | None
    power_self_consumption: float | None
    grid_power: float | None
    inverter_alarms: list[Any]
    error_messages: list[Any]
    plant_status: str | None
    devices: list[SalicruDevice]
    inverters_props: list[SalicruInverterPower]

    @classmethod
    def from_payloads(
        cls, plant_id: int, real_time: Any, plant: Any
    ) -> SalicruEquinoxData:
        real_time = real_time if isinstance(real_time, dict) else {}
        plant = plant if isinstance(plant, dict) else {}
        return cls(
            plant_id=plant_id,
            timestamp=_parse_timestamp(real_time.get("timestamp")),
            daily_generation=_as_float(real_time.get("dailyGeneration")),
            daily_consumption=_as_float(real_time.get("dailyConsumption")),
            self_consumption=_as_float(real_time.get("selfConsumption")),
            import_energy=_as_float(real_time.get("importEnergy")),
            export_energy=_as_float(real_time.get("exportEnergy")),
            power_daily_generation=_as_float(real_time.get("powerDailyGeneration")),
            power_daily_consumption=_as_float(real_time.get("powerDailyConsumption")),
            power_self_consumption=_as_float(real_time.get("powerSelfConsumption")),
            grid_power=_as_float(real_time.get("gridPower")),
            inverter_alarms=_parse_alarms(real_time.get("inverterAlarms")),
            error_messages=_parse_error_messages(real_time.get("errorMessages")),
            plant_status=_as_str(plant.get("status")),
            devices=_parse_devices(plant.get("devices")),
            inverters_props=_parse_inverter_props(real_time.get("invertersProps")),
        )

    def is_stale(self, now: datetime | None = None) -> bool:
        if self.timestamp is None:
            return True
        if now is None:
            now = datetime.now(UTC)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        return now - self.timestamp > STALE_THRESHOLD


def resolve_poll_interval(options: Mapping[str, Any]) -> int:
    raw = options.get(CONF_POLL_INTERVAL, POLL_INTERVAL)
    if isinstance(raw, bool):
        seconds = POLL_INTERVAL
    else:
        try:
            seconds = int(raw)
        except (TypeError, ValueError, OverflowError):
            seconds = POLL_INTERVAL
    return max(seconds, MIN_POLL_INTERVAL)


class SalicruEquinoxCoordinator(DataUpdateCoordinator[SalicruEquinoxData]):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: SalicruEquinoxApiClient | None = None,
    ) -> None:
        self.entry = entry
        self.plant_id = entry.data[CONF_PLANT_ID]
        self.client = client or SalicruEquinoxApiClient(
            entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD]
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=resolve_poll_interval(entry.options)),
        )

    async def _fetch(self) -> tuple[dict[str, Any], dict[str, Any]]:
        real_time = await self.client.get_real_time(self.plant_id)
        plant = await self.client.get_plant(self.plant_id)
        return real_time, plant

    async def _async_update_data(self) -> SalicruEquinoxData:
        try:
            real_time, plant = await self._fetch()
        except SalicruAuthError:
            try:
                await self.client.reauthenticate()
            except SalicruAuthError as err:
                raise ConfigEntryAuthFailed(
                    "Salicru Equinox credentials are no longer valid"
                ) from err
            except (SalicruConnectionError, TimeoutError) as err:
                raise UpdateFailed("Unable to reauthenticate with Salicru Equinox") from err
            try:
                real_time, plant = await self._fetch()
            except (SalicruApiError, TimeoutError) as err:
                raise UpdateFailed(
                    "Failed to refresh Salicru Equinox data after reauthentication"
                ) from err
        except (SalicruApiError, TimeoutError) as err:
            raise UpdateFailed("Failed to refresh Salicru Equinox data") from err
        return SalicruEquinoxData.from_payloads(self.plant_id, real_time, plant)
