"""Tests for push reminders and buttons."""

import os
from types import MappingProxyType

from homeassistant.config_entries import ConfigSubentry, ConfigSubentryData
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.pflanzenpflege.const import DOMAIN, SUBENTRY_PLANT


async def _setup_overdue(hass: HomeAssistant) -> tuple[MockConfigEntry, list[ServiceCall]]:
    calls: list[ServiceCall] = []

    async def _notify(call: ServiceCall) -> None:
        calls.append(call)

    hass.services.async_register("notify", "mobile_app_phone", _notify)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pflanzenpflege",
        data={},
        unique_id=DOMAIN,
        options={"notify_services": ["mobile_app_phone"]},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_PLANT,
                title="Fern",
                unique_id=None,
                data={"created_at": "2020-01-01", "area": "room_a", "water_need": "moderate"},
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, calls


async def test_send_reminders_service(hass: HomeAssistant) -> None:
    _, calls = await _setup_overdue(hass)
    await hass.services.async_call(DOMAIN, "send_reminders", blocking=True)
    assert len(calls) == 1
    data = calls[0].data
    assert "Fern" in data["message"]
    titles = [a["title"] for a in data["data"]["actions"]]
    assert len(titles) == 3 and titles[-1] in ("Später", "Later")
    assert all(a["action"].startswith("PFLANZENPFLEGE|") for a in data["data"]["actions"])


async def test_action_logs_watering_and_clears(hass: HomeAssistant) -> None:
    entry, calls = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    assert any(k == "watering" for _, k in manager.due_by_room()["room_a"][1])

    hass.bus.async_fire("mobile_app_notification_action", {"action": "PFLANZENPFLEGE|WATER|room_a"})
    await hass.async_block_till_done()
    assert all(k != "watering" for _, k in manager.due_by_room().get("room_a", ("", []))[1])
    assert any(c.data["message"] == "clear_notification" for c in calls)


async def test_buttons_created_and_log(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    buttons = [
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "button"
    ]
    assert len(buttons) == 7
    water = next(e for e in buttons if e.unique_id.endswith("watered"))
    await hass.services.async_call(
        "button", "press", {"entity_id": water.entity_id}, blocking=True
    )
    manager = entry.runtime_data.manager
    assert all(k != "watering" for _, k in manager.due_by_room().get("room_a", ("", []))[1])


async def test_no_services_no_message(hass: HomeAssistant) -> None:
    entry, calls = await _setup_overdue(hass)
    hass.config_entries.async_update_entry(entry, options={})
    await hass.async_block_till_done()
    await hass.services.async_call(DOMAIN, "send_reminders", blocking=True)
    assert calls == []


async def test_photo_upload_entity_and_push(
    hass: HomeAssistant, tmp_path, hass_client_no_auth
) -> None:
    """A photo uploaded in the plant form becomes an image entity and is sent in the push."""
    import contextlib
    from unittest.mock import patch

    from PIL import Image

    from custom_components.pflanzenpflege import images

    src = tmp_path / "upload.png"
    Image.new("RGB", (2000, 1000), "green").save(src)

    @contextlib.contextmanager
    def _fake(hass_, file_id):
        assert file_id == "0b3f3a52-6f1c-4a0e-9d52-3f8e3d2a9c11"
        yield src

    entry, calls = await _setup_overdue(hass)
    with patch.object(images, "process_uploaded_file", _fake):
        flow = await hass.config_entries.subentries.async_init(
            (entry.entry_id, SUBENTRY_PLANT), context={"source": "user"}
        )
        assert flow["step_id"] == "details"
        result = await hass.config_entries.subentries.async_configure(
            flow["flow_id"],
            {
                "name": "Photo plant",
                "photo": "0b3f3a52-6f1c-4a0e-9d52-3f8e3d2a9c11",
                "area": "room_a",
                "placement": "indoor",
                "water_need": "moderate",
                "drainage": True,
            },
        )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    sub = next(s for s in entry.subentries.values() if s.title == "Photo plant")
    image_id = sub.data["image_id"]
    assert "photo" not in sub.data
    stored = images.image_path(hass, image_id)
    assert stored.is_file()
    with Image.open(stored) as img:
        assert max(img.size) <= 1024

    ent = er.async_get(hass).async_get_entity_id("image", DOMAIN, f"{sub.subentry_id}_image")
    assert ent is not None
    assert hass.states.get(ent).attributes["entity_picture"].startswith("/api/image_proxy/")

    # the push picks the photo of a due plant that has one
    plant = next(p for p in entry.runtime_data.manager.plants() if p.name == "Photo plant")
    url = entry.runtime_data.notifier._room_picture([plant])
    # signed, so it still works after the token of the image entity has changed
    assert url and url.startswith("/api/image_proxy/") and "authSig=" in url
    assert entry.runtime_data.notifier._room_picture([plant]) == url
    client = await hass_client_no_auth()
    entity = hass.data["image"].get_entity(ent)
    for _ in range(3):
        entity.async_update_token()
    response = await client.get(url)
    assert response.status == 200 and response.content_type == "image/jpeg"
    assert (await client.get(url.split("?")[0])).status in (401, 403)


async def test_unused_photos_are_pruned(hass: HomeAssistant, tmp_path) -> None:
    from custom_components.pflanzenpflege import images

    folder = images.image_dir(hass)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("orphan.jpg", "fresh.jpg"):
        (folder / name).write_bytes(b"x")
    os.utime(folder / "orphan.jpg", (1, 1))
    await _setup_overdue(hass)
    assert not (folder / "orphan.jpg").exists()
    assert (folder / "fresh.jpg").exists()  # may belong to a plant that is just being added


async def test_feedback_learning_via_push_and_buttons(hass: HomeAssistant) -> None:
    """Watering via push asks for feedback; answers change the learned factor."""
    entry, calls = await _setup_overdue(hass)
    data = entry.runtime_data
    plant = data.manager.plants()[0]
    base = data.manager.status(plant, "watering").due

    hass.bus.async_fire("mobile_app_notification_action", {"action": "PFLANZENPFLEGE|WATER|room_a"})
    await hass.async_block_till_done()
    asks = [c for c in calls if "Too early" in str(c.data.get("data", {}).get("actions", ""))]
    assert asks, "feedback question was not sent"

    interval_before = data.manager.status(plant, "watering").attributes["interval_days"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"PFLANZENPFLEGE|EARLY|{plant.plant_id}"})
    await hass.async_block_till_done()
    attrs = data.manager.status(plant, "watering").attributes
    assert attrs["learned_factor"] == 1.1 and attrs["feedback_count"] == 1
    assert attrs["interval_days"] > interval_before
    assert base is not None


