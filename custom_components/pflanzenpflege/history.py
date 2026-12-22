"""Persistent care history."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

STORAGE_VERSION = 1


class HistoryStore:
    """Care events per plant, stored in .storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, list[dict[str, Any]]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.history"
        )
        self._data: dict[str, list[dict[str, Any]]] = {}

    async def async_load(self) -> None:
        """Load the history from disk."""
        self._data = await self._store.async_load() or {}

    def events(self, plant_id: str) -> list[dict[str, Any]]:
        """Return all events of a plant, oldest first."""
        return list(self._data.get(plant_id, []))

    def last(self, plant_id: str, event_type: str) -> datetime | None:
        """Return the time of the latest event of a type."""
        times = [
            dt_util.parse_datetime(e["time"])
            for e in self._data.get(plant_id, [])
            if e["type"] == event_type
        ]
        times = [t for t in times if t is not None]
        return max(times) if times else None

    async def async_add(
        self,
        plant_id: str,
        event_type: str,
        when: datetime | None = None,
        note: str | None = None,
    ) -> None:
        """Append an event."""
        event: dict[str, Any] = {
            "type": event_type,
            "time": (when or dt_util.utcnow()).isoformat(),
        }
        if note:
            event["note"] = note
        self._data.setdefault(plant_id, []).append(event)
        await self._store.async_save(self._data)

    async def async_correct_last(self, plant_id: str, event_type: str, when: datetime) -> None:
        """Set the time of the latest event of a type; newer events of the type are dropped."""
        kept = [
            e
            for e in self._data.get(plant_id, [])
            if e["type"] != event_type
            or ((t := dt_util.parse_datetime(e["time"])) is not None and t < when)
        ]
        kept.append({"type": event_type, "time": when.isoformat(), "note": "corrected"})
        kept.sort(key=lambda e: dt_util.parse_datetime(e["time"]) or when)
        self._data[plant_id] = kept
        await self._store.async_save(self._data)

    async def async_remove_last(
        self, plant_id: str, event_types: str | tuple[str, ...]
    ) -> dict[str, Any] | None:
        """Remove the newest event of the given type(s) and return it."""
        types = (event_types,) if isinstance(event_types, str) else event_types
        events = self._data.get(plant_id, [])
        for index in range(len(events) - 1, -1, -1):
            if events[index]["type"] in types:
                removed = events.pop(index)
                await self._store.async_save(self._data)
                return removed
        return None

    async def async_prune(self, valid_plant_ids: set[str]) -> None:
        """Drop the history of plants that no longer exist."""
        stale = [pid for pid in self._data if pid not in valid_plant_ids]
        if not stale:
            return
        for pid in stale:
            del self._data[pid]
        await self._store.async_save(self._data)
