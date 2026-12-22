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
    entries = [
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.domain == "sensor"
    ]
    assert len(entries) == 3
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
    sensors = [
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.domain == "sensor"
    ]
    assert sensors == []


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


async def _add(hass: HomeAssistant, entry: MockConfigEntry, data: dict) -> str:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_PLANT), context={"source": "user"}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], data)
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    return next(reversed(entry.subentries))


async def _make_due(
    hass: HomeAssistant, entry: MockConfigEntry, subentry_id: str, days_ago: int | None = None
) -> None:
    """Pretend the plant was created earlier so tasks are due."""
    created = (
        "2020-01-01"
        if days_ago is None
        else (dt_util.now().date() - timedelta(days=days_ago)).isoformat()
    )
    sub = entry.subentries[subentry_id]
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "created_at": created})
    await hass.async_block_till_done()


def _sensor(hass: HomeAssistant, entry: MockConfigEntry, key: str, plant_name: str):
    ent_reg = er.async_get(hass)
    reg = next(
        e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id)
        if e.translation_key == key and plant_name.lower() in e.entity_id
    )
    return hass.states.get(reg.entity_id)


async def test_outdoor_rain_forecast_postpones_watering(hass: HomeAssistant) -> None:
    """Expected rain postpones a due watering of an unprotected outdoor plant."""
    hass.states.async_set("weather.test", "rainy", {"temperature": 15, "humidity": 80})
    entry = await _setup(hass)
    sid = await _add(
        hass, entry,
        {"name": "Tomate", "area": "wohnzimmer", "water_need": "moderate",
         "placement": "outdoor", "weather_entity": "weather.test", "drainage": True,
         "rain_protected": False},
    )
    interval = _sensor(hass, entry, "next_watering", "tomate").attributes["interval_days"]
    await _make_due(hass, entry, sid, days_ago=int(interval))
    attrs = _sensor(hass, entry, "next_watering", "tomate").attributes
    assert attrs["placement"] == "outdoor"
    assert attrs["rain_expected"] is True
    assert attrs["postponed_for_rain"] is True
    assert attrs["climate_source"] == "weather"
    assert attrs["smoothed_temperature_c"] == 15.0


async def test_rain_protected_plant_ignores_rain(hass: HomeAssistant) -> None:
    """Covered plants are not postponed."""
    hass.states.async_set("weather.test", "rainy", {"temperature": 15, "humidity": 80})
    entry = await _setup(hass)
    sid = await _add(
        hass, entry,
        {"name": "Basilikum", "area": "wohnzimmer", "water_need": "moderate",
         "placement": "outdoor", "weather_entity": "weather.test", "drainage": True,
         "rain_protected": True},
    )
    interval = _sensor(hass, entry, "next_watering", "basilikum").attributes["interval_days"]
    await _make_due(hass, entry, sid, days_ago=int(interval))
    attrs = _sensor(hass, entry, "next_watering", "basilikum").attributes
    assert attrs["rain_expected"] is False
    assert attrs["postponed_for_rain"] is False


async def test_enough_rain_counts_as_watering(hass: HomeAssistant) -> None:
    """5 mm within 24 h are logged as rain watering and reset the interval."""
    hass.states.async_set(
        "sensor.rain_rate", "0",
        {"unit_of_measurement": "mm/h", "device_class": "precipitation_intensity"},
    )
    entry = await _setup(hass)
    sid = await _add(
        hass, entry,
        {"name": "Lavendel", "area": "wohnzimmer", "water_need": "dry", "placement": "outdoor",
         "precipitation_entity": "sensor.rain_rate", "drainage": True, "rain_protected": False},
    )
    await _make_due(hass, entry, sid)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    assert manager.status(plant, "watering").attributes["overdue"] is True

    # inject 6 mm directly into the tracker
    now = dt_util.utcnow()
    manager.rain._data["sensor.rain_rate"] = {
        "v": 0.0, "t": now.isoformat(), "events": [[now.isoformat(), 6.0]]
    }
    assert manager.rain.mm_24h("sensor.rain_rate") == 6.0
    await manager.async_apply_rain()
    assert manager.history.last(sid, "rain") is not None
    status = manager.status(plant, "watering")
    assert status.attributes["overdue"] is False
    assert status.attributes["rain_mm_24h"] == 6.0
    # a second run within 24 h does not add another event
    await manager.async_apply_rain()
    assert len([e for e in manager.history.events(sid) if e["type"] == "rain"]) == 1


