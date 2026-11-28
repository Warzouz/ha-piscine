"""Interrupteur du mode hivernage, basculé par la famille."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PiscineConfigEntry
from .coordinator import PiscineCoordinator
from .entity import PiscineEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PiscineConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([WinterModeSwitch(entry.runtime_data.coordinator)])


class WinterModeSwitch(PiscineEntity, SwitchEntity):
    _attr_icon = "mdi:snowflake"

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "winter_mode")

    @property
    def is_on(self) -> bool:
        return self.coordinator.store.winter_mode

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.store.async_set_winter_mode(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.store.async_set_winter_mode(False)
