"""Mémoire locale : mode hivernage et checklist en cours."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
import uuid

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .checklists import SUPPLIES, Step, items_for, legacy_key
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
        self.supplies: list[dict[str, Any]] = []
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.winter_mode = bool(data.get("winter_mode", False))
        self.items = list(data.get("items", []))
        changed = self._refresh_steps()
        if "supplies" in data:
            self.supplies = list(data["supplies"])
            changed = self._refresh_supplies() or changed
        else:
            # Première fois : liste de départ, tout « à contrôler ».
            self.supplies = [_item(step) for step in SUPPLIES]
            changed = True
        if changed:
            await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"winter_mode": self.winter_mode, "items": self.items, "supplies": self.supplies}

    def _refresh_supplies(self) -> bool:
        """Aligne les produits proposés sur la liste actuelle.

        Les lignes ajoutées à la main et celles déjà cochées « en stock » sont gardées.
        """
        steps = {step.key: step for step in SUPPLIES}
        fresh: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in self.supplies:
            key = item.get("key")
            if key is None:
                fresh.append(item)
            elif key in steps:
                seen.add(key)
                step = steps[key]
                fresh.append({**item, "summary": step.summary, "description": step.description})
            elif item.get("done"):
                fresh.append({**item, "key": None})
        fresh += [_item(step) for step in SUPPLIES if step.key not in seen and not self.supplies]
        changed = fresh != self.supplies
        self.supplies = fresh
        return changed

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
        self._store.async_delay_save(self._data, 1)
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

    def _list(self, supplies: bool) -> list[dict[str, Any]]:
        return self.supplies if supplies else self.items

    @callback
    def async_add(
        self, summary: str, description: str | None = None, supplies: bool = False
    ) -> None:
        self._list(supplies).append(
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
        supplies: bool = False,
    ) -> None:
        for item in self._list(supplies):
            if item["uid"] == uid:
                if summary is not None:
                    item["summary"] = summary
                if done is not None:
                    item["done"] = done
                if description is not None:
                    item["description"] = description
        self._changed()

    @callback
    def async_delete(self, uids: list[str], supplies: bool = False) -> None:
        kept = [item for item in self._list(supplies) if item["uid"] not in uids]
        if supplies:
            self.supplies = kept
        else:
            self.items = kept
        self._changed()

    @property
    def remaining(self) -> int:
        return sum(1 for item in self.items if not item["done"])
