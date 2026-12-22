"""Pflanzenpflege: watering and fertilizing hints based on climate and rain."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval

from . import card, images
from .announce import Announcer
from .climate import ClimateTracker
from .history import HistoryStore
from .const import CONF_PLANTBOOK_ID, CONF_PLANTBOOK_SECRET, DOMAIN, SIGNAL_UPDATED
from .learning import LearningStore
from .manager import PlantCareManager
from .notifier import Notifier
from .plantbook import PlantbookCache, PlantbookClient
from .photos import PhotoStore
from .rain import RainTracker
from .vacation import VacationStore
from .weather import WeatherWatcher

PLATFORMS = [Platform.BUTTON, Platform.IMAGE, Platform.SENSOR, Platform.TODO]


@dataclass
class PlantCareData:
    """Runtime data of the integration."""

    history: HistoryStore
    climate: ClimateTracker
    rain: RainTracker
    manager: PlantCareManager
    plantbook: PlantbookCache
    notifier: Notifier
    learning: LearningStore
    photos: PhotoStore
    vacation: VacationStore
    announcer: Announcer


type PlantCareConfigEntry = ConfigEntry[PlantCareData]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the services, websocket commands and cards."""

    async def _send_reminders(call: ServiceCall) -> None:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            await entry.runtime_data.notifier.async_send_all()

    hass.services.async_register(DOMAIN, "send_reminders", _send_reminders)
    async def _announce(call: ServiceCall) -> None:
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            await entry.runtime_data.announcer.async_announce()

    hass.services.async_register(DOMAIN, "announce", _announce)
    await card.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Set up Pflanzenpflege from a config entry."""
    history = HistoryStore(hass)
    await history.async_load()
    await history.async_prune(set(entry.subentries))
    climate = ClimateTracker(hass)
    await climate.async_load()
    rain = RainTracker(hass)
    await rain.async_load()
    plantbook = PlantbookCache(hass)
    await plantbook.async_load()
    client_id = entry.options.get(CONF_PLANTBOOK_ID)
    client_secret = entry.options.get(CONF_PLANTBOOK_SECRET)
    if client_id and client_secret:
        plantbook.client = PlantbookClient(hass, client_id, client_secret, budget=plantbook)
    learning = LearningStore(hass)
    await learning.async_load()
    photos = PhotoStore(hass)
    vacation = VacationStore(hass)
    await vacation.async_load()
    manager = PlantCareManager(
        hass, entry, history, climate, rain, WeatherWatcher(hass), plantbook, learning, photos, vacation
    )
    await photos.async_load(manager.plants())
    await learning.async_prune({p.plant_id for p in manager.plants()})
    await plantbook.async_prune(manager.plantbook_pids())
    await images.async_prune(hass, photos.ids())
    notifier = Notifier(hass, entry, manager)
    announcer = Announcer(hass, entry, manager)
    entry.runtime_data = PlantCareData(
        history=history,
        climate=climate,
        rain=rain,
        manager=manager,
        plantbook=plantbook,
        notifier=notifier,
        learning=learning,
        photos=photos,
        vacation=vacation,
        announcer=announcer,
    )
    notifier.async_start()
    announcer.async_start()

    entry.async_on_unload(climate.async_track(manager.tracked_climate_keys(), lambda: None))
    entry.async_on_unload(rain.async_track(manager.tracked_rain_entities(), lambda: None))

    @callback
    def _moisture(_event: object) -> None:
        if manager.moisture_changed():
            manager.notify()

    if sensors := manager.tracked_moisture_entities():
        entry.async_on_unload(async_track_state_change_event(hass, list(sensors), _moisture))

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
    async_dispatcher_send(hass, SIGNAL_UPDATED)  # open room cards show the new state at once


async def async_unload_entry(hass: HomeAssistant, entry: PlantCareConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
