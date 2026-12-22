"""Care scheduling (pure Python, no Home Assistant imports).

All numbers are starting assumptions based on rules of thumb. They are not
scientifically validated and are meant to be tuned from practice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .model import Plant

# Base watering interval in days per water need (reference conditions).
BASE_WATERING_DAYS = {"dry": 18.0, "moderate": 9.0, "wet": 5.0}

REFERENCE_TEMP_C = 20.0
TEMP_SENSITIVITY_PER_C = 0.04
TEMP_FACTOR_RANGE = (0.7, 1.3)

REFERENCE_HUMIDITY = 50.0
HUMIDITY_SENSITIVITY_PER_PCT = 0.004
HUMIDITY_FACTOR_RANGE = (0.85, 1.15)

REFERENCE_POT_CM = 15.0
POT_FACTOR_RANGE = (0.7, 1.4)

MATERIAL_FACTOR = {"clay": 0.85}
SUBSTRATE_FACTOR = {"coco": 0.95, "mineral": 0.8}
NO_DRAINAGE_FACTOR = 1.15
LIGHT_FACTOR = {"bright": 0.9, "medium": 1.0, "low": 1.2}

WINTER_MONTHS = {12, 1, 2}
TRANSITION_MONTHS = {3, 4, 10, 11}
WINTER_FACTOR = 1.3
TRANSITION_FACTOR = 1.1

INTERVAL_CLAMP = (0.5, 3.0)  # relative to the base interval

BASE_FERTILIZING_DAYS = 28.0
FERTILIZING_LIGHT_FACTOR = {"bright": 0.9, "medium": 1.0, "low": 1.3}
FERTILIZING_MONTHS = set(range(3, 10))  # March to September

# Hydroponics: the water level is topped up and the nutrient solution replaced.
HYDRO_REFILL_DAYS = {"dry": 10.0, "moderate": 7.0, "wet": 5.0}
HYDRO_SOLUTION_DAYS = 28.0

REPOT_INTERVAL_DAYS = 730.0  # two years
REPOT_MONTHS = set(range(3, 10))  # spring and summer


@dataclass(frozen=True, slots=True)
class ClimateReading:
    """Smoothed room climate. A missing value means: no sensor available."""

    temperature_c: float | None = None
    humidity_pct: float | None = None


@dataclass(frozen=True, slots=True)
class WateringResult:
    """Computed watering interval with the factors behind it."""

    interval_days: float
    base_days: float
    factors: dict[str, float] = field(default_factory=dict)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def season_factor(month: int) -> float:
    """Return the seasonal watering factor."""
    if month in WINTER_MONTHS:
        return WINTER_FACTOR
    if month in TRANSITION_MONTHS:
        return TRANSITION_FACTOR
    return 1.0


def is_hydro(plant: Plant) -> bool:
    """True for plants grown in water (refill instead of watering)."""
    return plant.substrate == "hydro"


def watering_interval(
    plant: Plant, climate: ClimateReading | None, month: int
) -> WateringResult:
    """Return the watering interval (hydro: the water refill interval)."""
    hydro = is_hydro(plant)
    table = HYDRO_REFILL_DAYS if hydro else BASE_WATERING_DAYS
    base = table.get(plant.water_need, table["moderate"])
    climate = climate or ClimateReading()

    temp = 1.0
    if climate.temperature_c is not None:
        temp = _clamp(
            1.0 - TEMP_SENSITIVITY_PER_C * (climate.temperature_c - REFERENCE_TEMP_C),
            *TEMP_FACTOR_RANGE,
        )
    humidity = 1.0
    if climate.humidity_pct is not None:
        humidity = _clamp(
            1.0 + HUMIDITY_SENSITIVITY_PER_PCT * (climate.humidity_pct - REFERENCE_HUMIDITY),
            *HUMIDITY_FACTOR_RANGE,
        )
    pot = 1.0
    if plant.pot_diameter_cm:
        pot = _clamp((plant.pot_diameter_cm / REFERENCE_POT_CM) ** 0.5, *POT_FACTOR_RANGE)

    if hydro:  # no soil: pot, material, drainage and light play no role
        factors = {
            "temperature": round(temp, 3),
            "humidity": round(humidity, 3),
            "season": season_factor(month),
        }
        interval = base
        for value in factors.values():
            interval *= value
        interval = _clamp(interval, base * INTERVAL_CLAMP[0], base * INTERVAL_CLAMP[1])
        return WateringResult(interval_days=round(interval, 2), base_days=base, factors=factors)

    factors = {
        "temperature": round(temp, 3),
        "humidity": round(humidity, 3),
        "pot_size": round(pot, 3),
        "pot_material": MATERIAL_FACTOR.get(plant.pot_material or "", 1.0),
        "substrate": SUBSTRATE_FACTOR.get(plant.substrate or "", 1.0),
        "drainage": 1.0 if plant.drainage else NO_DRAINAGE_FACTOR,
        "light": LIGHT_FACTOR.get(plant.light or "", 1.0),
        "season": season_factor(month),
    }
    interval = base
    for value in factors.values():
        interval *= value
    interval = _clamp(interval, base * INTERVAL_CLAMP[0], base * INTERVAL_CLAMP[1])
    return WateringResult(interval_days=round(interval, 2), base_days=base, factors=factors)


def next_watering(
    plant: Plant, last: datetime, climate: ClimateReading | None, now: datetime
) -> tuple[datetime, WateringResult]:
    """Return the next watering time and how it was computed."""
    result = watering_interval(plant, climate, now.month)
    return last + timedelta(days=result.interval_days), result


def fertilizing_interval(plant: Plant) -> float:
    """Return the fertilizing interval in days (hydro: nutrient solution change)."""
    if is_hydro(plant):
        return HYDRO_SOLUTION_DAYS
    return round(BASE_FERTILIZING_DAYS * FERTILIZING_LIGHT_FACTOR.get(plant.light or "", 1.0), 2)


def _in_season(candidate: datetime, months: set[int]) -> datetime:
    """Move a date that falls outside the season to the next March."""
    if candidate.month in months:
        return candidate
    year = candidate.year + 1 if candidate.month >= 10 else candidate.year
    return candidate.replace(year=year, month=3, day=1, hour=8, minute=0, second=0, microsecond=0)


def next_fertilizing(plant: Plant, last: datetime, factor: float = 1.0) -> datetime:
    """Return the next fertilizing time; outside the season it waits for March.

    The factor is the learned correction of the interval. Hydro has no season.
    """
    candidate = last + timedelta(days=fertilizing_interval(plant) * factor)
    if is_hydro(plant):
        return candidate
    return _in_season(candidate, FERTILIZING_MONTHS)


def next_repotting(last: datetime) -> datetime:
    """Return the next repotting time: two years later, in spring or summer."""
    return _in_season(last + timedelta(days=REPOT_INTERVAL_DAYS), REPOT_MONTHS)


def apply_soil_moisture(
    due: datetime, now: datetime, moisture_pct: float, min_pct: float, settled: bool
) -> tuple[datetime, str]:
    """Let a soil moisture reading correct the computed watering date.

    Dry soil makes the plant due today, moist soil moves a due watering to
    tomorrow. Right after watering ("not settled") a dry reading is ignored,
    because sensors need time to react.
    """
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if moisture_pct <= min_pct:
        return (today, "dry") if settled else (due, "settling")
    return max(due, today + timedelta(days=1)), "moist"


MAX_RAIN_POSTPONE_DAYS = 2.0


def apply_rain_postponement(
    due: datetime, now: datetime, rain_expected: bool
) -> tuple[datetime, bool]:
    """Postpone a due watering while rain is expected.

    Only if the watering is due within 24 hours. The total delay is capped so
    that a long rainy period cannot postpone watering forever.
    """
    cap = due + timedelta(days=MAX_RAIN_POSTPONE_DAYS)
    if not rain_expected or due > now + timedelta(hours=24) or cap <= now:
        return due, False
    postponed = min(max(due, now) + timedelta(days=1), cap)
    return (postponed, True) if postponed > due else (due, False)
