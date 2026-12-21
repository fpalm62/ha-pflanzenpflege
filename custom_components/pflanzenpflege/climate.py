"""Smoothed room climate from Home Assistant sensors."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .care import ClimateReading
from .const import DOMAIN
from .model import Plant

STORAGE_VERSION = 1
SMOOTHING_TAU_DAYS = 3.5  # roughly a 7 day window
SAVE_DELAY_SECONDS = 600


def resolve_sources(
    hass: HomeAssistant, plant: Plant
) -> tuple[str | None, str | None, str]:
    """Return (temperature entity, humidity entity, source).

    A sensor chosen on the plant wins; otherwise the sensors of its area are used.
    """
    temp = plant.temperature_entity
    hum = plant.humidity_entity
    source = "plant" if (temp or hum) else "none"
    if plant.area_id and (temp is None or hum is None):
        area = ar.async_get(hass).async_get_area(plant.area_id)
        if area is not None:
            area_temp = getattr(area, "temperature_entity_id", None)
            area_hum = getattr(area, "humidity_entity_id", None)
            if temp is None and area_temp:
                temp = area_temp
            if hum is None and area_hum:
                hum = area_hum
            if source == "none" and (temp or hum):
                source = "area"
    return temp, hum, source


def smooth(previous: float, previous_time: datetime, new: float, now: datetime) -> float:
    """Exponential moving average with a time based weight."""
    days = max((now - previous_time).total_seconds() / 86400, 0.0)
    alpha = 1.0 - math.exp(-days / SMOOTHING_TAU_DAYS)
    return previous + alpha * (new - previous)


class ClimateTracker:
    """Keeps a smoothed value per climate entity and persists it."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, dict[str, Any]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.climate"
        )
        self._data: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load persisted values."""
        self._data = await self._store.async_load() or {}

    def value(self, entity_id: str | None) -> float | None:
        """Return the smoothed value of an entity."""
        if not entity_id:
            return None
        item = self._data.get(entity_id)
        return float(item["v"]) if item else None

    def reading(self, temp_entity: str | None, hum_entity: str | None) -> ClimateReading:
        """Return the smoothed reading for a pair of entities."""
        return ClimateReading(self.value(temp_entity), self.value(hum_entity))

    def _update(self, entity_id: str, raw: str | None) -> None:
        try:
            new = float(raw) if raw is not None else None
        except (TypeError, ValueError):
            return
        if new is None or math.isnan(new):
            return
        now = dt_util.utcnow()
        item = self._data.get(entity_id)
        if item is None:
            self._data[entity_id] = {"v": new, "t": now.isoformat()}
        else:
            previous_time = dt_util.parse_datetime(item["t"]) or now
            self._data[entity_id] = {
                "v": smooth(float(item["v"]), previous_time, new, now),
                "t": now.isoformat(),
            }
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY_SECONDS)

    @callback
    def async_track(
        self, entity_ids: set[str], on_change: Callable[[], None]
    ) -> Callable[[], None]:
        """Start tracking entities; returns an unsubscribe function."""
        for entity_id in entity_ids:
            state = self._hass.states.get(entity_id)
            if state is not None:
                self._update(entity_id, state.state)

        @callback
        def _changed(event: Event[EventStateChangedData]) -> None:
            new_state = event.data["new_state"]
            if new_state is not None:
                self._update(event.data["entity_id"], new_state.state)
                on_change()

        if not entity_ids:
            return lambda: None
        return async_track_state_change_event(self._hass, list(entity_ids), _changed)