async def test_todo_sorted_by_room_and_completes(hass: HomeAssistant) -> None:
    """The todo list sorts by room, then plant, and checking off logs care."""
    from homeassistant.helpers import area_registry as ar

    ar.async_get(hass).async_create("Buero")
    ar.async_get(hass).async_create("Kueche")
    entry = await _setup(hass)
    ids = []
    for name, area in (("Zimmerlinde", "kueche"), ("Aloe", "buero"), ("Efeu", "kueche")):
        ids.append(
            await _add(
                hass, entry,
                {"name": name, "area": area, "water_need": "moderate", "drainage": True},
            )
        )
    for sid in ids:
        await _make_due(hass, entry, sid)

    todo = next(
        e for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "todo"
    )
    resp = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo.entity_id},
        blocking=True, return_response=True,
    )
    summaries = [i["summary"] for i in resp[todo.entity_id]["items"]]
    watering = [s for s in summaries if s.endswith("water")]
    assert [s.split(":")[0] for s in watering] == ["Buero", "Kueche", "Kueche"]
    assert [s for s in watering if s.startswith("Kueche")] == [
        "Kueche: Efeu water", "Kueche: Zimmerlinde water"
    ]

    item = next(i for i in resp[todo.entity_id]["items"] if i["summary"] == "Buero: Aloe water")
    await hass.services.async_call(
        "todo", "update_item",
        {"entity_id": todo.entity_id, "item": item["uid"], "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    manager = entry.runtime_data.manager
    aloe = next(p for p in manager.plants() if p.name == "Aloe")
    assert manager.history.last(aloe.plant_id, "watered") is not None


async def test_last_watered_sets_start_of_interval(hass: HomeAssistant) -> None:
    """A given last-watered date makes a plant due; a future date is ignored."""
    entry = await _setup(hass)
    old = (dt_util.now().date() - timedelta(days=60)).isoformat()
    await _add(
        hass, entry,
        {"name": "Alt", "area": "wohnzimmer", "water_need": "moderate",
         "drainage": True, "last_watered": old},
    )
    due = _sensor(hass, entry, "next_watering", "alt")
    assert dt_util.parse_datetime(due.state) < dt_util.utcnow()

    future = (dt_util.now().date() + timedelta(days=30)).isoformat()
    await _add(
        hass, entry,
        {"name": "Zukunft", "area": "wohnzimmer", "water_need": "moderate",
         "drainage": True, "last_watered": future},
    )
    later = _sensor(hass, entry, "next_watering", "zukunft")
    assert dt_util.parse_datetime(later.state) > dt_util.utcnow()


async def test_room_card_overview_care_undo_feedback(hass: HomeAssistant, hass_ws_client) -> None:
    """The room card sees plants, logs care, undoes it and gives feedback."""
    entry = await _setup(hass)
    sid = await _add(
        hass, entry,
        {"name": "Karte", "area": "wohnzimmer", "water_need": "moderate", "drainage": True},
    )
    await _make_due(hass, entry, sid)
    ws = await hass_ws_client(hass)

    await ws.send_json({"id": 1, "type": "pflanzenpflege/overview"})
    assert (await ws.receive_json())["success"]
    first = await ws.receive_json()
    assert first["type"] == "event"
    plant = first["event"][0]["plants"][0]
    assert plant["name"] == "Karte"
    assert set(plant["tasks"]) == {"watering", "fertilizing", "repotting"}
    assert plant["can_undo"]["watering"] is False
    old_due = plant["tasks"]["watering"]["due"]

    await ws.send_json(
        {"id": 2, "type": "pflanzenpflege/care", "plant_id": sid, "action": "watered"}
    )
    # the subscription pushes the new state before or after the result
    messages = [await ws.receive_json(), await ws.receive_json()]
    assert any(m["type"] == "result" and m["success"] for m in messages)
    pushed = next(m for m in messages if m["type"] == "event")["event"][0]["plants"][0]
    assert pushed["can_undo"]["watering"] is True
    assert pushed["tasks"]["watering"]["due"] > old_due

    await ws.send_json(
        {"id": 3, "type": "pflanzenpflege/feedback", "plant_id": sid,
         "kind": "watering", "direction": "too_early"}
    )
    messages = [await ws.receive_json(), await ws.receive_json()]
    result = next(m for m in messages if m["type"] == "result")
    assert result["result"]["factor"] > 1

    await ws.send_json({"id": 4, "type": "pflanzenpflege/undo", "plant_id": sid, "kind": "watering"})
    messages = [await ws.receive_json(), await ws.receive_json()]
    result = next(m for m in messages if m["type"] == "result")
    assert result["result"]["undone"] is True
    after = next(m for m in messages if m["type"] == "event")["event"][0]["plants"][0]
    assert after["can_undo"]["watering"] is False
    assert after["tasks"]["watering"]["learned_factor"] == 1
    assert after["tasks"]["watering"]["due"] == old_due

    await ws.send_json({"id": 5, "type": "pflanzenpflege/undo", "plant_id": "nope", "kind": "watering"})
    assert (await ws.receive_json())["success"] is False


BASE = {"area": "room_a", "water_need": "moderate", "drainage": True}


async def _edit(hass: HomeAssistant, entry: MockConfigEntry, sid: str, data: dict) -> dict:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_PLANT), context={"source": "reconfigure", "subentry_id": sid}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    return result


async def test_overview_stays_live_after_reload(hass: HomeAssistant, hass_ws_client) -> None:
    """Adding a plant reloads the entry; an open card must not show old data."""
    entry = await _setup(hass)
    sid = await _add(hass, entry, {"name": "A", **BASE})
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "pflanzenpflege/overview"})
    assert (await ws.receive_json())["success"]
    await _add(hass, entry, {"name": "B", **BASE})
    await ws.send_json({"id": 2, "type": "pflanzenpflege/care", "plant_id": sid, "action": "watered"})
    event = None
    while (msg := await ws.receive_json()).get("id") != 2:
        event = msg
    plants = {p["name"]: p for p in event["event"][0]["plants"]}
    assert set(plants) == {"A", "B"}
    assert plants["A"]["can_undo"]["watering"] is True


