"""Care scheduling.

Phase 2 placeholder: fixed intervals. Phase 3 replaces this with the
climate-aware watering model.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .model import Plant

DEFAULT_WATERING_DAYS = 7
DEFAULT_FERTILIZING_DAYS = 30


def watering_interval_days(plant: Plant) -> float:
    """Return the watering interval in days."""
    return DEFAULT_WATERING_DAYS


def fertilizing_interval_days(plant: Plant) -> float:
    """Return the fertilizing interval in days."""
    return DEFAULT_FERTILIZING_DAYS


def next_due(last: datetime, interval_days: float) -> datetime:
    """Return when the next care action is due."""
    return last + timedelta(days=interval_days)
