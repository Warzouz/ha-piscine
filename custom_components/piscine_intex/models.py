"""Lecture des données de l'analyseur WA510, sans dépendance à Home Assistant.

Le cloud Tuya renvoie, pour chaque appareil, un dictionnaire de points de
données (« DP ») et l'heure de leur dernière mise à jour. Ce module transforme
ces données brutes en mesures datées, vérifiées et prêtes à afficher.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any


@dataclass(frozen=True)
class Measure:
    """Description d'une mesure : point de données, échelle et plage plausible."""

    key: str
    dp: str
    scale: float
    minimum: float
    maximum: float
    decimals: int


# Correspondance des points de données vérifiée sur un WA510 réel :
# 108 = pH x 100 (780 -> 7,80), 102 = chlore libre x 100 (ppm),
# 111 = température en °C, 122 = pile en %, 118 = ORP tel que transmis.
MEASURES: dict[str, Measure] = {
    "ph": Measure("ph", "108", 0.01, 0.0, 14.0, 2),
    "free_chlorine": Measure("free_chlorine", "102", 0.01, 0.0, 20.0, 2),
    "orp": Measure("orp", "118", 1, 0, 2000, 0),
    "temperature": Measure("temperature", "111", 1, -5, 50, 1),
    "battery": Measure("battery", "122", 1, 0, 100, 0),
}

# Points de données dont le rôle n'est pas encore établi : exposés tels quels
# en diagnostic pour pouvoir les identifier plus tard.
MEASURE_DPS = frozenset(m.dp for m in MEASURES.values())

# Plages de confort usuelles pour une piscine au chlore.
TARGETS: dict[str, tuple[float, float]] = {
    "ph": (7.0, 7.6),
    "free_chlorine": (1.0, 3.0),
}


def ms_to_datetime(value: Any) -> datetime | None:
    """Convertit un horodatage Tuya (millisecondes) en datetime UTC."""
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        return None
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc)


def _decode(measure: Measure, raw: Any) -> float | int | None:
    if not isinstance(raw, (int, float)) or isinstance(raw, bool):
        return None
    value = raw * measure.scale
    if not measure.minimum <= value <= measure.maximum:
        return None
    if measure.decimals == 0:
        return int(round(value))
    return round(value, measure.decimals)


@dataclass(frozen=True)
class Reading:
    """Une valeur mesurée et l'heure à laquelle l'appareil l'a transmise."""

    value: float | int | None
    raw: Any
    reported_at: datetime | None


@dataclass
class AnalyzerState:
    """État complet de l'analyseur à un instant donné."""

    device_id: str
    name: str
    product_id: str
    cloud_online: bool
    last_report: datetime | None
    readings: dict[str, Reading] = field(default_factory=dict)
    extra_dps: dict[str, Any] = field(default_factory=dict)
    firmware: str | None = None

    def age(self, now: datetime) -> timedelta | None:
        """Temps écoulé depuis le dernier envoi de l'appareil."""
        if self.last_report is None:
            return None
        return now - self.last_report

    def is_fresh(self, now: datetime, max_age: timedelta) -> bool:
        """Vrai si l'appareil a transmis des données depuis moins de max_age."""
        age = self.age(now)
        return age is not None and age <= max_age

    def value(self, key: str, now: datetime, max_age: timedelta) -> float | int | None:
        """Valeur d'une mesure, ou None si elle manque ou est périmée."""
        if not self.is_fresh(now, max_age):
            return None
        reading = self.readings.get(key)
        return reading.value if reading else None

    def problems(self, now: datetime, max_age: timedelta) -> list[str]:
        """Liste des mesures hors de leur plage cible (vide si tout va bien)."""
        out: list[str] = []
        for key, (low, high) in TARGETS.items():
            value = self.value(key, now, max_age)
            if value is None:
                continue
            if value < low:
                out.append(f"{key}_low")
            elif value > high:
                out.append(f"{key}_high")
        return out


def parse_device(device: dict[str, Any]) -> AnalyzerState:
    """Transforme un appareil de la liste cloud en AnalyzerState."""
    info = device.get("dataPointInfo") or {}
    dps: dict[str, Any] = info.get("dps") or device.get("dps") or {}
    times: dict[str, Any] = info.get("dpsTime") or {}

    readings: dict[str, Reading] = {}
    for key, measure in MEASURES.items():
        if measure.dp in dps:
            raw = dps[measure.dp]
            readings[key] = Reading(
                value=_decode(measure, raw),
                raw=raw,
                reported_at=ms_to_datetime(times.get(measure.dp)),
            )

    last_report = ms_to_datetime(info.get("dpMaxTime"))
    if last_report is None:
        stamps = [ms_to_datetime(t) for t in times.values()]
        stamps = [s for s in stamps if s is not None]
        last_report = max(stamps) if stamps else None

    online = device.get("cloudOnline")
    if online is None:
        online = device.get("isOnline", False)

    firmware = (
        ((device.get("otaInfo") or {}).get("otaModuleMap") or {}).get("wifi") or {}
    ).get("verSw")

    return AnalyzerState(
        device_id=str(device.get("devId", "")),
        name=str(device.get("name") or "Analyseur piscine"),
        product_id=str(device.get("productId", "")),
        cloud_online=bool(online),
        last_report=last_report,
        readings=readings,
        extra_dps={k: v for k, v in dps.items() if k not in MEASURE_DPS},
        firmware=firmware,
    )


def is_analyzer(device: dict[str, Any], known_products: frozenset[str]) -> bool:
    """Reconnaît un analyseur WA510 dans la liste des appareils du compte."""
    if device.get("productId") in known_products:
        return True
    dps = (device.get("dataPointInfo") or {}).get("dps") or {}
    return MEASURES["ph"].dp in dps and MEASURES["temperature"].dp in dps
