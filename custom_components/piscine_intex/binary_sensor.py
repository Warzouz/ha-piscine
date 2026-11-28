"""Capteurs binaires : connexion de l'analyseur et fraîcheur des mesures."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PiscineConfigEntry
from .coordinator import PiscineCoordinator
from .entity import PiscineEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PiscineConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities([OnlineSensor(coordinator), StaleSensor(coordinator)])


class OnlineSensor(PiscineEntity, BinarySensorEntity):
    """Vrai quand le cloud voit l'analyseur connecté."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "online")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.cloud_online


class StaleSensor(PiscineEntity, BinarySensorEntity):
    """Vrai quand les mesures sont trop vieilles, hors hivernage."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "stale")

    @property
    def is_on(self) -> bool:
        return not self.coordinator.store.winter_mode and not self.coordinator.is_fresh()
