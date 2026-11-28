"""Base commune des entités."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import PiscineCoordinator


class PiscineEntity(CoordinatorEntity[PiscineCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: PiscineCoordinator, key: str) -> None:
        super().__init__(coordinator)
        state = coordinator.data
        self._attr_unique_id = f"{state.device_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, state.device_id)},
            name=state.name,
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=state.firmware,
        )

    @property
    def available(self) -> bool:
        # Une panne passagère du cloud ne doit pas faire de trou : l'entité
        # reste disponible tant que le dernier état connu existe.
        return self.coordinator.data is not None
