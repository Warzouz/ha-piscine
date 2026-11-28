"""Intégration complète dans Home Assistant."""
from datetime import timedelta
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.piscine_intex.api import IntexAuthError, IntexError, IntexSessionExpired
from custom_components.piscine_intex.checklists import REOPEN, WINTERIZE

from .conftest import make_device

P = "analyseur_piscine"


async def setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def tick(hass: HomeAssistant, minutes: int = 11) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=minutes))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_fresh_measures(hass, entry, client):
    await setup(hass, entry)
    assert hass.states.get(f"sensor.{P}_ph").state == "7.2"
    assert hass.states.get(f"sensor.{P}_free_chlorine").state == "1.5"
    assert hass.states.get(f"sensor.{P}_temperature").state == "26"
    assert hass.states.get(f"sensor.{P}_battery").state == "80"
    assert hass.states.get(f"binary_sensor.{P}_connection").state == STATE_ON
    assert hass.states.get(f"binary_sensor.{P}_stale_measurements").state == STATE_OFF
    assert hass.states.get(f"sensor.{P}_status").state == "ok"
    assert hass.states.get(f"sensor.{P}_advice").state == "0"
    client.login.assert_not_awaited()  # la session enregistrée est réutilisée


async def test_stale_measures_become_unavailable(hass, entry, client):
    """Le défaut de l'ancienne intégration : des valeurs figées affichées comme fraîches."""
    client.devices.return_value = [make_device(age=timedelta(days=15), online=False)]
    await setup(hass, entry)
    assert hass.states.get(f"sensor.{P}_ph").state == STATE_UNAVAILABLE
    assert hass.states.get(f"sensor.{P}_temperature").state == STATE_UNAVAILABLE
    assert hass.states.get(f"binary_sensor.{P}_connection").state == STATE_OFF
    assert hass.states.get(f"binary_sensor.{P}_stale_measurements").state == STATE_ON
    assert hass.states.get(f"sensor.{P}_last_measurement").state not in (STATE_UNAVAILABLE, "unknown")
    advice = hass.states.get(f"sensor.{P}_advice")
    assert advice.attributes["conseils"][0]["code"] == "analyseur_muet"


async def test_cloud_outage_keeps_recent_values(hass, entry, client):
    """Une panne passagère du cloud ne fait pas de trou dans les courbes."""
    await setup(hass, entry)
    client.devices.side_effect = IntexError("panne")
    await tick(hass)
    assert hass.states.get(f"sensor.{P}_ph").state == "7.2"
    assert hass.states.get(f"sensor.{P}_last_measurement").attributes["echecs_cloud_consecutifs"] == 1


async def test_values_expire_during_long_outage(hass, entry, client, freezer):
    await setup(hass, entry)
    client.devices.side_effect = IntexError("panne")
    freezer.tick(timedelta(hours=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(f"sensor.{P}_ph").state == STATE_UNAVAILABLE


async def test_session_expired_triggers_one_login(hass, entry, client):
    await setup(hass, entry)
    client.devices.side_effect = [IntexSessionExpired("expirée"), [make_device(**{"108": 730})]]
    await tick(hass)
    client.login.assert_awaited_once()
    assert hass.states.get(f"sensor.{P}_ph").state == "7.3"


async def test_bad_credentials_start_reauth(hass, entry, client):
    client.devices.side_effect = IntexAuthError("refus")
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert any(flow["context"]["source"] == "reauth" for flow in hass.config_entries.flow.async_progress())


async def test_cloud_down_at_start_retries(hass, entry, client):
    client.devices.side_effect = IntexError("panne")
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_winter_mode_and_checklist(hass, entry, client):
    client.devices.return_value = [make_device(age=timedelta(days=15), online=False)]
    await setup(hass, entry)
    switch = f"switch.{P}_winter_mode"
    todo = f"todo.{P}_checklist"
    assert hass.states.get(switch).state == STATE_OFF
    assert hass.states.get(todo).state == "0"

    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == STATE_ON
    assert hass.states.get(todo).state == str(len(WINTERIZE))
    # En hivernage, l'analyseur rangé n'est plus signalé comme un problème.
    assert hass.states.get(f"binary_sensor.{P}_stale_measurements").state == STATE_OFF
    assert hass.states.get(f"sensor.{P}_status").state == "hivernage"

    items = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo}, blocking=True, return_response=True
    )
    first = items[todo]["items"][0]
    await hass.services.async_call(
        "todo", "update_item", {"entity_id": todo, "item": first["uid"], "status": "completed"},
        blocking=True,
    )
    assert hass.states.get(todo).state == str(len(WINTERIZE) - 1)

    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(todo).state == str(len(REOPEN))
    assert hass.states.get(todo).attributes["liste"] == "Remise en route"


async def test_winter_mode_survives_reload(hass, entry, client):
    await setup(hass, entry)
    switch = f"switch.{P}_winter_mode"
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await tick(hass, 1)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == STATE_ON
    assert hass.states.get(f"todo.{P}_checklist").state == str(len(WINTERIZE))


