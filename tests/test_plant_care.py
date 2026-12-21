"""Tests for the Pflanzenpflege integration."""

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.pflanzenpflege.const import DOMAIN, SUBENTRY_PLANT
from pytest_homeassistant_custom_component.common import MockConfigEntry


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Pflanzenpflege", data={}, unique_id=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _add_plant(hass: HomeAssistant, entry: MockConfigEntry, name: str = "Monstera"):
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_PLANT), context={"source": "user"}
    )
    assert result["type"] == "form"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": name, "species": "Monstera deliciosa", "area": "wohnzimmer", "drainage": True},
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()


async def test_single_instance(hass: HomeAssistant) -> None:
    """Only one entry can be created."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "create_entry"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "abort"


async def test_plant_creates_sensors(hass: HomeAssistant) -> None:
    """A plant subentry creates watering and fertilizing sensors."""
    entry = await _setup(hass)
    await _add_plant(hass, entry)

    ent_reg = er.async_get(hass)
    entries = er.async_entries_for_config_entry(ent_reg, entry.entry_id)
    assert len(entries) == 2
    for e in entries:
        state = hass.states.get(e.entity_id)
        assert state is not None
        assert dt_util.parse_datetime(state.state) is not None


async def test_log_care_moves_due_date(hass: HomeAssistant) -> None:
    """Logging watering pushes the next watering out."""
    entry = await _setup(hass)
    await _add_plant(hass, entry)
    ent_reg = er.async_get(hass)
    water = next(
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.translation_key == "next_watering"
    )
    before = dt_util.parse_datetime(hass.states.get(water.entity_id).state)

    await hass.services.async_call(
        DOMAIN, "log_care", {"entity_id": water.entity_id, "type": "watered"}, blocking=True
    )
    await hass.async_block_till_done()

    after = dt_util.parse_datetime(hass.states.get(water.entity_id).state)
    assert after > before
    assert after - dt_util.utcnow() > timedelta(days=6)


async def test_remove_plant_removes_entities(hass: HomeAssistant) -> None:
    """Deleting the subentry removes its sensors."""
    entry = await _setup(hass)
    await _add_plant(hass, entry)
    subentry_id = next(iter(entry.subentries))
    hass.config_entries.async_remove_subentry(entry, subentry_id)
    await hass.async_block_till_done()
    ent_reg = er.async_get(hass)
    assert er.async_entries_for_config_entry(ent_reg, entry.entry_id) == []


async def test_history_pruned_after_plant_removed(hass: HomeAssistant) -> None:
    """History of a deleted plant is dropped on the next load."""
    entry = await _setup(hass)
    await _add_plant(hass, entry)
    plant_id = next(iter(entry.subentries))
    history = entry.runtime_data.history
    await history.async_add(plant_id, "watered")
    assert history.events(plant_id)

    hass.config_entries.async_remove_subentry(entry, plant_id)
    await hass.async_block_till_done()

    assert entry.runtime_data.history.events(plant_id) == []


async def test_climate_from_area_changes_interval(hass: HomeAssistant) -> None:
    """Area sensors feed the watering interval and show up as attributes."""
    from homeassistant.helpers import area_registry as ar

    hass.states.async_set("sensor.test_temp", "24", {"device_class": "temperature"})
    hass.states.async_set("sensor.test_hum", "50", {"device_class": "humidity"})
    area = ar.async_get(hass).async_create(
        "Testraum",
        temperature_entity_id="sensor.test_temp",
        humidity_entity_id="sensor.test_hum",
    )

    entry = await _setup(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_PLANT), context={"source": "user"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Klima", "area": area.id, "water_need": "moderate", "drainage": True},
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    ent_reg = er.async_get(hass)
    water = next(
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.translation_key == "next_watering"
    )
    attrs = hass.states.get(water.entity_id).attributes
    assert attrs["climate_source"] == "area"
    assert attrs["factors"]["temperature"] == 0.84
    assert attrs["smoothed_temperature_c"] == 24.0
    assert "note" not in attrs


async def test_no_climate_data_is_flagged(hass: HomeAssistant) -> None:
    """Without sensors the interval is neutral and flagged."""
    entry = await _setup(hass)
    await _add_plant(hass, entry)
    ent_reg = er.async_get(hass)
    water = next(
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.translation_key == "next_watering"
    )
    attrs = hass.states.get(water.entity_id).attributes
    assert attrs["note"] == "no_climate_data"
    assert attrs["climate_source"] == "none"
