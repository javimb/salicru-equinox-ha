"""Binary sensor platform for the Salicru Equinox integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import SalicruEquinoxCoordinator
from .sensor import plant_device_info


class PlantConnectedBinarySensor(
    CoordinatorEntity[SalicruEquinoxCoordinator], BinarySensorEntity
):
    """Whether the plant is reporting as connected."""

    _attr_has_entity_name = True
    _attr_translation_key = "plant_connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: SalicruEquinoxCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.plant_id}_plant_connected"
        self._attr_device_info = plant_device_info(coordinator.entry, coordinator.data)

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data
        if data is None or data.is_stale() or not data.devices:
            return False
        return all(device.status == "CONNECTED" for device in data.devices)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SalicruEquinoxCoordinator = entry.runtime_data
    if coordinator.data is not None:
        async_add_entities([PlantConnectedBinarySensor(coordinator)])
