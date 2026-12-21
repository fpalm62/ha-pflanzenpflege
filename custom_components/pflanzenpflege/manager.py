"""Shared computation of due dates for sensors and the todo list."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .care import (
    WateringResult,
    apply_rain_postponement,
    next_fertilizing,
    next_watering,
)
from .climate import ClimateTracker, resolve_sources
from .const import (
    CONF_DEFAULT_PRECIP,
    CONF_DEFAULT_WEATHER,
    CONF_SUGGEST_TERMS,
    DEFAULT_SUGGEST_TERMS,
    EVENT_FEEDBACK_EARLY,
    EVENT_FEEDBACK_LATE,
    EVENT_FERTILIZED,
    EVENT_RAIN,
    EVENT_WATERED,
    NO_ROOM_KEY,
    PLACEMENT_OUTDOOR,
    RAIN_WATERING_MM_24H,
    SIGNAL_UPDATED,
    SUBENTRY_PLANT,
)
from .history import HistoryStore
from .learning import TOO_EARLY, LearningStore
from .model import Plant
from .plantbook import PlantbookCache, care_texts, extra_fields, species_hints
from .rain import RainTracker
from .weather import WeatherWatcher, is_raining_now

KIND_WATERING = "watering"
KIND_FERTILIZING = "fertilizing"


@dataclass(slots=True)
class CareStatus:
    """When a care action is due and how that was computed."""

    due: datetime
    result: WateringResult | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


class PlantCareManager:
    """Holds the trackers and computes the care status of plants."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        history: HistoryStore,
        climate: ClimateTracker,
        rain: RainTracker,
        weather: WeatherWatcher,
        plantbook: PlantbookCache,
        learning: LearningStore,
    ) -> None:
        self.hass = hass
        self.entry = entry
        self.history = history
        self.climate = climate
        self.rain = rain
        self.weather = weather
        self.plantbook = plantbook
        self.learning = learning

    # --- lookup -----------------------------------------------------------
    def plants(self) -> list[Plant]:
        """Return all plants of the entry."""
        return [
            Plant.from_subentry(sid, sub.title, dict(sub.data))
            for sid, sub in self.entry.subentries.items()
            if sub.subentry_type == SUBENTRY_PLANT
        ]

    def plantbook_pids(self) -> set[str]:
        """Species ids used by plants."""
        return {p.plantbook_pid for p in self.plants() if p.plantbook_pid}

    def weather_entity(self, plant: Plant) -> str | None:
        """Weather entity for an outdoor plant (plant, then default, then first found)."""
        if plant.placement != PLACEMENT_OUTDOOR:
            return None
        if plant.weather_entity:
            return plant.weather_entity
        default = self.entry.options.get(CONF_DEFAULT_WEATHER)
        if default:
            return default
        found = sorted(self.hass.states.async_entity_ids("weather"))
        return found[0] if found else None

    def precipitation_entity(self, plant: Plant) -> str | None:
        """Rain intensity sensor for an outdoor plant."""
        if plant.placement != PLACEMENT_OUTDOOR:
            return None
        return plant.precipitation_entity or self.entry.options.get(CONF_DEFAULT_PRECIP) or None

    def sources(self, plant: Plant) -> tuple[str | None, str | None, str]:
        """Climate keys and source label of a plant."""
        return resolve_sources(self.hass, plant, self.weather_entity(plant))

    def tracked_climate_keys(self) -> set[str]:
        """All climate keys that need tracking."""
        keys: set[str] = set()
        for plant in self.plants():
            temp, hum, _ = self.sources(plant)
            keys.update(k for k in (temp, hum) if k)
        return keys

    def tracked_rain_entities(self) -> set[str]:
        """All rain sensors that need tracking."""
        return {e for p in self.plants() if (e := self.precipitation_entity(p))}

    def tracked_weather_entities(self) -> set[str]:
        """All weather entities used for rain outlooks."""
        return {
            e
            for p in self.plants()
            if p.placement == PLACEMENT_OUTDOOR and not p.rain_protected
            if (e := self.weather_entity(p))
        }

    # --- computation ------------------------------------------------------
    def _rain_protected(self, plant: Plant) -> bool:
        return plant.placement != PLACEMENT_OUTDOOR or plant.rain_protected

    def _last(self, plant: Plant, kind: str) -> datetime:
        if kind == KIND_WATERING:
            times = [
                t
                for t in (
                    self.history.last(plant.plant_id, EVENT_WATERED),
                    self.history.last(plant.plant_id, EVENT_RAIN),
                )
                if t is not None
            ]
        else:
            t = self.history.last(plant.plant_id, EVENT_FERTILIZED)
            times = [t] if t is not None else []
        if times:
            return max(times)
        start = plant.created_at or dt_util.now().date()
        return dt_util.start_of_local_day(start)

    def status(self, plant: Plant, kind: str) -> CareStatus:
        """Compute the status for one plant and kind of care."""
        now = dt_util.now()
        last = self._last(plant, kind)
        attrs: dict[str, Any] = {"placement": plant.placement}

        if kind == KIND_FERTILIZING:
            due = next_fertilizing(plant, last)
            attrs["overdue"] = due < now
            return CareStatus(due=due, attributes=attrs)

        temp_key, hum_key, source = self.sources(plant)
        reading = self.climate.reading(temp_key, hum_key)
        original_due, result = next_watering(plant, last, reading, now)
        learned = self.learning.factor(plant.plant_id)
        if learned != 1.0:
            original_due = last + timedelta(days=result.interval_days * learned)

        rain_expected = False
        if not self._rain_protected(plant):
            rain_expected = self.weather.rain_expected(self.weather_entity(plant)) or is_raining_now(
                self.hass, plant.precipitation_entity
            )
        detail = self.plantbook.get(plant.plantbook_pid)
        if detail:
            attrs.update(
                species_hints(
                    detail, reading.temperature_c, reading.humidity_pct, plant.light
                )
            )
            if extra := extra_fields(detail):
                attrs["species_extra"] = extra
            texts = care_texts(detail)
            if texts:
                attrs["species_care"] = texts
        due, postponed = apply_rain_postponement(original_due, now, rain_expected)

        attrs.update(
            overdue=due < now,
            interval_days=round(result.interval_days * learned, 2),
            learned_factor=round(learned, 3),
            feedback_count=self.learning.count(plant.plant_id),
            base_days=result.base_days,
            factors=result.factors,
            climate_source=source,
            smoothed_temperature_c=(
                round(reading.temperature_c, 1) if reading.temperature_c is not None else None
            ),
            smoothed_humidity_pct=(
                round(reading.humidity_pct, 1) if reading.humidity_pct is not None else None
            ),
        )
        if reading.temperature_c is None and reading.humidity_pct is None:
            attrs["note"] = "no_climate_data"
        if plant.placement == PLACEMENT_OUTDOOR:
            attrs.update(
                rain_protected=plant.rain_protected,
                rain_expected=rain_expected,
                postponed_for_rain=postponed,
                rain_mm_24h=self.rain.mm_24h(self.precipitation_entity(plant)),
            )
            if postponed:
                attrs["original_due"] = original_due.isoformat()
        return CareStatus(due=due, result=result, attributes=attrs)

    def room_name(self, plant: Plant) -> str:
        """Display name of the room of a plant."""
        if plant.area_id:
            area = ar.async_get(self.hass).async_get_area(plant.area_id)
            if area is not None:
                return area.name
        return "Ohne Raum" if self.hass.config.language.startswith("de") else "No room"

    def due_by_room(self) -> dict[str, tuple[str, list[tuple[Plant, str]]]]:
        """Plants with due care (today or overdue), grouped by room key."""
        today = dt_util.now().date()
        rooms: dict[str, tuple[str, list[tuple[Plant, str]]]] = {}
        for plant in sorted(self.plants(), key=lambda p: p.name.casefold()):
            for kind in (KIND_WATERING, KIND_FERTILIZING):
                due = self.status(plant, kind).due
                if dt_util.as_local(due).date() > today:
                    continue
                key = plant.area_id or NO_ROOM_KEY
                rooms.setdefault(key, (self.room_name(plant), []))[1].append((plant, kind))
        return dict(sorted(rooms.items(), key=lambda kv: kv[1][0].casefold()))

    # --- actions ----------------------------------------------------------
    def notify(self) -> None:
        """Tell all entities to refresh."""
        async_dispatcher_send(self.hass, SIGNAL_UPDATED)

    async def async_log(self, plant_id: str, event_type: str, note: str | None = None) -> None:
        """Record a care action and refresh the entities."""
        await self.history.async_add(plant_id, event_type, note=note)
        self.notify()

    async def async_feedback(self, plant_id: str, direction: str) -> float | None:
        """Learn from "too early" / "too late" feedback on the last watering."""
        plant = next((p for p in self.plants() if p.plant_id == plant_id), None)
        if plant is None:
            return None
        watering = self._last(plant, KIND_WATERING).isoformat()
        factor = await self.learning.async_feedback(plant_id, direction, watering)
        if factor is not None:
            event = EVENT_FEEDBACK_EARLY if direction == TOO_EARLY else EVENT_FEEDBACK_LATE
            await self.history.async_add(plant_id, event, note=f"factor {factor:.2f}")
            self.notify()
        return factor

    async def async_apply_rain(self) -> None:
        """Count enough rain as watering for unprotected outdoor plants."""
        now = dt_util.utcnow()
        for plant in self.plants():
            entity = self.precipitation_entity(plant)
            if entity is None or self._rain_protected(plant):
                continue
            mm = self.rain.mm_24h(entity)
            if mm < RAIN_WATERING_MM_24H:
                continue
            last_rain = self.history.last(plant.plant_id, EVENT_RAIN)
            if last_rain is not None and (now - last_rain).total_seconds() < 24 * 3600:
                continue
            await self.history.async_add(plant.plant_id, EVENT_RAIN, note=f"{mm:.1f} mm")

    async def async_tick(self) -> None:
        """Hourly update: rain outlook, rain as watering, refresh entities."""
        await self.weather.async_refresh(self.tracked_weather_entities())
        for pid in self.plantbook_pids():
            await self.plantbook.async_ensure(pid)
        raw = self.entry.options.get(CONF_SUGGEST_TERMS)
        terms = [t.strip() for t in (DEFAULT_SUGGEST_TERMS if raw is None else raw).split(",")]
        await self.plantbook.async_sync_suggestions([t for t in terms if len(t) >= 3])
        await self.async_apply_rain()
        self.notify()
