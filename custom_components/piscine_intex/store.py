"""Mémoire locale : mode hivernage et checklist en cours."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
import uuid

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .checklists import items_for
from .const import DOMAIN

STORAGE_VERSION = 1


class PoolStore:
    """Garde le mode hivernage et les tâches cochées d'un redémarrage à l'autre."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")
        self.winter_mode = False
        self.items: list[dict[str, Any]] = []
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if data:
            self.winter_mode = bool(data.get("winter_mode", False))
            self.items = list(data.get("items", []))

    @callback
    def async_listen(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(
            lambda: {"winter_mode": self.winter_mode, "items": self.items}, 1
        )
        for listener in list(self._listeners):
            listener()

    @callback
    def async_set_winter_mode(self, winter_mode: bool) -> None:
        """Change de mode et prépare la checklist correspondante."""
        if winter_mode == self.winter_mode:
            return
        self.winter_mode = winter_mode
        self.items = [
            {"uid": uuid.uuid4().hex, "summary": text, "done": False}
            for text in items_for(winter_mode)
        ]
        self._changed()

    @callback
    def async_add(self, summary: str) -> None:
        self.items.append({"uid": uuid.uuid4().hex, "summary": summary, "done": False})
        self._changed()

    @callback
    def async_update(self, uid: str, summary: str | None, done: bool | None) -> None:
        for item in self.items:
            if item["uid"] == uid:
                if summary is not None:
                    item["summary"] = summary
                if done is not None:
                    item["done"] = done
        self._changed()

    @callback
    def async_delete(self, uids: list[str]) -> None:
        self.items = [item for item in self.items if item["uid"] not in uids]
        self._changed()

    @property
    def remaining(self) -> int:
        return sum(1 for item in self.items if not item["done"])