async def test_feedback_buttons_replace_and_limits(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    await manager.async_log(plant.plant_id, "watered")
    assert await manager.async_feedback(plant.plant_id, "too_late") == 0.9091
    # same direction for the same watering is ignored
    assert await manager.async_feedback(plant.plant_id, "too_late") is None
    # the other direction replaces the first answer instead of stacking
    assert await manager.async_feedback(plant.plant_id, "too_early") == 1.1
    assert manager.learning.count(plant.plant_id) == 1
    # a new watering allows a new feedback
    await manager.async_log(plant.plant_id, "watered")
    assert await manager.async_feedback(plant.plant_id, "too_early") == 1.21


def test_adjust_is_clamped():
    from custom_components.pflanzenpflege.learning import MAX_FACTOR, MIN_FACTOR, adjust

    f = 1.0
    for _ in range(50):
        f = adjust(f, "too_early")
    assert f == MAX_FACTOR
    for _ in range(100):
        f = adjust(f, "too_late")
    assert f == MIN_FACTOR


async def test_repotting_sensor_todo_and_pot_update(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    # created in 2020, so repotting is overdue and listed with the other tasks
    assert any(k == "repotting" for _, k in manager.due_by_room()["room_a"][1])
    todo = hass.states.get("todo.pflanzenpflege_care_tasks")
    assert todo is not None

    sensor = next(
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "sensor" and e.unique_id.endswith("next_repotting")
    )
    await hass.services.async_call(
        DOMAIN,
        "log_care",
        {"entity_id": sensor.entity_id, "type": "repotted", "pot_diameter_cm": 24},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert all(k != "repotting" for _, k in manager.due_by_room().get("room_a", ("", []))[1])
    sub = entry.subentries[plant.plant_id]
    assert sub.data["pot_diameter_cm"] == 24


async def test_health_log_and_history_service(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    sensor = next(
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "sensor" and e.unique_id.endswith("next_watering")
    )
    await hass.services.async_call(
        DOMAIN,
        "log_care",
        {"entity_id": sensor.entity_id, "type": "pest_found", "note": "spider mites"},
        blocking=True,
    )
    await hass.async_block_till_done()
    attrs = hass.states.get(sensor.entity_id).attributes
    assert attrs["health_log"][0]["type"] == "pest_found"
    assert attrs["health_log"][0]["note"] == "spider mites"

    res = await hass.services.async_call(
        DOMAIN,
        "get_history",
        {"entity_id": sensor.entity_id, "types": ["pest_found"]},
        blocking=True,
        return_response=True,
    )
    events = res[sensor.entity_id]["events"]
    assert [e["type"] for e in events] == ["pest_found"]
    assert manager.health_log(plant.plant_id, 5)[0]["note"] == "spider mites"


async def test_fertilizing_feedback_is_separate_from_watering(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    await manager.async_log(plant.plant_id, "fertilized")
    assert await manager.async_feedback(plant.plant_id, "too_early", "fertilizing") == 1.1
    assert manager.learning.factor(plant.plant_id) == 1.0  # watering untouched
    attrs = manager.status(plant, "fertilizing").attributes
    assert attrs["learned_factor"] == 1.1 and attrs["feedback_count"] == 1


async def test_hydro_plant_texts_and_mode(hass: HomeAssistant) -> None:
    calls = []

    async def _notify(call):
        calls.append(call)

    hass.services.async_register("notify", "mobile_app_phone", _notify)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Pflanzenpflege",
        data={},
        unique_id=DOMAIN,
        options={"notify_services": ["mobile_app_phone"]},
        subentries_data=[
            ConfigSubentryData(
                subentry_type=SUBENTRY_PLANT,
                title="Pothos",
                unique_id=None,
                data={"created_at": "2020-01-01", "area": "room_a", "substrate": "hydro"},
            )
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    assert manager.task_text(plant, "watering") in ("Wasser nachfüllen", "refill water")
    assert manager.task_text(plant, "fertilizing") in ("Lösung wechseln", "replace solution")
    assert manager.status(plant, "watering").attributes["mode"] == "hydro_refill"
    names = {e.original_name for e in er.async_get(hass).entities.values() if e.domain == "button"}
    assert {"Water refilled", "Solution replaced"} <= names
    await hass.services.async_call(DOMAIN, "send_reminders", blocking=True)
    assert "All refilled" in [a["title"] for a in calls[0].data["data"]["actions"]]
    assert "refill water" in calls[0].data["message"] or "Wasser nachfüllen" in calls[0].data["message"]


async def test_fertilize_push_asks_and_learns(hass: HomeAssistant) -> None:
    entry, calls = await _setup_overdue(hass)
    manager = entry.runtime_data.manager
    plant = manager.plants()[0]
    hass.bus.async_fire(
        "mobile_app_notification_action", {"action": "PFLANZENPFLEGE|FERTILIZE|room_a"}
    )
    await hass.async_block_till_done()
    assert any("_fbf" in c.data.get("data", {}).get("tag", "") for c in calls)
    hass.bus.async_fire("mobile_app_notification_action", {"action": f"PFLANZENPFLEGE|FLATE|{plant.plant_id}"})
    await hass.async_block_till_done()
    assert manager.learning.factor(plant.plant_id, "fertilizing") < 1.0
    assert manager.learning.factor(plant.plant_id) == 1.0


async def test_push_asks_each_plant_on_its_own(hass: HomeAssistant) -> None:
    """With several plants every one gets its own question and its own factor."""
    entry, calls = await _setup_overdue(hass)
    hass.config_entries.async_add_subentry(
        entry,
        ConfigSubentry(
            subentry_type=SUBENTRY_PLANT,
            title="Ivy",
            unique_id=None,
            data=MappingProxyType(
                {"created_at": "2020-01-01", "area": "room_a", "water_need": "moderate"}
            ),
        ),
    )
    await hass.async_block_till_done()
    manager = entry.runtime_data.manager
    fern, ivy = sorted(manager.plants(), key=lambda p: p.name)

    async def fire(action: str) -> dict:
        calls.clear()
        hass.bus.async_fire("mobile_app_notification_action", {"action": action})
        await hass.async_block_till_done()
        return calls[-1].data

    assert "Fern" in (await fire("PFLANZENPFLEGE|WATER|room_a"))["title"]
    assert "Ivy" in (await fire(f"PFLANZENPFLEGE|LATE|{fern.plant_id}"))["title"]
    done = await fire(f"PFLANZENPFLEGE|OK|{ivy.plant_id}")
    assert done["message"] == "clear_notification"
    assert manager.learning.factor(fern.plant_id) < 1
    assert manager.learning.factor(ivy.plant_id) == 1
