"""Sensors: next watering and next fertilizing per plant."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import voluptuous as vol

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PlantCareConfigEntry
from .care import fertilizing_interval_days, next_due, watering_interval_days
from .const import (
    DOMAIN,
    EVENT_FERTILIZED,
    EVENT_TYPES,
    EVENT_WATERED,
    SIGNAL_PLANT_UPDATED,
    SUBENTRY_PLANT,
)
from .history import HistoryStore
from .model import Plant

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PlantCareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create sensors for every plant."""
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        "log_care",
        {
            vol.Required("type"): vol.In(EVENT_TYPES),
            vol.Optional("note"): cv.string,
        },
        "async_log_care",
    )

    history = entry.runtime_data.history
    for subentry_id, subentry in entry.subentries.items():
        if subentry.subentry_type != SUBENTRY_PLANT:
            continue
        plant = Plant.from_subentry(subentry_id, subentry.title, dict(subentry.data))
        async_add_entities(
            [
                PlantDueSensor(plant, history, "next_watering", EVENT_WATERED, watering_interval_days),
                PlantDueSensor(plant, history, "next_fertilizing", EVENT_FERTILIZED, fertilizing_interval_days),
            ],
            config_subentry_id=subentry_id,
        )


class PlantDueSensor(SensorEntity):
    """Timestamp when a care action is next due."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_should_poll = False

    def __init__(
        self,
        plant: Plant,
        history: HistoryStore,
        key: str,
        event_type: str,
        interval: Callable[[Plant], float],
    ) -> None:
        self._plant = plant
        self._history = history
        self._event_type = event_type
        self._interval = interval
        self._attr_translation_key = key
        self._attr_unique_id = f"{plant.plant_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, plant.plant_id)},
            name=plant.name,
            model=plant.species,
            manufacturer="Pflanzenpflege",
            suggested_area=plant.area_id,
        )

    @property
    def native_value(self) -> datetime:
        """Return the next due time."""
        last = self._history.last(self._plant.plant_id, self._event_type)
        if last is None:
            start = self._plant.created_at or dt_util.now().date()
            last = dt_util.start_of_local_day(start)
        return next_due(last, self._interval(self._plant))

    async def async_added_to_hass(self) -> None:
        """Refresh when the history of this plant changes."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_PLANT_UPDATED.format(self._plant.plant_id),
                self._handle_update,
            )
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    async def async_log_care(self, type: str, note: str | None = None) -> None:  # noqa: A002
        """Record a care action for this plant."""
        await self._history.async_add(self._plant.plant_id, type, note=note)
        async_dispatcher_send(self.hass, SIGNAL_PLANT_UPDATED.format(self._plant.plant_id))
