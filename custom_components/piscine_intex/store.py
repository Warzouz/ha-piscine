"""Mémoire locale : mode hivernage et checklist en cours."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
import uuid

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .checklists import Step, items_for, legacy_key
from .const import DOMAIN

STORAGE_VERSION = 1


def _item(step: Step, done: bool = False) -> dict[str, Any]:
    return {
        "uid": uuid.uuid4().hex,
        "key": step.key,
        "summary": step.summary,
        "description": step.description,
        "done": done,
    }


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
            if self._refresh_steps():
                self._store.async_delay_save(
                    lambda: {"winter_mode": self.winter_mode, "items": self.items}, 1
                )

    def _refresh_steps(self) -> bool:
        """Aligne la liste en cours sur le texte actuel des étapes.

        Les cases cochées et les tâches ajoutées à la main sont gardées.
        """
        steps = items_for(self.winter_mode)
        if not self.items:
            return False
        known: dict[str, dict[str, Any]] = {}
        extras: list[dict[str, Any]] = []
        for item in self.items:
            key = item.get("key") or legacy_key(item.get("summary", ""))
            if key is None:
                extras.append({"key": None, "description": None, **item})
            elif key in known:
                known[key]["done"] = known[key]["done"] and item.get("done", False)
            else:
                known[key] = {**item, "key": key}
        if not known:
            return False
        fresh = []
        for step in steps:
            old = known.get(step.key)
            item = _item(step, bool(old and old.get("done")))
            if old and old.get("key") == step.key and "description" in old:
                item["uid"] = old["uid"]
            fresh.append(item)
        fresh += extras
        changed = fresh != self.items
        self.items = fresh
        return changed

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
        self.items = [_item(step) for step in items_for(winter_mode)]
        self._changed()

    @callback
    def async_add(self, summary: str, description: str | None = None) -> None:
        self.items.append(
            {
                "uid": uuid.uuid4().hex,
                "key": None,
                "summary": summary,
                "description": description,
                "done": False,
            }
        )
        self._changed()

    @callback
    def async_update(
        self,
        uid: str,
        summary: str | None,
        done: bool | None,
        description: str | None = None,
    ) -> None:
        for item in self.items:
            if item["uid"] == uid:
                if summary is not None:
                    item["summary"] = summary
                if done is not None:
                    item["done"] = done
                if description is not None:
                    item["description"] = description
        self._changed()

    @callback
    def async_delete(self, uids: list[str]) -> None:
        self.items = [item for item in self.items if item["uid"] not in uids]
        self._changed()

    @property
    def remaining(self) -> int:
        return sum(1 for item in self.items if not item["done"])
