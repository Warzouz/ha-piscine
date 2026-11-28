"""Piscine Intex : analyseur d'eau WA510, mode hivernage et conseils d'entretien."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import IntexClient
from .const import CONF_CLIENT_ID, CONF_SESSION
from .coordinator import PiscineCoordinator
from .store import PoolStore

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.SWITCH, Platform.TODO]


@dataclass
class PiscineRuntime:
    coordinator: PiscineCoordinator
    store: PoolStore


type PiscineConfigEntry = ConfigEntry[PiscineRuntime]


async def async_setup_entry(hass: HomeAssistant, entry: PiscineConfigEntry) -> bool:
    session = entry.data.get(CONF_SESSION) or {}
    client = IntexClient(
        async_get_clientsession(hass),
        entry.data[CONF_CLIENT_ID],
        sid=session.get("sid", ""),
        ecode=session.get("ecode", ""),
    )
    store = PoolStore(hass, entry.entry_id)
    await store.async_load()
    coordinator = PiscineCoordinator(hass, entry, client, store)
    await coordinator.async_config_entry_first_refresh()

    def _mode_changed() -> None:
        coordinator.recompute()
        coordinator.async_update_listeners()

    entry.async_on_unload(store.async_listen(_mode_changed))
    entry.runtime_data = PiscineRuntime(coordinator, store)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: PiscineConfigEntry) -> None:
    # La session est réécrite dans entry.data à chaque reconnexion : on ne
    # recharge que si les options ont changé.
    runtime = entry.runtime_data
    if runtime.coordinator.options_snapshot != dict(entry.options):
        await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PiscineConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
