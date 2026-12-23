"""Species identification from a photo with the Pl@ntNet API.

The API key is entered by the user in the integration options. A photo is only
sent when the user asks for it. The key is part of the request URL, so errors
raised here never contain the URL.
"""

from __future__ import annotations

from typing import Any

from aiohttp import ClientError, FormData

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

API_BASE = "https://my-api.plantnet.org/v2"
MAX_RESULTS = 5


class PlantnetError(Exception):
    """Pl@ntNet could not be reached or returned an error."""


class PlantnetAuthError(PlantnetError):
    """The API key was rejected."""


class PlantnetQuotaError(PlantnetError):
    """The daily limit is used up."""


async def _request(hass: HomeAssistant, method: str, path: str, key: str, **kwargs: Any) -> Any:
    params = {"api-key": key, **kwargs.pop("params", {})}
    session = async_get_clientsession(hass)
    try:
        async with session.request(
            method, f"{API_BASE}/{path}", params=params, timeout=30, **kwargs
        ) as resp:
            if resp.status in (401, 403):
                raise PlantnetAuthError("key rejected")
            if resp.status == 404:  # no plant recognized
                return None
            if resp.status == 429:
                raise PlantnetQuotaError("daily limit reached")
            if resp.status >= 400:
                raise PlantnetError(f"request failed ({resp.status})")
            return await resp.json()
    except (ClientError, TimeoutError, ValueError) as err:
        raise PlantnetError(f"cannot reach Pl@ntNet ({type(err).__name__})") from None


async def async_check(hass: HomeAssistant, key: str) -> None:
    """Raise if the key does not work; does not use up an identification."""
    await _request(hass, "GET", "quota/daily", key)


async def async_identify(hass: HomeAssistant, key: str, photo: bytes) -> list[dict[str, Any]]:
    """Return probable species, best first."""
    form = FormData()
    form.add_field("images", photo, filename="plant.jpg", content_type="image/jpeg")
    form.add_field("organs", "auto")
    lang = "de" if hass.config.language.startswith("de") else "en"
    data = await _request(
        hass, "POST", "identify/all", key,
        params={"lang": lang, "nb-results": str(MAX_RESULTS)}, data=form,
    )
    found = []
    for result in (data or {}).get("results") or []:
        species = result.get("species") or {}
        if name := species.get("scientificNameWithoutAuthor"):
            found.append(
                {
                    "species": name.replace("×", "x"),  # OpenPlantbook writes hybrids with "x"
                    "common_name": next(iter(species.get("commonNames") or []), None),
                    "score": round(float(result.get("score") or 0), 3),
                }
            )
    return found[:MAX_RESULTS]
