"""Learning: per-plant interval factor adjusted by feedback ("too early" / "too late")."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

STORAGE_VERSION = 1
STEP = 1.10  # 10 percent per feedback
MIN_FACTOR = 0.5
MAX_FACTOR = 2.0

TOO_EARLY = "too_early"  # watered too early: the interval was too short, make it longer
TOO_LATE = "too_late"  # plant was already dry: the interval was too long, make it shorter
DIRECTIONS = (TOO_EARLY, TOO_LATE)


def adjust(factor: float, direction: str) -> float:
    """Return the factor after one feedback."""
    if direction == TOO_EARLY:
        return min(MAX_FACTOR, factor * STEP)
    if direction == TOO_LATE:
        return max(MIN_FACTOR, factor / STEP)
    raise ValueError(direction)


class LearningStore:
    """Learned interval factors, stored in .storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, dict[str, Any]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.learning"
        )
        self._data: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load from disk."""
        self._data = await self._store.async_load() or {}

    @staticmethod
    def _key(plant_id: str, kind: str) -> str:
        return plant_id if kind == "watering" else f"{plant_id}:{kind}"

    def factor(self, plant_id: str, kind: str = "watering") -> float:
        """Learned factor of a plant (1.0 if nothing learned yet)."""
        return float(self._data.get(self._key(plant_id, kind), {}).get("factor", 1.0))

    def count(self, plant_id: str, kind: str = "watering") -> int:
        """Number of feedbacks given."""
        return int(self._data.get(self._key(plant_id, kind), {}).get("count", 0))

    async def async_feedback(
        self, plant_id: str, direction: str, watering: str | None, kind: str = "watering"
    ) -> float | None:
        """Apply one feedback for a watering event.

        Only one feedback counts per watering. A different direction for the same
        watering replaces the earlier one, the same direction again is ignored.
        Returns the new factor, or None if nothing changed.
        """
        entry = self._data.setdefault(self._key(plant_id, kind), {"factor": 1.0, "count": 0})
        last = entry.get("last")
        factor = float(entry["factor"])
        if last and watering and last.get("watering") == watering:
            if last["direction"] == direction:
                return None
            factor = float(last["before"])
            entry["count"] = max(0, int(entry["count"]) - 1)
        before = factor
        entry["factor"] = round(adjust(factor, direction), 4)
        entry["count"] = int(entry["count"]) + 1
        entry["last"] = {"direction": direction, "before": before, "watering": watering}
        await self._store.async_save(self._data)
        return float(entry["factor"])

    async def async_revert(
        self, plant_id: str, watering: str | None, kind: str = "watering"
    ) -> bool:
        """Undo the feedback given for one watering. Returns True if something was reverted."""
        entry = self._data.get(self._key(plant_id, kind))
        last = entry.get("last") if entry else None
        if not entry or not last or not watering or last.get("watering") != watering:
            return False
        entry["factor"] = float(last["before"])
        entry["count"] = max(0, int(entry["count"]) - 1)
        del entry["last"]
        await self._store.async_save(self._data)
        return True

    async def async_prune(self, valid_plant_ids: set[str]) -> None:
        """Drop data of plants that no longer exist."""
        stale = [k for k in self._data if k.split(":")[0] not in valid_plant_ids]
        if stale:
            for key in stale:
                del self._data[key]
            await self._store.async_save(self._data)
