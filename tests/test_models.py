"""Décodage des données de l'analyseur."""
from datetime import datetime, timedelta, timezone

from custom_components.piscine_intex.const import WA510_PRODUCT_IDS
from custom_components.piscine_intex.models import is_analyzer, parse_device

from .conftest import make_device

NOW = datetime.now(timezone.utc)
MAX_AGE = timedelta(hours=4)


def test_decode_real_values():
    """Valeurs relevées sur l'analyseur réel : 780 -> pH 7,8."""
    state = parse_device(make_device(**{"108": 780, "102": 0, "111": 31, "118": 6, "122": 97}))
    assert state.value("ph", NOW, MAX_AGE) == 7.8
    assert state.value("free_chlorine", NOW, MAX_AGE) == 0
    assert state.value("temperature", NOW, MAX_AGE) == 31
    assert state.value("orp", NOW, MAX_AGE) == 6
    assert state.value("battery", NOW, MAX_AGE) == 97
    assert state.firmware == "3.0.48"


def test_stale_values_are_hidden():
    """Le défaut d'origine : une mesure de 15 jours ne doit plus s'afficher."""
    state = parse_device(make_device(age=timedelta(days=15), online=False))
    assert not state.is_fresh(NOW, MAX_AGE)
    assert state.value("ph", NOW, MAX_AGE) is None
    assert state.cloud_online is False
    assert state.last_report is not None


def test_fresh_just_under_limit():
    state = parse_device(make_device(age=timedelta(hours=3, minutes=59)))
    assert state.is_fresh(NOW, MAX_AGE)


def test_implausible_values_rejected():
    state = parse_device(make_device(**{"108": 9900, "111": 200, "122": True}))
    assert state.value("ph", NOW, MAX_AGE) is None
    assert state.value("temperature", NOW, MAX_AGE) is None
    assert state.value("battery", NOW, MAX_AGE) is None


def test_missing_timestamps():
    device = make_device()
    device["dataPointInfo"].pop("dpMaxTime")
    device["dataPointInfo"]["dpsTime"] = {}
    state = parse_device(device)
    assert state.last_report is None
    assert state.value("ph", NOW, MAX_AGE) is None


def test_last_report_falls_back_to_dps_time():
    device = make_device()
    device["dataPointInfo"].pop("dpMaxTime")
    assert parse_device(device).last_report is not None


def test_unknown_dps_kept_for_diagnostics():
    state = parse_device(make_device())
    assert state.extra_dps == {"103": "green"}


def test_problems():
    state = parse_device(make_device(**{"108": 790, "102": 20}))
    assert state.problems(NOW, MAX_AGE) == ["ph_high", "free_chlorine_low"]


def test_is_analyzer():
    assert is_analyzer(make_device(), WA510_PRODUCT_IDS)
    assert is_analyzer({"productId": "autre", "dataPointInfo": {"dps": {"108": 1, "111": 2}}}, WA510_PRODUCT_IDS)
    assert not is_analyzer({"productId": "autre", "dataPointInfo": {"dps": {"1": True}}}, WA510_PRODUCT_IDS)
    assert not is_analyzer({}, WA510_PRODUCT_IDS)
