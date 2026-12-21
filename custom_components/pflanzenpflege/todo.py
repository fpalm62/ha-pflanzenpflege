"""One todo list with due care tasks, sorted by room."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PlantCareConfigEntry
from .const import DOMAIN, EVENT_FERTILIZED, EVENT_WATERED, SIGNAL_UPDATED
from .manager import KIND_FERTILIZING, KIND_WATERING, PlantCareManager
from .model import Plant

PARALLEL_UPDATES = 0

TEXT = {
    "de": {
        KIND_WATERING: "gießen",
        KIND_FERTILIZING: "düngen",
        "no_area": "Ohne Raum",
    },
    "en": {
        KIND_WATERING: "water",
        KIND_FERTILIZING: "fertilize",
        "no_area": "No room",
    },
}
EVENT_FOR_KIND = {KIND_WATERING: EVENT_WATERED, KIND_FERTILIZING: EVENT_FERTILIZED}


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

    def _area_name(self, plant: Plant, text: dict[str, str]) -> str:
        if plant.area_id:
            area = ar.async_get(self._manager.hass).async_get_area(plant.area_id)
            if area is not None:
                return area.name
        return text["no_area"]

    @property
    def todo_items(self) -> list[TodoItem]:
        """Return tasks that are due today or overdue."""
        hass = self._manager.hass
        text = TEXT["de"] if hass.config.language.startswith("de") else TEXT["en"]
        today = dt_util.now().date()
        rows: list[tuple[str, str, str, TodoItem]] = []
        for plant in self._manager.plants():
            area = self._area_name(plant, text)
            for kind in (KIND_WATERING, KIND_FERTILIZING):
                due = self._manager.status(plant, kind).due
                if dt_util.as_local(due).date() > today:
                    continue
                rows.append(
                    (
                        area.casefold(),
                        plant.name.casefold(),
                        kind,
                        TodoItem(
                            summary=f"{area}: {plant.name} {text[kind]}",
                            uid=f"{plant.plant_id}:{kind}",
                            status=TodoItemStatus.NEEDS_ACTION,
                            due=dt_util.as_local(due).date(),
                        ),
                    )
                )
        rows.sort(key=lambda r: r[:3])
        return [r[3] for r in rows]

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
