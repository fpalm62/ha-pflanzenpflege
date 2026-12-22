"""Vacation mode: which care falls into a period, and pausing the reminders."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .care import next_fertilizing
from .const import DOMAIN

if TYPE_CHECKING:
    from .manager import PlantCareManager
    from .model import Plant

STORAGE_VERSION = 1
MAX_DAYS = 120


class VacationStore:
    """The planned or running vacation."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.vacation")
        self._data: dict[str, Any] = {}

    async def async_load(self) -> None:
        """Load the stored period."""
        self._data = await self._store.async_load() or {}

    def current(self) -> dict[str, Any] | None:
        """Planned or running vacation; None once it is over."""
        if not self._data or self._data["end"] < dt_util.now().date().isoformat():
            return None
        return dict(self._data)

    def paused(self) -> bool:
        """True while reminders are paused."""
        data = self.current()
        return bool(
            data and data["pause"] and data["start"] <= dt_util.now().date().isoformat()
        )

    async def async_set(self, start: date, end: date, pause: bool) -> None:
        """Store a period."""
        self._data = {"start": start.isoformat(), "end": end.isoformat(), "pause": pause}
        await self._store.async_save(self._data)

    async def async_clear(self) -> None:
        """Forget the period."""
        self._data = {}
        await self._store.async_save(self._data)


def _dates(manager: PlantCareManager, plant: Plant, kind: str, end: date) -> list[date]:
    """All days up to the end on which a task falls due, if it is always done in time."""
    status = manager.status(plant, kind)
    when: datetime = max(dt_util.as_local(status.due), dt_util.now())
    dates: list[date] = []
    while when.date() <= end:
        dates.append(when.date())
        if kind == "watering":
            following = when + timedelta(days=status.attributes["interval_days"])
        else:
            following = next_fertilizing(plant, when, status.attributes["learned_factor"])
        when = max(following, when + timedelta(days=1))
    return dates


def plan(manager: PlantCareManager, start: date, end: date) -> dict[str, list[dict[str, Any]]]:
    """Tasks before the departure and during the vacation, by room and plant."""
    result: dict[str, list[dict[str, Any]]] = {"before": [], "during": []}
    plants = sorted(
        manager.plants(), key=lambda p: (manager.room_name(p).casefold(), p.name.casefold())
    )
    for plant in plants:
        tasks: dict[str, list[dict[str, Any]]] = {"before": [], "during": []}
        for kind in ("watering", "fertilizing"):
            dates = _dates(manager, plant, kind, end)
            text = manager.task_text(plant, kind)
            before = [d for d in dates if d < start]
            during = [d for d in dates if d >= start]
            if before:
                tasks["before"].append({"text": text, "dates": [before[-1].isoformat()]})
            if during:
                tasks["during"].append({"text": text, "dates": [d.isoformat() for d in during]})
        for part, rows in tasks.items():
            if rows:
                result[part].append(
                    {"room": manager.room_name(plant), "name": plant.name, "tasks": rows}
                )
    return result