async def test_forecast_feeds_advice(hass, entry, client):
    from homeassistant.core import SupportsResponse

    from custom_components.piscine_intex.const import CONF_SALT, CONF_WEATHER

    now = dt_util.utcnow()
    forecast = [
        {"datetime": (now + timedelta(days=i)).isoformat(), "temperature": 5, "templow": -4}
        for i in range(7)
    ]
    hass.services.async_register(
        "weather",
        "get_forecasts",
        AsyncMock(return_value={"weather.maison": {"forecast": forecast}}),
        supports_response=SupportsResponse.ONLY,
    )
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry, options={CONF_SALT: True, CONF_WEATHER: "weather.maison"}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    advice = hass.states.get(f"sensor.{P}_advice")
    codes = [a["code"] for a in advice.attributes["conseils"]]
    assert "gel_prevu" in codes and "passer_hivernage" in codes
    assert advice.attributes["semaine"]["temp_min"] == -4


async def test_unload(hass, entry, client):
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_checklist_has_descriptions(hass, entry, client):
    await setup(hass, entry)
    switch = f"switch.{P}_winter_mode"
    todo = f"todo.{P}_checklist"
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await hass.async_block_till_done()
    items = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo}, blocking=True, return_response=True
    )
    rows = items[todo]["items"]
    assert all(row.get("description") for row in rows)
    assert all(len(row["summary"]) <= 36 for row in rows)
    assert all("Notice" in row["description"] for row in rows)
    tips = hass.states.get(todo).attributes["conseils"]
    assert {tip["uid"] for tip in tips} <= {row["uid"] for row in rows}
    assert tips and all(tip["source"] and tip["lien"].startswith("https://") for tip in tips)


def test_old_checklist_is_upgraded_and_keeps_ticks():
    from custom_components.piscine_intex.store import PoolStore

    store = PoolStore.__new__(PoolStore)
    store.winter_mode = True
    store.items = [
        {"uid": "a", "summary": "Attendre une eau à moins de 12 °C avant de commencer", "done": True},
        {"uid": "b", "summary": "Nettoyer le bassin : épuisette, brosse, robot (fond et parois)", "done": True},
        {"uid": "c", "summary": "Régler le pH entre 7,0 et 7,4", "done": False},
        {"uid": "d", "summary": "Acheter des bandelettes", "done": False},
    ]
    assert store._refresh_steps() is True
    by_key = {item["key"]: item for item in store.items if item["key"]}
    assert [item["key"] for item in store.items[: len(WINTERIZE)]] == [s.key for s in WINTERIZE]
    assert by_key["w_clean"]["done"] and "w_temp" not in by_key
    assert not by_key["w_valves"]["done"] and not by_key["w_decision"]["done"]
    assert store.items[-1]["summary"] == "Acheter des bandelettes"
    # Une seconde passe ne change plus rien et garde les identifiants.
    uids = [item["uid"] for item in store.items]
    assert store._refresh_steps() is False
    assert [item["uid"] for item in store.items] == uids


async def test_supplies_list(hass, entry, client):
    from custom_components.piscine_intex.checklists import SUPPLIES

    await setup(hass, entry)
    todo = f"todo.{P}_supplies"
    assert hass.states.get(todo).state == str(len(SUPPLIES))
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": todo, "item": "Anti-algues"}, blocking=True
    )
    items = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo}, blocking=True, return_response=True
    )
    rows = items[todo]["items"]
    assert rows[-1]["summary"] == "Anti-algues"
    await hass.services.async_call(
        "todo", "update_item", {"entity_id": todo, "item": rows[0]["uid"], "status": "completed"},
        blocking=True,
    )
    await hass.services.async_call(
        "todo", "remove_item", {"entity_id": todo, "item": rows[1]["uid"]}, blocking=True
    )
    state = hass.states.get(todo)
    assert state.state == str(len(SUPPLIES) - 1)
    assert rows[0]["summary"] not in state.attributes["a_racheter"]
    # La checklist d'hivernage n'est pas touchée par la liste des produits.
    assert hass.states.get(f"todo.{P}_checklist").state == "0"


def test_supplies_are_shortened_but_ticks_and_own_lines_stay():
    from custom_components.piscine_intex.checklists import SUPPLIES
    from custom_components.piscine_intex.store import PoolStore

    store = PoolStore.__new__(PoolStore)
    store.supplies = [
        {"uid": "a", "key": "s_salt", "summary": "Sel pour piscine", "description": "x", "done": True},
        {"uid": "b", "key": "s_grease", "summary": "Graisse silicone", "description": "x", "done": False},
        {"uid": "c", "key": "s_patch", "summary": "Rustines pour liner", "description": "x", "done": True},
        {"uid": "d", "key": None, "summary": "Anti-algues", "description": None, "done": False},
    ]
    assert store._refresh_supplies() is True
    assert [i["summary"] for i in store.supplies] == ["Sel pour piscine", "Rustines pour liner", "Anti-algues"]
    assert store.supplies[0]["done"] and "Notice filtre" in store.supplies[0]["description"]
    assert store._refresh_supplies() is False
    assert len(SUPPLIES) == 6
