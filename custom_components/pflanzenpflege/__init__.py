"""Pflanzenpflege: watering and fertilizing hints based on climate and rain."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from .climate import ClimateTracker
from .history import HistoryStore
from .manager import PlantCareManager
from .rain import RainTracker
from .weather import WeatherWatcher

PLATFORMS = [Platform.SENSOR, Platform.TODO]


@dataclass
class PlantCareData:
    """Runtime data of the integration."""

    history: HistoryStore
    climate: ClimateTracker
    rain: RainTracker
    manager: PlantCareManager


type PlantCareConfigEntry = ConfigEntry[PlantCareData]


async def async_setup_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Set up Pflanzenpflege from a config entry."""
    history = HistoryStore(hass)
    await history.async_load()
    await history.async_prune(set(entry.subentries))
    climate = ClimateTracker(hass)
    await climate.async_load()
    rain = RainTracker(hass)
    await rain.async_load()
    manager = PlantCareManager(hass, entry, history, climate, rain, WeatherWatcher(hass))
    entry.runtime_data = PlantCareData(history=history, climate=climate, rain=rain, manager=manager)

    entry.async_on_unload(climate.async_track(manager.tracked_climate_keys(), lambda: None))
    entry.async_on_unload(rain.async_track(manager.tracked_rain_entities(), lambda: None))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _tick(_now: datetime | None = None) -> None:
        await manager.async_tick()

    @callback
    def _schedule_tick(_now: datetime) -> None:
        entry.async_create_background_task(hass, _tick(), "pflanzenpflege_tick")

    entry.async_on_unload(async_track_time_interval(hass, _schedule_tick, timedelta(hours=1)))
    entry.async_create_background_task(hass, _tick(), "pflanzenpflege_first_tick")
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_change))
    return True


async def _async_reload_on_change(hass: HomeAssistant, entry: PlantCareConfigEntry) -> None:
    """Reload when plants (subentries) or options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
