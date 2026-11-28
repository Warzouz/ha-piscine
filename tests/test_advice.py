"""Règles de conseil."""
from datetime import datetime, timedelta, timezone

from custom_components.piscine_intex.advice import (
    DayForecast,
    Severity,
    compute,
    weekly_outlook,
)
from custom_components.piscine_intex.models import parse_device

from .conftest import make_device

NOW = datetime.now(timezone.utc)
MAX_AGE = timedelta(hours=4)


def week(tmax: float, tmin: float, days: int = 7) -> list[DayForecast]:
    return [DayForecast(NOW + timedelta(days=i), tmax, tmin) for i in range(days)]


def codes(advice) -> list[str]:
    return [a.code for a in advice]


def run(device=None, winter=False, forecast=None, salt=True):
    state = parse_device(device) if device else None
    return compute(state, winter, forecast or week(28, 16), NOW, MAX_AGE, salt=salt)


def test_all_good():
    assert run(make_device()) == []


def test_ph_high_and_chlorine_low_orders_ph_first_in_message():
    advice = run(make_device(**{"108": 790, "102": 40}))
    assert set(codes(advice)) == {"ph_haut", "chlore_bas"}
    chlore = next(a for a in advice if a.code == "chlore_bas")
    assert "Corriger d'abord le pH" in chlore.message
    assert "électrolyse" in chlore.message
    assert chlore.url


def test_chlorine_wording_without_salt():
    advice = run(make_device(**{"102": 40}), salt=False)
    assert "relancer le chlore" in advice[0].message


def test_shock_when_no_chlorine_and_warm_water():
    advice = run(make_device(**{"102": 0, "111": 29}))
    assert advice[0].code == "chlore_choc"
    assert advice[0].severity is Severity.URGENT


def test_too_much_chlorine():
    assert "chlore_trop_haut" in codes(run(make_device(**{"102": 650})))


def test_ph_low():
    assert codes(run(make_device(**{"108": 670}))) == ["ph_bas"]


def test_silent_analyzer_in_season():
    advice = run(make_device(age=timedelta(days=15), online=False))
    assert codes(advice) == ["analyseur_muet"]
    assert "Aucune mesure depuis le" in advice[0].message


def test_no_state_at_all():
    assert codes(run(None)) == ["analyseur_muet"]


def test_silent_analyzer_ignored_in_winter():
    """En hivernage, l'analyseur est rangé : son silence est normal."""
    assert run(make_device(age=timedelta(days=15)), winter=True, forecast=week(8, 3)) == []


def test_low_battery():
    assert "pile_faible" in codes(run(make_device(**{"122": 15})))


def test_suggest_winter_on_cold_water():
    advice = run(make_device(**{"111": 11}), forecast=week(16, 6))
    assert "passer_hivernage" in codes(advice)


def test_suggest_winter_on_cold_week_even_without_analyzer():
    advice = run(make_device(age=timedelta(days=3)), forecast=week(10, 2))
    assert "passer_hivernage" in codes(advice)


def test_no_winter_suggestion_in_summer():
    assert "passer_hivernage" not in codes(run(make_device()))


def test_remove_analyzer_from_cold_water():
    advice = run(make_device(**{"111": 4}), forecast=week(9, 2))
    assert "analyseur_eau_froide" in codes(advice)


def test_frost_in_season_lists_checks():
    advice = run(make_device(**{"111": 13}), forecast=week(6, -6))
    frost = advice[0]
    assert frost.code == "gel_prevu"
    assert frost.severity is Severity.URGENT
    assert len(frost.checks) == 5
    assert "-6" in frost.message


def test_frost_in_winter_mode_is_shorter():
    advice = run(None, winter=True, forecast=week(4, -2))
    assert codes(advice) == ["gel_prevu"]
    assert advice[0].severity is Severity.ACTION
    assert len(advice[0].checks) == 4


def test_suggest_reopening():
    assert codes(run(None, winter=True, forecast=week(21, 9))) == ["sortie_hivernage"]


def test_no_reopening_when_cold():
    assert run(None, winter=True, forecast=week(12, 3)) == []


def test_sorted_by_severity():
    advice = run(make_device(**{"102": 0, "111": 29, "108": 765, "122": 10}))
    levels = [a.severity for a in advice]
    assert levels == sorted(levels, reverse=True)


def test_weekly_outlook():
    out = weekly_outlook(week(5, -3, days=10), NOW)
    assert out["temp_min"] == -3 and out["temp_max"] == 5
    assert out["jours_gel"] == out["jours"] <= 8


def test_as_dict_is_serialisable():
    import json

    advice = run(make_device(**{"108": 790}))
    assert json.dumps([a.as_dict() for a in advice])


def _steps(done: int):
    from custom_components.piscine_intex.checklists import WINTERIZE

    return [
        {"key": s.key, "summary": s.summary, "description": s.description, "done": i < done}
        for i, s in enumerate(WINTERIZE)
    ]


def test_next_step_is_shown_while_winterizing():
    advice = compute(None, True, week(12, 3), NOW, MAX_AGE, checklist=_steps(4))
    assert codes(advice) == ["checklist_en_cours"]
    assert "pH" in advice[0].title and "4 étape(s) faite(s) sur 16" in advice[0].message


def test_cover_alert_on_heavy_rain_and_snow():
    rain = [DayForecast(NOW + timedelta(days=1), 9, 4, precipitation=22.0)]
    assert codes(compute(None, True, rain, NOW, MAX_AGE)) == ["bache_pluie"]
    snow = [DayForecast(NOW + timedelta(days=2), 2, 1, condition="snowy")]
    assert codes(compute(None, True, snow, NOW, MAX_AGE)) == ["bache_neige"]
    far = [DayForecast(NOW + timedelta(days=6), 9, 4, precipitation=40.0)]
    assert compute(None, True, far, NOW, MAX_AGE) == []


def test_winter_check_twice_a_month_once_checklist_done():
    done = _steps(99)
    first = datetime(2027, 2, 1, 9, tzinfo=timezone.utc)
    advice = compute(None, True, [], first, MAX_AGE, checklist=done)
    assert codes(advice) == ["suivi_hiver"]
    assert any("Recharger l'analyseur" in c for c in advice[0].checks)
    other = datetime(2027, 2, 7, 9, tzinfo=timezone.utc)
    assert compute(None, True, [], other, MAX_AGE, checklist=done) == []
    # Tant que la mise en hivernage n'est pas finie, pas de rappel de suivi.
    assert codes(compute(None, True, [], first, MAX_AGE, checklist=_steps(3))) == ["checklist_en_cours"]
