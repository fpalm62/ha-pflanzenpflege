"""Sensors: next watering and next fertilizing per plant."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from . import PlantCareConfigEntry
from .care import next_fertilizing, next_watering
from .climate import ClimateTracker, resolve_sources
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
    climate = entry.runtime_data.climate
    for subentry_id, subentry in entry.subentries.items():
        if subentry.subentry_type != SUBENTRY_PLANT:
            continue
        plant = Plant.from_subentry(subentry_id, subentry.title, dict(subentry.data))
        async_add_entities(
            [
                PlantDueSensor(hass, plant, history, climate, "next_watering", EVENT_WATERED),
                PlantDueSensor(hass, plant, history, climate, "next_fertilizing", EVENT_FERTILIZED),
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
        hass: HomeAssistant,
        plant: Plant,
        history: HistoryStore,
        climate: ClimateTracker,
        key: str,
        event_type: str,
    ) -> None:
        self._plant = plant
        self._history = history
        self._climate = climate
        self._key = key
        self._event_type = event_type
        self._temp_entity, self._hum_entity, self._climate_source = resolve_sources(hass, plant)
        self._attr_translation_key = key
        self._attr_unique_id = f"{plant.plant_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, plant.plant_id)},
            name=plant.name,
            model=plant.species,
            manufacturer="Pflanzenpflege",
            suggested_area=plant.area_id,
        )

    def _last(self) -> datetime:
        last = self._history.last(self._plant.plant_id, self._event_type)
        if last is None:
            start = self._plant.created_at or dt_util.now().date()
            last = dt_util.start_of_local_day(start)
        return last

    def _compute(self):
        """Return (due time, watering result or None)."""
        last = self._last()
        if self._key == "next_watering":
            reading = self._climate.reading(self._temp_entity, self._hum_entity)
            return next_watering(self._plant, last, reading, dt_util.now())
        return next_fertilizing(self._plant, last), None

    @property
    def native_value(self) -> datetime:
        """Return the next due time."""
        return self._compute()[0]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Show how the date was computed."""
        due, result = self._compute()
        attrs: dict[str, Any] = {"overdue": due < dt_util.now()}
        if result is not None:
            reading = self._climate.reading(self._temp_entity, self._hum_entity)
            attrs.update(
                interval_days=result.interval_days,
                base_days=result.base_days,
                factors=result.factors,
                climate_source=self._climate_source,
                smoothed_temperature_c=(
                    round(reading.temperature_c, 1) if reading.temperature_c is not None else None
                ),
                smoothed_humidity_pct=(
                    round(reading.humidity_pct, 1) if reading.humidity_pct is not None else None
                ),
            )
            if reading.temperature_c is None and reading.humidity_pct is None:
                attrs["note"] = "no_climate_data"
        return attrs

    async def async_added_to_hass(self) -> None:
        """Refresh on care events and hourly (the climate average moves slowly)."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_PLANT_UPDATED.format(self._plant.plant_id),
                self._handle_update,
            )
        )
        self.async_on_remove(
            async_track_time_interval(self.hass, self._handle_tick, timedelta(hours=1))
        )

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @callback
    def _handle_tick(self, _now: datetime) -> None:
        self.async_write_ha_state()

    async def async_log_care(self, type: str, note: str | None = None) -> None:  # noqa: A002
        """Record a care action for this plant."""
        await self._history.async_add(self._plant.plant_id, type, note=note)
        async_dispatcher_send(self.hass, SIGNAL_PLANT_UPDATED.format(self._plant.plant_id))
