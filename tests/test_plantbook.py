"""Tests for the OpenPlantbook client, hints and options flow (mocked HTTP)."""

import pytest

from homeassistant.core import HomeAssistant

from custom_components.pflanzenpflege.plantbook import (
    API_BASE,
    TOKEN_URL,
    PlantbookAuthError,
    PlantbookCache,
    PlantbookClient,
    care_texts,
    species_hints,
    suggest_water_need,
)

DETAIL = {
    "pid": "example plant",
    "display_pid": "Example plant",
    "min_temp": 15,
    "max_temp": 28,
    "min_env_humid": 40,
    "max_env_humid": 70,
    "min_soil_moist": 15,
    "max_soil_moist": 35,
    "min_light_lux": 3000,
    "max_light_lux": 20000,
    "watering": "Water when the top soil is dry.",
    "fertilization": " ",
}


def test_suggest_water_need():
    assert suggest_water_need({"min_soil_moist": 10, "max_soil_moist": 30}) == "dry"
    assert suggest_water_need({"min_soil_moist": 15, "max_soil_moist": 50}) == "moderate"
    assert suggest_water_need({"min_soil_moist": 45, "max_soil_moist": 65}) == "wet"
    assert suggest_water_need({}) is None
    assert suggest_water_need(None) is None


def test_species_hints():
    hints = species_hints(DETAIL, 12.0, 80.0, "low")
    assert hints == {
        "species_hints": {"temperature": "too_cold", "humidity": "too_humid", "light": "too_dark"}
    }
    assert species_hints(DETAIL, 20.0, 50.0, "medium") == {"species_hints": {}}
    assert species_hints(DETAIL, None, None, None) == {"species_hints": {}}
    assert species_hints(None, 1, 1, "low") == {}


def test_care_texts():
    assert care_texts(DETAIL) == {"watering": "Water when the top soil is dry."}
    assert care_texts({"care": {"soil": "Loamy"}}) == {"soil": "Loamy"}
    assert care_texts(None) == {}


async def test_client_search_and_detail(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={"count": 1, "results": [{"pid": "example plant", "display_pid": "Example plant"}]},
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    client = PlantbookClient(hass, "id", "secret")
    assert await client.async_search("ex") == []  # too short, no request
    results = await client.async_search("example")
    assert results[0]["pid"] == "example plant"
    assert (await client.async_detail("example plant"))["max_temp"] == 28
    # token is reused
    assert sum(1 for c in aioclient_mock.mock_calls if c[1].path.endswith("/token/")) == 1


async def test_client_auth_error(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, status=401)
    with pytest.raises(PlantbookAuthError):
        await PlantbookClient(hass, "id", "bad").async_check()


async def test_cache_fetches_once(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    cache = PlantbookCache(hass)
    await cache.async_load()
    cache.client = PlantbookClient(hass, "id", "secret")
    assert (await cache.async_ensure("example plant"))["min_temp"] == 15
    await cache.async_ensure("example plant")
    detail_calls = [c for c in aioclient_mock.mock_calls if "detail" in c[1].path]
    assert len(detail_calls) == 1


def _detail_calls(aioclient_mock):
    return [c for c in aioclient_mock.mock_calls if "detail" in c[1].path]


async def test_rejected_category_falls_back(hass: HomeAssistant, aioclient_mock, caplog):
    url = f"{API_BASE}/plant/detail/example plant/"
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(url, params={"include": "care,poison"}, status=400, text="bad include")
    aioclient_mock.get(url, params={"include": "care"}, json=DETAIL)
    client = PlantbookClient(hass, "id", "secret")
    assert (await client.async_detail("example plant"))["max_temp"] == 28
    assert "bad include" in caplog.text
    assert len(_detail_calls(aioclient_mock)) == 2
    await client.async_detail("example plant")  # remembered, no second attempt needed
    assert len(_detail_calls(aioclient_mock)) == 3


async def test_rejected_species_is_paused(hass: HomeAssistant, aioclient_mock, caplog, freezer):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 864000})
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", status=400, text="unknown pid")
    cache = PlantbookCache(hass)
    await cache.async_load()
    cache.client = PlantbookClient(hass, "id", "secret")
    assert await cache.async_ensure("example plant") is None
    assert "unknown pid" in caplog.text
    await cache.async_ensure("example plant")
    assert len(_detail_calls(aioclient_mock)) == 2
    freezer.tick(25 * 3600)
    await cache.async_ensure("example plant")
    assert len(_detail_calls(aioclient_mock)) == 4


