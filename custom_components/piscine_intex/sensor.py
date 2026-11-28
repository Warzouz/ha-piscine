"""Capteurs : mesures de l'eau, dernière mesure, conseils."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    CONCENTRATION_PARTS_PER_MILLION,
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PiscineConfigEntry
from .coordinator import PiscineCoordinator
from .entity import PiscineEntity
from .models import TARGETS

MEASURES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="ph",
        device_class=SensorDeviceClass.PH,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    SensorEntityDescription(
        key="free_chlorine",
        native_unit_of_measurement=CONCENTRATION_PARTS_PER_MILLION,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        icon="mdi:flask-outline",
    ),
    SensorEntityDescription(
        key="orp",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PiscineConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    entities: list[SensorEntity] = [MeasureSensor(coordinator, d) for d in MEASURES]
    entities += [LastReportSensor(coordinator), AdviceSensor(coordinator), SummarySensor(coordinator)]
    async_add_entities(entities)


class MeasureSensor(PiscineEntity, SensorEntity):
    """Une mesure de l'eau. Indisponible dès que la mesure est trop vieille."""

    def __init__(self, coordinator: PiscineCoordinator, description: SensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.is_fresh()

    @property
    def native_value(self) -> float | int | None:
        return self.coordinator.data.value(
            self.entity_description.key, dt_util.utcnow(), self.coordinator.max_age
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        reading = self.coordinator.data.readings.get(self.entity_description.key)
        attrs: dict[str, Any] = {
            "mesure_le": reading.reported_at.isoformat() if reading and reading.reported_at else None
        }
        if (target := TARGETS.get(self.entity_description.key)) is not None:
            attrs["cible_min"], attrs["cible_max"] = target
        return attrs


class LastReportSensor(PiscineEntity, SensorEntity):
    """Heure du dernier envoi de l'analyseur : toujours affichée, même périmée."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "last_report")

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.data.last_report

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        coordinator = self.coordinator
        return {
            "echecs_cloud_consecutifs": coordinator.consecutive_failures,
            "derniere_releve_reussie": (
                coordinator.last_success.isoformat() if coordinator.last_success else None
            ),
            "points_non_identifies": coordinator.data.extra_dps,
        }


class AdviceSensor(PiscineEntity, SensorEntity):
    """Nombre de conseils en cours ; le détail est dans les attributs."""

    _attr_icon = "mdi:clipboard-text-outline"

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "advice")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.advice)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        advice = self.coordinator.advice
        return {
            "niveau": advice[0].severity.name.lower() if advice else "ok",
            "principal": advice[0].title if advice else "Rien à faire",
            "conseils": [a.as_dict() for a in advice],
            "mode_hivernage": self.coordinator.store.winter_mode,
            "semaine": self.coordinator.outlook,
        }


class SummarySensor(PiscineEntity, SensorEntity):
    """État de la piscine en un mot : ok, a_surveiller, action, urgent, hivernage."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ok", "info", "conseil", "action", "urgent", "hivernage"]
    _attr_icon = "mdi:pool"

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "status")

    @property
    def native_value(self) -> str:
        # L'étape en cours d'une checklist est une information, pas un état de l'eau.
        advice = [a for a in self.coordinator.advice if a.code != "checklist_en_cours"]
        if advice:
            return advice[0].severity.name.lower()
        return "hivernage" if self.coordinator.store.winter_mode else "ok"
