"""Pflanzenpflege: watering and fertilizing hints based on room climate."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .history import HistoryStore

PLATFORMS = [Platform.SENSOR]


@dataclass
class PlantCareData:
    """Runtime data of the integration."""

    history: HistoryStore


type PlantCareConfigEntry = ConfigEntry[PlantCareData]


async def async_setup_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Set up Pflanzenpflege from a config entry."""
    history = HistoryStore(hass)
    await history.async_load()
    await history.async_prune(set(entry.subentries))
    entry.runtime_data = PlantCareData(history=history)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_change))
    return True


async def _async_reload_on_change(hass: HomeAssistant, entry: PlantCareConfigEntry) -> None:
    """Reload when plants (subentries) are added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
