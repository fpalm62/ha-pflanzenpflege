"""Accumulates rainfall from a precipitation intensity sensor (mm/h)."""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

STORAGE_VERSION = 1
WINDOW = timedelta(hours=24)
# Cap per integration step, so a stale value after downtime cannot create phantom rain.
MAX_STEP = timedelta(hours=2)
SAVE_DELAY_SECONDS = 600
INCH_TO_MM = 25.4


def intensity_mm_per_h(state_value: str, unit: str | None) -> float | None:
    """Convert a sensor value to mm/h; None if it is not usable."""
    try:
        value = float(state_value)
    except (TypeError, ValueError):
        return None
    if math.isnan(value) or value < 0:
        return None
    if unit in ("in/h", "inch/h"):
        return value * INCH_TO_MM
    return value


class RainTracker:
    """Rainfall of the last 24 hours per intensity sensor."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.rain")
        # entity -> {"v": mm/h, "t": iso, "events": [[iso, mm], ...]}
        self._data: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load persisted data."""
        self._data = await self._store.async_load() or {}

    def _flush(self, entity_id: str, now: datetime) -> None:
        item = self._data.get(entity_id)
        if item is None:
            return
        last = dt_util.parse_datetime(item["t"]) or now
        step = min(max(now - last, timedelta(0)), MAX_STEP)
        mm = float(item["v"]) * step.total_seconds() / 3600
        if mm > 0:
            item["events"].append([now.isoformat(), mm])
        item["t"] = now.isoformat()
        cutoff = now - WINDOW
        item["events"] = [
            e for e in item["events"] if (dt_util.parse_datetime(e[0]) or now) >= cutoff
        ]

    def _update(self, entity_id: str, state_value: str, unit: str | None) -> None:
        now = dt_util.utcnow()
        value = intensity_mm_per_h(state_value, unit)
        if entity_id not in self._data:
            self._data[entity_id] = {"v": value or 0.0, "t": now.isoformat(), "events": []}
        else:
            self._flush(entity_id, now)
            self._data[entity_id]["v"] = value if value is not None else 0.0
        self._store.async_delay_save(lambda: self._data, SAVE_DELAY_SECONDS)

    def mm_24h(self, entity_id: str | None) -> float:
        """Return the rainfall of the last 24 hours in mm."""
        if not entity_id or entity_id not in self._data:
            return 0.0
        now = dt_util.utcnow()
        self._flush(entity_id, now)
        return round(sum(e[1] for e in self._data[entity_id]["events"]), 2)

    @callback
    def async_track(
        self, entity_ids: set[str], on_change: Callable[[], None]
    ) -> Callable[[], None]:
        """Start tracking sensors; returns an unsubscribe function."""
        for entity_id in entity_ids:
            state = self._hass.states.get(entity_id)
            if state is not None:
                self._update(entity_id, state.state, state.attributes.get("unit_of_measurement"))

        @callback
        def _changed(event: Event[EventStateChangedData]) -> None:
            new_state = event.data["new_state"]
            if new_state is not None:
                self._update(
                    event.data["entity_id"],
                    new_state.state,
                    new_state.attributes.get("unit_of_measurement"),
                )
                on_change()

        if not entity_ids:
            return lambda: None
        return async_track_state_change_event(self._hass, list(entity_ids), _changed)