async def _setup_entry(hass: HomeAssistant, options=None):
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.pflanzenpflege.const import DOMAIN

    entry = MockConfigEntry(
        domain=DOMAIN, title="Pflanzenpflege", data={}, unique_id=DOMAIN, options=options or {}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_options_credentials(hass: HomeAssistant, aioclient_mock):
    entry = await _setup_entry(hass)
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(f"{API_BASE}/plant/search", json={"results": []})

    result = await hass.config_entries.options.async_init(entry.entry_id)
    bad = await hass.config_entries.options.async_configure(
        result["flow_id"], {"plantbook_client_id": "id"}
    )
    assert bad["errors"] == {"base": "plantbook_incomplete"}
    ok = await hass.config_entries.options.async_configure(
        result["flow_id"], {"plantbook_client_id": "id", "plantbook_client_secret": "secret"}
    )
    assert ok["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.options["plantbook_client_id"] == "id"


async def test_options_wrong_credentials(hass: HomeAssistant, aioclient_mock):
    entry = await _setup_entry(hass)
    aioclient_mock.post(TOKEN_URL, status=401)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    res = await hass.config_entries.options.async_configure(
        result["flow_id"], {"plantbook_client_id": "id", "plantbook_client_secret": "x"}
    )
    assert res["errors"] == {"base": "plantbook_auth"}


async def test_plant_flow_with_search(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={"count": 1, "results": [{"pid": "example plant", "display_pid": "Example plant"}]},
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    entry = await _setup_entry(
        hass, {"plantbook_client_id": "id", "plantbook_client_secret": "secret"}
    )

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "user"}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"query": "example"}
    )
    assert result["step_id"] == "pick"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"pid": "example plant"}
    )
    assert result["step_id"] == "details"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Fern", "species": "Example plant", "water_need": "dry", "area": "room",
         "placement": "indoor", "drainage": True, "light": "low"},
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    sub = next(iter(entry.subentries.values()))
    assert sub.data["plantbook_pid"] == "example plant"

    state = next(
        s for s in hass.states.async_all("sensor") if "next_watering" in s.entity_id
    )
    assert state.attributes["species_care"]["watering"].startswith("Water")
    assert state.attributes["species_hints"]["light"] == "too_dark"


async def test_card_search_and_pending_species(hass: HomeAssistant, aioclient_mock, hass_ws_client):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={
            "count": 1,
            "results": [{"pid": "example plant", "display_pid": "Example plant", "category": "Cat"}],
        },
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    entry = await _setup_entry(
        hass, {"plantbook_client_id": "id", "plantbook_client_secret": "secret"}
    )
    ws = await hass_ws_client(hass)

    await ws.send_json({"id": 1, "type": "pflanzenpflege/search", "query": "example"})
    res = await ws.receive_json()
    assert res["success"] and res["result"][0] == {
        "pid": "example plant", "name": "Example plant", "category": "Cat"
    }

    await ws.send_json(
        {"id": 2, "type": "pflanzenpflege/select", "pid": "example plant", "name": "Example plant"}
    )
    assert (await ws.receive_json())["success"]

    # the next plant flow skips search and pick and goes straight to the form
    flow = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "user"}
    )
    assert flow["step_id"] == "details"
    # pending is used once
    flow2 = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "user"}
    )
    assert flow2["step_id"] == "user"


async def test_card_not_configured(hass: HomeAssistant, hass_ws_client):
    await _setup_entry(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "pflanzenpflege/search", "query": "example"})
    res = await ws.receive_json()
    assert not res["success"] and res["error"]["code"] == "not_configured"


async def test_suggestion_sync_and_dropdown(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={"results": [{"pid": "example plant", "display_pid": "Example plant"}]},
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    entry = await _setup_entry(
        hass,
        {
            "plantbook_client_id": "id",
            "plantbook_client_secret": "secret",
            "suggestion_terms": "example, ab",
        },
    )
    cache = entry.runtime_data.plantbook
    assert cache.suggestions() == [("example plant", "Example plant")]
    # the term "ab" is too short and skipped, "example" is queried once per day
    searches = [c for c in aioclient_mock.mock_calls if c[1].path.endswith("plant/search")]
    assert len(searches) == 1
    await cache.async_sync_suggestions(["example"])
    assert len([c for c in aioclient_mock.mock_calls if c[1].path.endswith("plant/search")]) == 1

    # choosing a suggestion in the dropdown skips the result list
    flow = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "user"}
    )
    assert flow["step_id"] == "user"
    flow = await hass.config_entries.subentries.async_configure(
        flow["flow_id"], {"query": "example plant"}
    )
    assert flow["step_id"] == "details"


