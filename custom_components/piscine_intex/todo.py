"""Checklist à cocher : mise en hivernage ou remise en route."""
from __future__ import annotations

from typing import Any

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PiscineConfigEntry
from .checklists import title_for
from .coordinator import PiscineCoordinator
from .entity import PiscineEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PiscineConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([ChecklistEntity(entry.runtime_data.coordinator)])


class ChecklistEntity(PiscineEntity, TodoListEntity):
    _attr_icon = "mdi:format-list-checks"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, coordinator: PiscineCoordinator) -> None:
        super().__init__(coordinator, "checklist")

    @property
    def todo_items(self) -> list[TodoItem]:
        return [
            TodoItem(
                uid=item["uid"],
                summary=item["summary"],
                description=item.get("description") or None,
                status=TodoItemStatus.COMPLETED if item["done"] else TodoItemStatus.NEEDS_ACTION,
            )
            for item in self.coordinator.store.items
        ]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"liste": title_for(self.coordinator.store.winter_mode)}

    async def async_create_todo_item(self, item: TodoItem) -> None:
        self.coordinator.store.async_add(item.summary or "", item.description)

    async def async_update_todo_item(self, item: TodoItem) -> None:
        self.coordinator.store.async_update(
            item.uid or "",
            item.summary,
            None if item.status is None else item.status == TodoItemStatus.COMPLETED,
            item.description,
        )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        self.coordinator.store.async_delete(uids)