async def test_editing_last_watered_corrects_history(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    sid = await _add(hass, entry, {"name": "A", **BASE})
    await entry.runtime_data.manager.async_care(sid, "watered")
    today = dt_util.now().date()

    await _edit(hass, entry, sid, {"name": "A", **BASE, "last_watered": today.isoformat()})
    events = entry.runtime_data.history.events(sid)
    assert "note" not in events[0]  # unchanged date leaves the entry alone

    day = today - timedelta(days=5)
    await _edit(hass, entry, sid, {"name": "A", **BASE, "last_watered": day.isoformat()})
    last = entry.runtime_data.history.last(sid, "watered")
    assert dt_util.as_local(last).date() == day
    assert len(entry.runtime_data.history.events(sid)) == 1


async def test_undo_only_recent_entries(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    sid = await _add(hass, entry, {"name": "A", **BASE})
    manager = entry.runtime_data.manager
    await manager.history.async_add(sid, "watered", when=dt_util.utcnow() - timedelta(days=3))
    await manager.async_care(sid, "watered")
    assert await manager.async_undo(sid, "watering") is True
    assert await manager.async_undo(sid, "watering") is False
    assert len(manager.history.events(sid)) == 1


async def test_changed_species_drops_old_link(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    sid = await _add(hass, entry, {"name": "A", "species": "Example one", **BASE})
    sub = entry.subentries[sid]
    hass.config_entries.async_update_subentry(
        entry, sub, data={**sub.data, "plantbook_pid": "example one"}
    )
    await hass.async_block_till_done()
    await _edit(hass, entry, sid, {"name": "A2", "species": "Example one", **BASE})
    assert entry.subentries[sid].data["plantbook_pid"] == "example one"
    await _edit(hass, entry, sid, {"name": "A2", "species": "Example two", **BASE})
    assert "plantbook_pid" not in entry.subentries[sid].data


async def test_button_entities_carry_the_plant_name(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    await _add(hass, entry, {"name": "Fern", **BASE})
    ids = [
        e.entity_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "button"
    ]
    assert len(ids) == 7 and all("fern" in i for i in ids)
