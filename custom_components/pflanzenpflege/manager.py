"""Shared computation of due dates for sensors and the todo list."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.http.auth import async_sign_path
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .care import (
    apply_soil_moisture,
    FERTILIZING_MONTHS,
    WateringResult,
    apply_rain_postponement,
    is_hydro,
    next_fertilizing,
    next_repotting,
    next_watering,
)
from .climate import ClimateTracker, resolve_sources
from .const import (
    COLD_REPEAT_DAYS,
    CONF_COLD_LIMIT,
    DEFAULT_COLD_LIMIT_C,
    DEFAULT_MOISTURE_MIN_PCT,
    EVENT_COLD_WARNING,
    MOISTURE_MAX_AGE_HOURS,
    MOISTURE_SETTLE_HOURS,
    CONF_DEFAULT_PRECIP,
    CONF_DEFAULT_WEATHER,
    CONF_IMAGE_ID,
    CONF_SUGGEST_TERMS,
    DEFAULT_SUGGEST_TERMS,
    DOMAIN,
    EVENT_FEEDBACK_EARLY,
    EVENT_FEEDBACK_LATE,
    EVENT_FERTILIZED,
    EVENT_REPOTTED,
    HEALTH_EVENTS,
    EVENT_RAIN,
    EVENT_WATERED,
    NO_ROOM_KEY,
    PLACEMENT_OUTDOOR,
    RAIN_WATERING_MM_24H,
    SIGNAL_UPDATED,
    SUBENTRY_PLANT,
    UNDO_HOURS,
)
from .history import HistoryStore
from .learning import TOO_EARLY, LearningStore
from .model import Plant
from .photos import PHOTO_URL, PhotoStore
from .plantbook import PlantbookCache, number, care_texts, extra_fields, species_hints
from .rain import RainTracker
from .vacation import VacationStore
from .weather import WeatherWatcher, is_raining_now

KIND_WATERING = "watering"
KIND_FERTILIZING = "fertilizing"
KIND_REPOTTING = "repotting"
KINDS = (KIND_WATERING, KIND_FERTILIZING, KIND_REPOTTING)

TASK_TEXT = {
    "de": {
        KIND_WATERING: "gießen",
        KIND_FERTILIZING: "düngen",
        KIND_REPOTTING: "umtopfen",
        "hydro_" + KIND_WATERING: "Wasser nachfüllen",
        "hydro_" + KIND_FERTILIZING: "Lösung wechseln",
    },
    "en": {
        KIND_WATERING: "water",
        KIND_FERTILIZING: "fertilize",
        KIND_REPOTTING: "repot",
        "hydro_" + KIND_WATERING: "refill water",
        "hydro_" + KIND_FERTILIZING: "replace solution",
    },
}


@dataclass(slots=True)
class CareStatus:
    """When a care action is due and how that was computed."""

    due: datetime
    result: WateringResult | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


EVENT_FOR_KIND = {
    KIND_WATERING: EVENT_WATERED,
    KIND_FERTILIZING: EVENT_FERTILIZED,
    KIND_REPOTTING: EVENT_REPOTTED,
}
PICTURE_VALID = timedelta(hours=24)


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
        photos: PhotoStore,
        vacation: VacationStore,
    ) -> None:
        self.hass = hass
        self.entry = entry
        self.history = history
        self.climate = climate
        self.rain = rain
        self.weather = weather
        self.plantbook = plantbook
        self.learning = learning
        self.photos = photos
        self.vacation = vacation
        self._moisture_state: dict[str, bool | None] = {}
        self._pictures: dict[str, tuple[datetime, str]] = {}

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
        """All weather entities used for the rain and cold outlook."""
        return {e for p in self.plants() if (e := self.weather_entity(p))}

    def tracked_moisture_entities(self) -> set[str]:
        """All soil moisture sensors in use."""
        return {p.moisture_entity for p in self.plants() if p.moisture_entity}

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
        elif kind == KIND_REPOTTING:
            t = self.history.last(plant.plant_id, EVENT_REPOTTED)
            if t is not None:
                return t
            start = (
                plant.last_repotted
                or plant.purchase_date
                or plant.created_at
                or dt_util.now().date()
            )
            start = min(start, dt_util.now().date())
            return dt_util.start_of_local_day(start)
        else:
            t = self.history.last(plant.plant_id, EVENT_FERTILIZED)
            times = [t] if t is not None else []
        if times:
            return max(times)
        start = plant.created_at or dt_util.now().date()
        given = plant.last_watered if kind == KIND_WATERING else plant.last_fertilized
        if given:
            start = min(given, dt_util.now().date())
        return dt_util.start_of_local_day(start)

    def moisture(self, plant: Plant) -> tuple[float, float] | None:
        """Current soil moisture and lower limit; None without a usable reading."""
        if not plant.moisture_entity or is_hydro(plant):
            return None
        state = self.hass.states.get(plant.moisture_entity)
        if state is None:
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        age = dt_util.utcnow() - state.last_reported
        if not 0 <= value <= 100 or age > timedelta(hours=MOISTURE_MAX_AGE_HOURS):
            return None
        limit = plant.moisture_min_pct
        if limit is None:
            limit = number((self.plantbook.get(plant.plantbook_pid) or {}).get("min_soil_moist"))
        return value, DEFAULT_MOISTURE_MIN_PCT if limit is None else limit

    def moisture_changed(self) -> bool:
        """True if a plant went from moist to dry or back since the last call."""
        now = {}
        for plant in self.plants():
            reading = self.moisture(plant)
            now[plant.plant_id] = None if reading is None else reading[0] <= reading[1]
        changed = now != self._moisture_state
        self._moisture_state = now
        return changed

    def cold_expected(self, plant: Plant) -> float | None:
        """Expected low in °C if it is too cold outside for the plant."""
        if plant.placement != PLACEMENT_OUTDOOR or plant.hardy:
            return None
        low = self.weather.lowest_temperature(self.weather_entity(plant))
        if low is None:
            return None
        limit = number((self.plantbook.get(plant.plantbook_pid) or {}).get("min_temp"))
        if limit is None:
            limit = float(self.entry.options.get(CONF_COLD_LIMIT, DEFAULT_COLD_LIMIT_C))
        return low if low < limit else None

    def cold_to_warn(self) -> list[tuple[Plant, float]]:
        """Plants to bring inside that were not mentioned within the last days."""
        since = dt_util.utcnow() - timedelta(days=COLD_REPEAT_DAYS)
        rows = []
        for plant in self.plants():
            low = self.cold_expected(plant)
            last = self.history.last(plant.plant_id, EVENT_COLD_WARNING)
            if low is not None and (last is None or last < since):
                rows.append((plant, low))
        return rows

    def status(self, plant: Plant, kind: str) -> CareStatus:
        """Compute the status for one plant and kind of care."""
        now = dt_util.now()
        last = self._last(plant, kind)
        attrs: dict[str, Any] = {"placement": plant.placement}
        if kind == KIND_WATERING and is_hydro(plant):
            attrs["mode"] = "hydro_refill"

        if kind == KIND_REPOTTING:
            due = next_repotting(last)
            attrs["overdue"] = due < now
            return CareStatus(due=due, attributes=attrs)

        if kind == KIND_FERTILIZING:
            learned = self.learning.factor(plant.plant_id, KIND_FERTILIZING)
            due = next_fertilizing(plant, last, learned)
            attrs.update(
                overdue=due < now,
                learned_factor=round(learned, 3),
                feedback_count=self.learning.count(plant.plant_id, KIND_FERTILIZING),
            )
            if is_hydro(plant):
                attrs["mode"] = "hydro_solution"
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
        if recent := self.health_log(plant.plant_id, 5):
            attrs["health_log"] = recent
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
        postponed = False
        if (moisture := self.moisture(plant)) is not None:
            # A measured value beats the forecast.
            settled = now - last > timedelta(hours=MOISTURE_SETTLE_HOURS)
            due, decision = apply_soil_moisture(original_due, now, *moisture, settled)
            attrs.update(
                soil_moisture_pct=moisture[0],
                soil_moisture_min_pct=moisture[1],
                soil_moisture_state=decision,
            )
        else:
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
                cold_expected_c=self.cold_expected(plant),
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
            for kind in KINDS:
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

    async def async_care(
        self,
        plant_id: str,
        event_type: str,
        note: str | None = None,
        pot_diameter_cm: float | None = None,
    ) -> None:
        """Record a care action; repotting can update the pot size."""
        await self.async_log(plant_id, event_type, note=note)
        if event_type == EVENT_REPOTTED and pot_diameter_cm:
            await self.async_set_pot_diameter(plant_id, pot_diameter_cm)

    async def async_undo(self, plant_id: str, kind: str) -> bool:
        """Remove the last watering, fertilizing or repotting entry (and its feedback)."""
        if not self.can_undo(plant_id, kind):
            return False
        removed = await self.history.async_remove_last(plant_id, EVENT_FOR_KIND[kind])
        if removed is None:
            return False
        when = dt_util.parse_datetime(removed["time"])
        if when is not None and kind in (KIND_WATERING, KIND_FERTILIZING):
            if await self.learning.async_revert(plant_id, when.isoformat(), kind):
                await self.history.async_remove_last(
                    plant_id, (EVENT_FEEDBACK_EARLY, EVENT_FEEDBACK_LATE)
                )
        self.notify()
        return True

    def can_undo(self, plant_id: str, kind: str) -> bool:
        """Only recent entries can be undone, so repeated taps cannot erase the history."""
        event_type = EVENT_FOR_KIND.get(kind)
        last = self.history.last(plant_id, event_type) if event_type else None
        return last is not None and dt_util.utcnow() - last < timedelta(hours=UNDO_HOURS)

    def plant_picture(self, plant: Plant) -> str | None:
        """Signed URL of the photo of a plant, valid for at least 12 hours.

        The token URL of image entities expires after a few minutes, too soon for
        an open dashboard or a notification that is read later.
        """
        if not plant.image_id:
            return None
        registry = er.async_get(self.hass)
        entity_id = registry.async_get_entity_id("image", DOMAIN, f"{plant.plant_id}_image")
        if entity_id is None or self.hass.states.get(entity_id) is None:
            return None
        now = dt_util.utcnow()
        cached = self._pictures.get(plant.image_id)
        if cached is None or now - cached[0] > PICTURE_VALID / 2:
            url = async_sign_path(
                self.hass, f"/api/image_proxy/{entity_id}", PICTURE_VALID, use_content_user=True
            )
            cached = self._pictures[plant.image_id] = (now, url)
        return cached[1]

    def overview(self, room: str | None = None) -> list[dict[str, Any]]:
        """All rooms with their plants and care status, for the room card."""
        wanted = room.casefold() if room else None
        rooms: dict[str, dict[str, Any]] = {}
        for plant in self.plants():
            key = plant.area_id or NO_ROOM_KEY
            name = self.room_name(plant)
            if wanted and wanted not in (key.casefold(), name.casefold()):
                continue
            tasks = {}
            info: dict[str, Any] = {}
            month = dt_util.now().month
            for kind in KINDS:
                status = self.status(plant, kind)
                if kind == KIND_WATERING:
                    info = status.attributes
                last = self.history.last(plant.plant_id, EVENT_FOR_KIND[kind])
                tasks[kind] = {
                    "due": status.due.isoformat(),
                    "text": self.task_text(plant, kind),
                    "learned_factor": status.attributes.get("learned_factor"),
                    "last": last.isoformat() if last else None,
                    "season_break": (
                        kind == KIND_FERTILIZING
                        and not is_hydro(plant)
                        and month not in FERTILIZING_MONTHS
                    ),
                }
            rooms.setdefault(key, {"key": key, "name": name, "plants": []})["plants"].append(
                {
                    "id": plant.plant_id,
                    "name": plant.name,
                    "species": plant.species,
                    "picture": self.plant_picture(plant),
                    "tasks": tasks,
                    "can_undo": {kind: self.can_undo(plant.plant_id, kind) for kind in KINDS},
                    "hydro": is_hydro(plant),
                    "toxicity": plant.toxicity,
                    "moisture": info.get("soil_moisture_pct"),
                    "cold": self.cold_expected(plant),
                    "photos": len(self.photos.photos(plant.plant_id)),
                    "hints": info.get("species_hints") or {},
                    "care": info.get("species_care") or {},
                    "health": [
                        {"type": e["type"], "time": e["time"], "note": e.get("note")}
                        for e in self.health_log(plant.plant_id, 3)
                    ],
                }
            )
        for data in rooms.values():
            data["plants"].sort(
                key=lambda p: (min(t["due"] for t in p["tasks"].values()), p["name"].casefold())
            )
        return sorted(rooms.values(), key=lambda r: r["name"].casefold())

    def task_text(self, plant: Plant, kind: str) -> str:
        """Localized verb of a care task (hydro plants refill and replace solution)."""
        texts = TASK_TEXT["de"] if self.hass.config.language.startswith("de") else TASK_TEXT["en"]
        if is_hydro(plant) and kind in (KIND_WATERING, KIND_FERTILIZING):
            return texts[f"hydro_{kind}"]
        return texts[kind]

    def health_log(self, plant_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """Latest pest, illness and check entries of a plant (newest first)."""
        rows = [e for e in self.history.events(plant_id) if e["type"] in HEALTH_EVENTS]
        return list(reversed(rows))[:limit]

    def photo_list(self, plant_id: str) -> list[dict[str, Any]]:
        """Diary photos, newest first, with signed URLs."""
        return [
            {
                **row,
                "url": async_sign_path(
                    self.hass,
                    PHOTO_URL.format(image_id=row["id"]),
                    PICTURE_VALID,
                    use_content_user=True,
                ),
            }
            for row in reversed(self.photos.photos(plant_id))
        ]

    def set_cover(self, plant_id: str, image_id: str | None) -> None:
        """Change the main photo of a plant."""
        sub = self.entry.subentries[plant_id]
        data = {k: v for k, v in sub.data.items() if k != CONF_IMAGE_ID}
        if image_id:
            data[CONF_IMAGE_ID] = image_id
        self.hass.config_entries.async_update_subentry(self.entry, sub, data=data)

    async def async_set_pot_diameter(self, plant_id: str, diameter_cm: float) -> None:
        """Update the pot size of a plant (after repotting)."""
        sub = self.entry.subentries.get(plant_id)
        if sub is None:
            return
        self.hass.config_entries.async_update_subentry(
            self.entry, sub, data={**sub.data, "pot_diameter_cm": diameter_cm}
        )

    async def async_feedback(
        self, plant_id: str, direction: str, kind: str = KIND_WATERING
    ) -> float | None:
        """Learn from "too early" / "too late" feedback on the last watering or fertilizing."""
        plant = next((p for p in self.plants() if p.plant_id == plant_id), None)
        if plant is None or kind not in (KIND_WATERING, KIND_FERTILIZING):
            return None
        last = self._last(plant, kind).isoformat()
        factor = await self.learning.async_feedback(plant_id, direction, last, kind)
        if factor is not None:
            event = EVENT_FEEDBACK_EARLY if direction == TOO_EARLY else EVENT_FEEDBACK_LATE
            await self.history.async_add(plant_id, event, note=f"{kind} factor {factor:.2f}")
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
