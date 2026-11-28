"""Conseils d'entretien calculés par règles, sans IA ni coût.

Entrées : l'état de l'analyseur, le mode hivernage choisi par la famille et
les prévisions météo journalières. Sortie : une liste de conseils triés du plus
urgent au moins urgent, chacun avec un lien vers une source fiable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import IntEnum
from typing import Any

from .models import AnalyzerState

DOC_ANALYSEUR = "https://www.piscine-center.net/pdf/telechargement/76383/28607-notice-version-1-2--76383.pdf"
DOC_HIVERNAGE = "https://piscineinfoservice.com/hivernage/comment-hiverner-piscine-intex"
DOC_HIVERNAGE_HORS_SOL = "https://www.guide-piscine.fr/hivernage-type-piscine/hivernage-piscine-hors-sol-entretien-252_A"
DOC_PH = "https://www.guide-piscine.fr/traitement-de-l-eau/le-ph-de-l-eau-de-piscine-34_A"
DOC_SEL = "https://www.guide-piscine.fr/electrolyse-au-sel/l-electrolyse-au-sel-pour-piscine-58_A"
DOC_CHLORE = "https://www.guide-piscine.fr/traitement-de-l-eau/le-chlore-pour-piscine-38_A"

# Seuils (°C) : en dessous de 12 °C d'eau, les algues ne se développent presque
# plus ; c'est le repère habituel pour hiverner. On ressort au-dessus de 15 °C.
WATER_WINTER_BELOW = 12.0
AIR_WINTER_MAX_BELOW = 15.0
AIR_SPRING_MAX_ABOVE = 18.0
FROST_BELOW = 0.0
HARD_FROST_BELOW = -5.0
BATTERY_LOW = 20
# Notice du WA510 : ne pas laisser l'appareil dans une eau à moins de 5 °C.
ANALYZER_MIN_WATER = 5.0
# Pluie d'une journée (mm) à partir de laquelle la bâche d'hiver se charge d'eau.
HEAVY_RAIN_MM = 15.0
SNOW_CONDITIONS = {"snowy", "snowy-rainy"}
# Jours du mois où le suivi d'hiver est rappelé, et mois où l'analyseur rangé
# doit être rechargé (notice : tous les 3 mois ; hivernage commencé fin novembre).
WINTER_CHECK_DAYS = (1, 15)
ANALYZER_RECHARGE_MONTHS = (2, 5)
# Le chlore libre est calculé par l'appareil à partir de l'ORP et du pH.
CHLORINE_NOTE = " Valeur indicative (calculée par l'analyseur) : confirmer avec une bandelette."


class Severity(IntEnum):
    """Niveau d'un conseil (plus grand = plus urgent)."""

    INFO = 1
    CONSEIL = 2
    ACTION = 3
    URGENT = 4


@dataclass(frozen=True)
class DayForecast:
    """Prévision d'une journée (températures de l'air en °C)."""

    day: datetime
    temp_max: float | None
    temp_min: float | None
    precipitation: float | None = None
    condition: str | None = None


@dataclass(frozen=True)
class Advice:
    code: str
    severity: Severity
    title: str
    message: str
    url: str | None = None
    checks: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "niveau": self.severity.name.lower(),
            "titre": self.title,
            "message": self.message,
            "lien": self.url,
            "verifications": list(self.checks),
        }


def parse_forecast(rows: list[dict[str, Any]] | None) -> list[DayForecast]:
    """Lit la réponse de weather.get_forecasts (type daily)."""
    from homeassistant.util import dt as dt_util  # import tardif : module testable seul

    out: list[DayForecast] = []
    for row in rows or []:
        when = dt_util.parse_datetime(str(row.get("datetime", "")))
        if when is None:
            continue
        out.append(
            DayForecast(
                day=when,
                temp_max=_num(row.get("temperature")),
                temp_min=_num(row.get("templow")),
                precipitation=_num(row.get("precipitation")),
                condition=str(row["condition"]) if row.get("condition") else None,
            )
        )
    return out