async def test_request_budget_stops_requests(hass: HomeAssistant, aioclient_mock):
    from custom_components.pflanzenpflege.plantbook import HARD_STOP, PlantbookConnectionError

    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(f"{API_BASE}/plant/search", json={"results": []})
    cache = PlantbookCache(hass)
    await cache.async_load()
    cache.client = PlantbookClient(hass, "id", "secret", budget=cache)
    for _ in range(HARD_STOP):
        assert cache.take()
    with pytest.raises(PlantbookConnectionError):
        await cache.client.async_search("example")


async def test_card_suggestions_detail_clear(hass: HomeAssistant, aioclient_mock, hass_ws_client):
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={"results": [{"pid": "example plant", "display_pid": "Example plant"}]},
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    entry = await _setup_entry(
        hass, {"plantbook_client_id": "id", "plantbook_client_secret": "secret"}
    )
    ws = await hass_ws_client(hass)

    await ws.send_json({"id": 1, "type": "pflanzenpflege/suggestions"})
    res = (await ws.receive_json())["result"]
    assert res["suggestions"] == [{"pid": "example plant", "name": "Example plant"}]
    assert res["used"] == [] and res["pending"] is None

    await ws.send_json({"id": 2, "type": "pflanzenpflege/detail", "pid": "example plant"})
    detail = (await ws.receive_json())["result"]
    assert detail["temperature_c"] == [15, 28]
    assert detail["water_need"] == "dry"
    assert detail["care"] == {"watering": "Water when the top soil is dry."}

    await ws.send_json(
        {"id": 3, "type": "pflanzenpflege/select", "pid": "example plant", "name": "Example plant"}
    )
    await ws.receive_json()
    await ws.send_json({"id": 4, "type": "pflanzenpflege/suggestions"})
    assert (await ws.receive_json())["result"]["pending"]["pid"] == "example plant"
    await ws.send_json({"id": 5, "type": "pflanzenpflege/clear"})
    assert (await ws.receive_json())["success"]
    await ws.send_json({"id": 6, "type": "pflanzenpflege/suggestions"})
    assert (await ws.receive_json())["result"]["pending"] is None
    assert entry.runtime_data.plantbook.peek_pending() is None


async def test_options_hide_secret_and_allow_no_terms(hass: HomeAssistant, aioclient_mock) -> None:
    """The secret is not sent to the form, empty keeps it; emptied terms stay empty."""
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    entry = await _setup_entry(
        hass,
        {
            "plantbook_client_id": "id",
            "plantbook_client_secret": "secret",
            "suggestion_terms": "",
        },
    )
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    field = next(k for k in flow["data_schema"].schema if k == "plantbook_client_secret")
    assert not field.description
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"plantbook_client_id": "id"}
    )
    assert result["type"] == "create_entry"
    assert entry.options["plantbook_client_secret"] == "secret"
    assert entry.options["suggestion_terms"] == ""
    await hass.async_block_till_done()
    assert not any("/plant/search" in str(c[1]) for c in aioclient_mock.mock_calls)

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], {})
    await hass.async_block_till_done()
    assert "plantbook_client_secret" not in entry.options


async def test_link_species_when_editing(hass: HomeAssistant, aioclient_mock) -> None:
    """A plant without species data can be linked later."""
    aioclient_mock.post(TOKEN_URL, json={"access_token": "t", "expires_in": 3600})
    aioclient_mock.get(
        f"{API_BASE}/plant/search",
        json={"results": [{"pid": "example plant", "display_pid": "Example plant"}]},
    )
    aioclient_mock.get(f"{API_BASE}/plant/detail/example plant/", json=DETAIL)
    entry = await _setup_entry(
        hass,
        {
            "plantbook_client_id": "id",
            "plantbook_client_secret": "secret",
            "suggestion_terms": "",
        },
    )
    flow = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "user"}
    )
    flow = await hass.config_entries.subentries.async_configure(flow["flow_id"], {})
    await hass.config_entries.subentries.async_configure(
        flow["flow_id"], {"name": "P", "species": "Example plant", "area": "room_a"}
    )
    await hass.async_block_till_done()
    sid = next(iter(entry.subentries))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "plant"), context={"source": "reconfigure", "subentry_id": sid}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "P", "species": "Example plant", "area": "room_a", "link_species": True},
    )
    assert result["step_id"] == "pick"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"pid": "example plant"}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    data = entry.subentries[sid].data
    assert data["plantbook_pid"] == "example plant" and "link_species" not in data
