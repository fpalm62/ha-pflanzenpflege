"""Tests for the species identification from a photo (mocked HTTP)."""

import contextlib
import io

import pytest
from PIL import Image

from homeassistant.core import HomeAssistant

from custom_components.pflanzenpflege import images
from custom_components.pflanzenpflege.const import CONF_PLANTNET_KEY, DOMAIN
from custom_components.pflanzenpflege.plantnet import API_BASE
from pytest_homeassistant_custom_component.common import MockConfigEntry

IDENTIFY = f"{API_BASE}/identify/all"
QUOTA = f"{API_BASE}/quota/daily"
RESULT = {
    "results": [
        {
            "score": 0.90734,
            "species": {
                "scientificNameWithoutAuthor": "Example × hybrida",
                "commonNames": ["Example plant", "Other"],
            },
        },
        {"score": 0.05, "species": {"scientificNameWithoutAuthor": "Example minor"}},
        {"score": 0.01, "species": {}},
    ]
}


async def _setup(hass: HomeAssistant, options=None):
    entry = MockConfigEntry(domain=DOMAIN, title="P", data={}, unique_id=DOMAIN, options=options or {})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
def upload(tmp_path, monkeypatch):
    """A photo with a camera tag and a file that is no photo."""
    good, bad = tmp_path / "good.jpg", tmp_path / "bad.jpg"
    exif = Image.Exif()
    exif[0x010F] = "SecretCamera"
    Image.new("RGB", (3000, 2000), "green").save(good, exif=exif)
    assert b"SecretCamera" in good.read_bytes()
    bad.write_bytes(b"no image")
    monkeypatch.setattr(
        images, "process_uploaded_file",
        lambda _hass, name: contextlib.nullcontext(good if name == "good" else bad),
    )


async def _identify(ws, number, file_id="good"):
    await ws.send_json({"id": number, "type": "pflanzenpflege/identify", "file_id": file_id})
    return await ws.receive_json()


async def test_photo_is_sent_without_metadata(hass: HomeAssistant, upload) -> None:
    photo = await images.async_read_upload(hass, "good")
    assert b"SecretCamera" not in photo
    with Image.open(io.BytesIO(photo)) as img:
        assert img.format == "JPEG" and max(img.size) == images.IDENTIFY_SIDE and not img.getexif()


async def test_identify(hass: HomeAssistant, hass_ws_client, hass_admin_user, aioclient_mock, upload):
    await _setup(hass, {CONF_PLANTNET_KEY: "k"})
    aioclient_mock.post(IDENTIFY, json=RESULT)
    ws = await hass_ws_client(hass)
    assert (await _identify(ws, 1))["result"] == [
        {"species": "Example x hybrida", "common_name": "Example plant", "score": 0.907},
        {"species": "Example minor", "common_name": None, "score": 0.05},
    ]
    assert aioclient_mock.mock_calls[-1][1].query["api-key"] == "k"
    assert (await _identify(ws, 2, "bad"))["error"]["code"] == "invalid_photo"
    hass_admin_user.groups = []
    assert (await _identify(ws, 3))["error"]["code"] == "unauthorized"


@pytest.mark.parametrize(("status", "code"), [(401, "auth"), (429, "quota"), (500, "unavailable")])
async def test_identify_errors(
    hass: HomeAssistant, hass_ws_client, aioclient_mock, upload, caplog, status, code
) -> None:
    await _setup(hass, {CONF_PLANTNET_KEY: "topsecretkey"})
    aioclient_mock.post(IDENTIFY, status=status)
    res = await _identify(await hass_ws_client(hass), 1)
    assert res["error"]["code"] == code
    assert "topsecretkey" not in caplog.text + str(res)


async def test_no_plant_and_not_configured(hass: HomeAssistant, hass_ws_client, aioclient_mock, upload):
    entry = await _setup(hass)
    ws = await hass_ws_client(hass)
    assert (await _identify(ws, 1))["error"]["code"] == "not_configured"
    assert not aioclient_mock.mock_calls
    aioclient_mock.post(IDENTIFY, status=404)
    hass.config_entries.async_update_entry(entry, options={CONF_PLANTNET_KEY: "k"})
    await hass.async_block_till_done()
    assert (await _identify(ws, 2))["result"] == []
    await ws.send_json({"id": 3, "type": "pflanzenpflege/overview", "full": True})
    await ws.receive_json()
    event = (await ws.receive_json())["event"]
    assert event["identify"] is True and "k" not in event


async def _options(hass, entry, identify):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    res = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"announce": {}, "identify": identify}
    )
    await hass.async_block_till_done()
    return res


async def test_options_key(hass: HomeAssistant, aioclient_mock) -> None:
    entry = await _setup(hass)
    assert (await _options(hass, entry, {"plantnet_enabled": True}))["errors"] == {
        "base": "plantnet_incomplete"
    }
    aioclient_mock.get(QUOTA, status=401)
    res = await _options(hass, entry, {"plantnet_api_key": "bad"})
    assert res["errors"] == {"base": "plantnet_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(QUOTA, json={})
    await _options(hass, entry, {"plantnet_api_key": " new "})
    assert entry.options[CONF_PLANTNET_KEY] == "new"
    # Empty keeps the key without another check, switching off deletes it.
    await _options(hass, entry, {"plantnet_enabled": True})
    assert entry.options[CONF_PLANTNET_KEY] == "new"
    assert len(aioclient_mock.mock_calls) == 1
    await _options(hass, entry, {"plantnet_enabled": False})
    assert CONF_PLANTNET_KEY not in entry.options