def _num(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _fmt(value: float) -> str:
    return f"{value:.1f}".replace(".", ",").replace(",0", "")


def _week(forecast: list[DayForecast], now: datetime) -> list[DayForecast]:
    end = now + timedelta(days=7)
    return [d for d in forecast if now - timedelta(days=1) <= d.day <= end]


FROST_CHECKS = (
    "Filtration : la faire tourner la nuit (hors-gel) ou, si elle est arrêtée, vider pompe, cuve du filtre et tuyaux",
    "Ranger à l'abri du gel la pompe et le filtre s'ils sont démontés",
    "Mettre en place le flotteur ou coussin d'hivernage (compensateur de glace)",
    "Vérifier que la bâche est bien tendue et fixée",
    "Sortir l'analyseur de l'eau et le ranger hors gel",
)


WINTER_FROST_CHECKS = (
    "Coussin d'air toujours gonflé et au centre, sous la bâche",
    "Bâche tendue, cordon serré, pas de poche d'eau dessus",
    "Pompe, filtre, tuyaux et analyseur bien rangés hors gel",
    "Ne pas casser la glace si l'eau gèle : les éclats abîment le liner",
)


def _winter_advice(week: list[DayForecast], now: datetime, done: bool) -> list[Advice]:
    """Conseils propres à l'hivernage : charge sur la bâche et suivi régulier."""
    out: list[Advice] = []
    soon = [d for d in week if d.day <= now + timedelta(days=3)]
    snow = next((d for d in soon if d.condition in SNOW_CONDITIONS), None)
    rain = max((d.precipitation or 0.0 for d in soon), default=0.0)
    if snow is not None or rain >= HEAVY_RAIN_MM:
        what = (
            f"Neige annoncée le {snow.day:%d/%m}"
            if snow is not None
            else f"Forte pluie annoncée ({_fmt(rain)} mm sur une journée)"
        )
        out.append(
            Advice(
                code="bache_neige" if snow is not None else "bache_pluie",
                severity=Severity.ACTION,
                title="Bâche à dégager après " + ("la neige" if snow is not None else "la pluie"),
                message=(
                    f"{what}. Ensuite, enlever ce qui s'accumule sur la bâche d'hiver : "
                    "le poids tire sur le cordon et sur la structure."
                ),
                url=DOC_HIVERNAGE,
                checks=(
                    "Pousser l'eau ou la neige vers le bord avec un balai doux, sans monter dessus",
                    "Vérifier que le coussin d'air est toujours gonflé",
                    "Resserrer le cordon de la bâche",
                ),
            )
        )
    local = now.astimezone()
    if done and local.day in WINTER_CHECK_DAYS:
        checks = [
            "Enlever l'eau et les feuilles de la bâche",
            "Vérifier le cordon de la bâche et le coussin d'air",
            "Soulever un coin : l'eau doit rester claire, sans odeur ni dépôt vert",
            "Contrôler que les deux vannes ne fuient pas",
        ]
        if local.day == 1 and local.month in ANALYZER_RECHARGE_MONTHS:
            checks.append("Recharger l'analyseur rangé et remouiller les capuchons des capteurs")
        out.append(
            Advice(
                code="suivi_hiver",
                severity=Severity.ACTION,
                title="Contrôle d'hiver de la piscine",
                message="Tour de contrôle des 15 jours, 5 minutes.",
                url=DOC_HIVERNAGE,
                checks=tuple(checks),
            )
        )
    return out


def compute(
    state: AnalyzerState | None,
    winter_mode: bool,
    forecast: list[DayForecast],
    now: datetime,
    max_age: timedelta,
    salt: bool = False,
    checklist: list[dict[str, Any]] | None = None,
) -> list[Advice]:
    """Calcule les conseils du moment, du plus urgent au moins urgent."""
    advice: list[Advice] = []
    week = _week(forecast, now)
    mins = [d.temp_min for d in week if d.temp_min is not None]
    maxs = [d.temp_max for d in week if d.temp_max is not None]
    coldest = min(mins) if mins else None
    warm_days = sum(1 for t in maxs if t >= AIR_SPRING_MAX_ABOVE)

    fresh = state is not None and state.is_fresh(now, max_age)
    water = state.value("temperature", now, max_age) if state else None

    # --- Gel annoncé : valable en saison comme en hivernage ---
    if coldest is not None and coldest < FROST_BELOW:
        cold_day = next(d for d in week if d.temp_min == coldest)
        hard = coldest <= HARD_FROST_BELOW
        advice.append(
            Advice(
                code="gel_prevu",
                severity=Severity.URGENT if hard and not winter_mode else Severity.ACTION,
                title="Gel annoncé cette semaine",
                message=(
                    f"Jusqu'à {_fmt(coldest)} °C prévus le {cold_day.day:%d/%m}. "
                    "Vérifier la protection de la piscine contre le gel."
                ),
                url=DOC_HIVERNAGE_HORS_SOL,
                checks=FROST_CHECKS if not winter_mode else WINTER_FROST_CHECKS,
            )
        )

    steps = [
        item
        for item in checklist or []
        if item.get("key") and item["key"] != "w_winter_checks"
    ]
    todo = [item for item in steps if not item.get("done")]
    total = len(steps)
    if todo:
        advice.append(
            Advice(
                code="checklist_en_cours",
                severity=Severity.INFO,
                title=f"Prochaine étape : {todo[0]['summary']}",
                message=(
                    f"{'Mise en hivernage' if winter_mode else 'Remise en route'} : "
                    f"{total - len(todo)} étape(s) faite(s) sur {total}. "
                    f"{todo[0].get('description') or ''}"
                ).strip(),
                url=DOC_HIVERNAGE if winter_mode else None,
            )
        )

    if winter_mode:
        if maxs and warm_days >= 3 and (water is None or water >= 15):
            advice.append(
                Advice(
                    code="sortie_hivernage",
                    severity=Severity.CONSEIL,
                    title="Penser à sortir de l'hivernage",
                    message=(
                        f"{warm_days} jours à {int(AIR_SPRING_MAX_ABOVE)} °C ou plus cette semaine. "
                        "L'eau va se réchauffer : remise en route conseillée avant que les algues partent."
                    ),
                    url=DOC_HIVERNAGE,
                )
            )
        advice.extend(_winter_advice(week, now, done=bool(steps) and not todo))
        return _sorted(advice)

    # --- Saison : analyseur ---
    if state is None or not fresh:
        last = state.last_report if state else None
        when = f"depuis le {last.astimezone():%d/%m à %H:%M}" if last else "depuis longtemps"
        advice.append(
            Advice(
                code="analyseur_muet",
                severity=Severity.ACTION,
                title="L'analyseur n'envoie plus de mesures",
                message=(
                    f"Aucune mesure {when}. Vérifier qu'il est dans l'eau, "
                    "que sa batterie est chargée (autonomie d'environ 2 semaines) "
                    "et que le Wi-Fi 2,4 GHz atteint la piscine."
                ),
                url=DOC_ANALYSEUR,
            )
        )
    else:
        battery = state.value("battery", now, max_age)
        if battery is not None and battery <= BATTERY_LOW:
            advice.append(
                Advice(
                    code="pile_faible",
                    severity=Severity.CONSEIL,
                    title="Batterie de l'analyseur faible",
                    message=f"Batterie à {battery} %. La recharger (5 à 6 h sur sa station).",
                    url=DOC_ANALYSEUR,
                )
            )
        if water is not None and water < ANALYZER_MIN_WATER:
            advice.append(
                Advice(
                    code="analyseur_eau_froide",
                    severity=Severity.ACTION,
                    title="Sortir l'analyseur de l'eau",
                    message=(
                        f"Eau à {_fmt(water)} °C. La notice interdit de le laisser sous "
                        f"{int(ANALYZER_MIN_WATER)} °C : le ranger à l'intérieur, capteurs humides."
                    ),
                    url=DOC_ANALYSEUR,
                )
            )
        advice.extend(_water_advice(state, now, max_age, salt))

    # --- Saison : faut-il hiverner ? ---
    cold_week = len(maxs) >= 4 and max(maxs) < AIR_WINTER_MAX_BELOW
    if (water is not None and water < WATER_WINTER_BELOW) or cold_week:
        reason = (
            f"L'eau est à {_fmt(water)} °C"
            if water is not None and water < WATER_WINTER_BELOW
            else f"Pas plus de {_fmt(max(maxs))} °C prévus cette semaine"
        )
        advice.append(
            Advice(
                code="passer_hivernage",
                severity=Severity.CONSEIL,
                title="Moment de passer en hivernage",
                message=(
                    f"{reason}. Sous {int(WATER_WINTER_BELOW)} °C d'eau, les algues ne poussent "
                    "presque plus : c'est le bon moment pour hiverner (checklist dans HA)."
                ),
                url=DOC_HIVERNAGE,
            )
        )
    return _sorted(advice)


def _water_advice(
    state: AnalyzerState, now: datetime, max_age: timedelta, salt: bool = False
) -> list[Advice]:
    out: list[Advice] = []
    ph = state.value("ph", now, max_age)
    chlorine = state.value("free_chlorine", now, max_age)
    water = state.value("temperature", now, max_age)
    ph_ok = ph is None or 7.2 <= ph <= 7.6

    if ph is not None and ph > 7.6:
        out.append(
            Advice(
                code="ph_haut",
                severity=Severity.ACTION if ph >= 7.8 else Severity.CONSEIL,
                title="pH trop haut",
                message=(
                    f"pH à {_fmt(ph)} (cible 7,2 à 7,6). Ajouter du pH moins, filtration en marche, "
                    "puis remesurer après 6 h. Le chlore agit mal tant que le pH est haut."
                ),
                url=DOC_PH,
            )
        )
    elif ph is not None and ph < 7.2:
        out.append(
            Advice(
                code="ph_bas",
                severity=Severity.ACTION if ph <= 6.8 else Severity.CONSEIL,
                title="pH trop bas",
                message=f"pH à {_fmt(ph)} (cible 7,2 à 7,6). Ajouter du pH plus, filtration en marche.",
                url=DOC_PH,
            )
        )

    if chlorine is not None and chlorine < 1.0:
        shock = chlorine < 0.3 and water is not None and water >= 25
        first = "" if ph_ok else "Corriger d'abord le pH, puis "
        if salt:
            action = (
                "lancer le mode Boost du stérilisateur au sel et faire un chlore choc"
                if shock
                else "allonger la durée d'électrolyse du stérilisateur ; "
                "si rien ne change, contrôler le taux de sel (environ 3 g/L) et la cellule"
            )
        else:
            action = "faire un chlore choc" if shock else "relancer le chlore"
        out.append(
            Advice(
                code="chlore_choc" if shock else "chlore_bas",
                severity=Severity.URGENT if shock else Severity.ACTION,
                title="Chlore choc conseillé" if shock else "Chlore trop bas",
                message=(
                    f"Chlore libre à {_fmt(chlorine)} ppm (cible 1 à 3). "
                    f"{first}{action}"
                    + (f" : l'eau à {_fmt(water)} °C favorise les algues." if shock else ".")
                    + CHLORINE_NOTE
                ),
                url=DOC_CHLORE,
            )
        )
    elif chlorine is not None and chlorine > 5.0:
        out.append(
            Advice(
                code="chlore_trop_haut",
                severity=Severity.ACTION,
                title="Trop de chlore : baignade déconseillée",
                message=(
                    f"Chlore libre à {_fmt(chlorine)} ppm. "
                    + ("Arrêter le stérilisateur" if salt else "Arrêter le chlore")
                    + " et attendre moins de 3 ppm."
                    + CHLORINE_NOTE
                ),
                url=DOC_CHLORE,
            )
        )
    elif chlorine is not None and chlorine > 3.0:
        out.append(
            Advice(
                code="chlore_haut",
                severity=Severity.INFO,
                title="Chlore un peu haut",
                message=(
                    f"Chlore libre à {_fmt(chlorine)} ppm. "
                    + ("Réduire la durée d'électrolyse." if salt else "Réduire le chlore quelques jours.")
                ),
                url=DOC_CHLORE,
            )
        )

    if water is not None and water >= 28 and not any(a.code.startswith("chlore") for a in out):
        out.append(
            Advice(
                code="eau_chaude",
                severity=Severity.INFO,
                title="Eau chaude : surveiller le chlore",
                message=f"Eau à {_fmt(water)} °C : le chlore se consomme plus vite, filtrer plus longtemps.",
                url=DOC_CHLORE,
            )
        )
    return out


def _sorted(advice: list[Advice]) -> list[Advice]:
    return sorted(advice, key=lambda a: a.severity, reverse=True)


def weekly_outlook(forecast: list[DayForecast], now: datetime) -> dict[str, Any]:
    """Résumé chiffré de la semaine, pour l'affichage et pour la rédaction IA."""
    week = _week(forecast, now)
    mins = [d.temp_min for d in week if d.temp_min is not None]
    maxs = [d.temp_max for d in week if d.temp_max is not None]
    return {
        "jours": len(week),
        "temp_min": min(mins) if mins else None,
        "temp_max": max(maxs) if maxs else None,
        "jours_gel": sum(1 for t in mins if t < FROST_BELOW),
        "detail": [
            {"jour": d.day.date().isoformat(), "min": d.temp_min, "max": d.temp_max} for d in week
        ],
    }
