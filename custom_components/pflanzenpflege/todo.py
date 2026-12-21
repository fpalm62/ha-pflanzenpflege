"""One todo list with due care tasks, sorted by room."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PlantCareConfigEntry
from .const import DOMAIN, EVENT_FERTILIZED, EVENT_REPOTTED, EVENT_WATERED, SIGNAL_UPDATED
from .manager import KIND_FERTILIZING, KIND_REPOTTING, KIND_WATERING, KINDS, PlantCareManager

PARALLEL_UPDATES = 0

EVENT_FOR_KIND = {
    KIND_WATERING: EVENT_WATERED,
    KIND_FERTILIZING: EVENT_FERTILIZED,
    KIND_REPOTTING: EVENT_REPOTTED,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlantCareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the todo list."""
    async_add_entities([PlantCareTodoList(entry, entry.runtime_data.manager)])


class PlantCareTodoList(TodoListEntity):
    """Due care tasks, sorted by room, then plant."""

    _attr_has_entity_name = True
    _attr_translation_key = "care_tasks"
    _attr_should_poll = False
    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    def __init__(self, entry: PlantCareConfigEntry, manager: PlantCareManager) -> None:
        self._manager = manager
        self._attr_unique_id = f"{entry.entry_id}_care_tasks"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Pflanzenpflege"
        )

    @property
    def todo_items(self) -> list[TodoItem]:
        """Return tasks that are due today or overdue, sorted by room, plant and kind."""
        rows: list[TodoItem] = []
        for _key, (room, items) in self._manager.due_by_room().items():
            for plant, kind in sorted(items, key=lambda i: (i[0].name.casefold(), KINDS.index(i[1]))):
                due = dt_util.as_local(self._manager.status(plant, kind).due).date()
                rows.append(
                    TodoItem(
                        summary=f"{room}: {plant.name} {self._manager.task_text(plant, kind)}",
                        uid=f"{plant.plant_id}:{kind}",
                        status=TodoItemStatus.NEEDS_ACTION,
                        due=due,
                    )
                )
        return rows

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Checking off a task logs the care action."""
        if item.status != TodoItemStatus.COMPLETED or not item.uid:
            return
        plant_id, _, kind = item.uid.partition(":")
        if kind in EVENT_FOR_KIND:
            await self._manager.async_log(plant_id, EVENT_FOR_KIND[kind], note="todo")

    async def async_added_to_hass(self) -> None:
        """Refresh on care events and the hourly tick."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
