"""Tests for push reminders and buttons."""

from homeassistant.config_entries import ConfigSubentryData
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
    assert calls[-1].data["message"] == "clear_notification"


async def test_buttons_created_and_log(hass: HomeAssistant) -> None:
    entry, _ = await _setup_overdue(hass)
    buttons = [
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain == "button"
    ]
    assert len(buttons) == 2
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
