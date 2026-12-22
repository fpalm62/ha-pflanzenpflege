"""Photo diary: all photos of a plant with their date. The newest one is the cover."""

from __future__ import annotations

from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import images
from .const import DOMAIN
from .model import Plant

STORAGE_VERSION = 1
PHOTO_URL = f"/api/{DOMAIN}/photo/{{image_id}}"


class PhotoStore:
    """Photos per plant, oldest first."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, list[dict[str, Any]]]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.photos"
        )
        self._data: dict[str, list[dict[str, Any]]] = {}

    async def async_load(self, plants: list[Plant]) -> None:
        """Load the diary, forget deleted plants and take over cover photos."""
        self._data = await self._store.async_load() or {}
        before = {k: list(v) for k, v in self._data.items()}
        valid = {p.plant_id for p in plants}
        self._data = {k: v for k, v in self._data.items() if k in valid}
        for plant in plants:
            if plant.image_id and plant.image_id not in {
                p["id"] for p in self._data.get(plant.plant_id, [])
            }:
                path = images.image_path(self._hass, plant.image_id)
                taken = await self._hass.async_add_executor_job(
                    lambda path=path: path.stat().st_mtime if path.is_file() else None
                )
                when = datetime.fromtimestamp(taken, UTC) if taken else dt_util.utcnow()
                self._insert(plant.plant_id, plant.image_id, when)
        if self._data != before:
            await self._store.async_save(self._data)

    def _insert(self, plant_id: str, image_id: str, when: datetime) -> None:
        rows = self._data.setdefault(plant_id, [])
        rows.append({"id": image_id, "time": when.isoformat()})
        rows.sort(key=lambda r: r["time"])

    def ids(self) -> set[str]:
        """All stored photo ids."""
        return {row["id"] for rows in self._data.values() for row in rows}

    def photos(self, plant_id: str) -> list[dict[str, Any]]:
        """Photos of a plant, oldest first."""
        return list(self._data.get(plant_id, []))

    async def async_add(self, plant_id: str, image_id: str) -> None:
        """Add a photo taken now."""
        self._insert(plant_id, image_id, dt_util.utcnow())
        await self._store.async_save(self._data)

    async def async_remove(self, plant_id: str, image_id: str) -> str | None:
        """Delete a photo; returns the id of the newest one that is left."""
        rows = [r for r in self._data.get(plant_id, []) if r["id"] != image_id]
        self._data[plant_id] = rows
        await self._store.async_save(self._data)
        await images.async_delete(self._hass, image_id)
        return rows[-1]["id"] if rows else None


class PhotoView(HomeAssistantView):
    """Serves diary photos; the card uses signed URLs."""

    url = PHOTO_URL
    name = f"api:{DOMAIN}:photo"

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass

    async def get(self, request: web.Request, image_id: str) -> web.Response:
        """Return one photo."""
        known = any(
            image_id in entry.runtime_data.photos.ids()
            for entry in self._hass.config_entries.async_loaded_entries(DOMAIN)
        )
        if not known:  # also keeps arbitrary paths out
            return web.Response(status=HTTPStatus.NOT_FOUND)
        path = images.image_path(self._hass, image_id)
        body = await self._hass.async_add_executor_job(
            lambda: path.read_bytes() if path.is_file() else None
        )
        if body is None:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.Response(
            body=body,
            content_type="image/jpeg",
            headers={"Cache-Control": "private, max-age=86400"},
        )
