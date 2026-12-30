"""Sensor platform for the Salicru Equinox integration."""

from __future__ import annotations

import json
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import (
    SalicruEquinoxCoordinator,
    SalicruEquinoxData,
    SalicruInverter,
    SalicruInverterPower,
)


def _plant_device_info(entry: ConfigEntry, data: SalicruEquinoxData) -> DeviceInfo:
    info = DeviceInfo(
        identifiers={(DOMAIN, str(data.plant_id))},
        name=entry.title or f"Salicru Equinox {data.plant_id}",
        manufacturer="Salicru",
    )
    if data.devices:
        device = data.devices[0]
        inverter = device.inverters[0] if device.inverters else None
        if inverter is not None and inverter.model:
            info["model"] = inverter.model
        if device.firmware:
            info["sw_version"] = device.firmware
        serial_number = device.iot_id or (inverter.sn if inverter is not None else None)
        if serial_number:
            info["serial_number"] = serial_number
    return info


class SalicruEquinoxSensor(CoordinatorEntity[SalicruEquinoxCoordinator], SensorEntity):
    """Base sensor for plant-level values."""

    _attr_has_entity_name = True
    _key: str
    staleness_sensitive: bool = True

    def __init__(self, coordinator: SalicruEquinoxCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.plant_id}_{self._key}"
        self._attr_translation_key = self._key
        self._attr_device_info = _plant_device_info(coordinator.entry, coordinator.data)

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        if not self.staleness_sensitive:
            return True
        data = self.coordinator.data
        return data is not None and not data.is_stale()


class _PlantEnergySensor(SalicruEquinoxSensor):
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 2
    _value_field: str

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if data is None:
            return None
        return getattr(data, self._value_field)


class _PlantPowerSensor(SalicruEquinoxSensor):
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3
    _value_field: str

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if data is None:
            return None
        return getattr(data, self._value_field)


class PlantPowerSensor(_PlantPowerSensor):
    _key = "plant_power"

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if data is None:
            return None
        if data.power_daily_generation is not None:
            return data.power_daily_generation
        values = [
            prop.output_power
            for prop in data.inverters_props
            if prop.output_power is not None
        ]
        return sum(values) if values else None


class DailyGenerationSensor(_PlantEnergySensor):
    _key = "daily_generation"
    _value_field = "daily_generation"


class DailyConsumptionSensor(_PlantEnergySensor):
    _key = "daily_consumption"
    _value_field = "daily_consumption"


class ImportEnergySensor(_PlantEnergySensor):
    _key = "import_energy"
    _value_field = "import_energy"


class ExportEnergySensor(_PlantEnergySensor):
    _key = "export_energy"
    _value_field = "export_energy"


class SelfConsumptionSensor(_PlantEnergySensor):
    _key = "self_consumption"
    _value_field = "self_consumption"


class GridPowerSensor(_PlantPowerSensor):
    _key = "grid_power"
    _value_field = "grid_power"


class PlantDemandSensor(_PlantPowerSensor):
    _key = "plant_demand"
    _value_field = "power_daily_consumption"


class AlarmCountSensor(SalicruEquinoxSensor):
    _key = "alarm_count"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    staleness_sensitive = False

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        if data is None:
            return None
        return len(data.inverter_alarms)


class AlarmsSensor(SalicruEquinoxSensor):
    _key = "alarms"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    staleness_sensitive = False

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data
        if data is None or not data.inverter_alarms:
            return None
        return json.dumps(data.inverter_alarms, ensure_ascii=False)


class PlantStatusSensor(SalicruEquinoxSensor):
    _key = "plant_status"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    staleness_sensitive = False

    @property
    def native_value(self) -> str | None:
        data = self.coordinator.data
        if data is None:
            return None
        return data.plant_status


class LastUpdateSensor(SalicruEquinoxSensor):
    _key = "last_update"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    staleness_sensitive = True

    @property
    def native_value(self) -> datetime | None:
        data = self.coordinator.data
        if data is None:
            return None
        return data.timestamp


def _flatten_inverters(
    data: SalicruEquinoxData,
) -> list[tuple[int, SalicruInverter]]:
    inverters: list[tuple[int, SalicruInverter]] = []
    for device in data.devices:
        for inverter in device.inverters:
            inverters.append((len(inverters), inverter))
    return inverters


def _match_inverter_props(
    inverter: SalicruInverter,
    index: int,
    props: list[SalicruInverterPower],
) -> SalicruInverterPower | None:
    if inverter.sn:
        for prop in props:
            if prop.serial_number == inverter.sn:
                return prop
    if 0 <= index < len(props):
        return props[index]
    return None


def _inverter_device_info(
    plant_id: int, index: int, inverter: SalicruInverter
) -> DeviceInfo:
    identity = inverter.sn if inverter.sn else str(index)
    info = DeviceInfo(
        identifiers={(DOMAIN, f"{plant_id}_{identity}")},
        name=f"Inverter {identity}",
        manufacturer="Salicru",
        via_device=(DOMAIN, str(plant_id)),
    )
    if inverter.model:
        info["model"] = inverter.model
    if inverter.sn:
        info["serial_number"] = inverter.sn
    return info


class SalicruInverterPowerSensor(SalicruEquinoxSensor):
    _key = "inverter_power"
    _attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 3

    def __init__(
        self,
        coordinator: SalicruEquinoxCoordinator,
        index: int,
        inverter: SalicruInverter,
        props: SalicruInverterPower,
    ) -> None:
        super().__init__(coordinator)
        self._index = index
        self._inverter = inverter
        self._initial_props = props
        identity = inverter.sn if inverter.sn else str(index)
        self._attr_unique_id = f"{coordinator.plant_id}_{identity}_inverter_power"
        self._attr_device_info = _inverter_device_info(
            coordinator.plant_id, index, inverter
        )

    @property
    def _props(self) -> SalicruInverterPower:
        data = self.coordinator.data
        if data is not None:
            matched = _match_inverter_props(
                self._inverter, self._index, data.inverters_props
            )
            if matched is not None:
                return matched
        return self._initial_props

    @property
    def native_value(self) -> float | None:
        return self._props.output_power

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"serialNumber": self._props.serial_number}


def build_entities(
    entry: ConfigEntry, data: SalicruEquinoxData
) -> list[SalicruEquinoxSensor]:
    coordinator: SalicruEquinoxCoordinator = entry.runtime_data
    entities: list[SalicruEquinoxSensor] = [
        PlantPowerSensor(coordinator),
        DailyGenerationSensor(coordinator),
        DailyConsumptionSensor(coordinator),
        ImportEnergySensor(coordinator),
        ExportEnergySensor(coordinator),
        SelfConsumptionSensor(coordinator),
        GridPowerSensor(coordinator),
        PlantDemandSensor(coordinator),
        AlarmCountSensor(coordinator),
        AlarmsSensor(coordinator),
        PlantStatusSensor(coordinator),
        LastUpdateSensor(coordinator),
    ]
    for index, inverter in _flatten_inverters(data):
        props = _match_inverter_props(inverter, index, data.inverters_props)
        if props is not None:
            entities.append(
                SalicruInverterPowerSensor(coordinator, index, inverter, props)
            )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SalicruEquinoxCoordinator = entry.runtime_data
    data = coordinator.data
    if data is not None:
        async_add_entities(build_entities(entry, data))
