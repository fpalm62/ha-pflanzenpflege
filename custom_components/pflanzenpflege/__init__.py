"""Pflanzenpflege: watering and fertilizing hints based on room climate."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .climate import ClimateTracker, resolve_sources
from .const import SUBENTRY_PLANT
from .history import HistoryStore
from .model import Plant

PLATFORMS = [Platform.SENSOR]


@dataclass
class PlantCareData:
    """Runtime data of the integration."""

    history: HistoryStore
    climate: ClimateTracker


type PlantCareConfigEntry = ConfigEntry[PlantCareData]


async def async_setup_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Set up Pflanzenpflege from a config entry."""
    history = HistoryStore(hass)
    await history.async_load()
    await history.async_prune(set(entry.subentries))
    climate = ClimateTracker(hass)
    await climate.async_load()
    entry.runtime_data = PlantCareData(history=history, climate=climate)

    sensor_ids: set[str] = set()
    for subentry_id, subentry in entry.subentries.items():
        if subentry.subentry_type != SUBENTRY_PLANT:
            continue
        plant = Plant.from_subentry(subentry_id, subentry.title, dict(subentry.data))
        temp, hum, _ = resolve_sources(hass, plant)
        sensor_ids.update(e for e in (temp, hum) if e)
    # on_change is a no-op here: sensors refresh themselves hourly and on care events
    entry.async_on_unload(climate.async_track(sensor_ids, lambda: None))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_change))
    return True


async def _async_reload_on_change(hass: HomeAssistant, entry: PlantCareConfigEntry) -> None:
    """Reload when plants (subentries) are added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
