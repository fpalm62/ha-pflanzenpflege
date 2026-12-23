"""Plant photos: stored in the Home Assistant config folder, shown via image entities."""

from __future__ import annotations

import io
import logging
import time
import uuid
from pathlib import Path

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

MAX_SIDE = 1024
IDENTIFY_SIDE = 1600


def image_dir(hass: HomeAssistant) -> Path:
    """Folder with the stored photos."""
    return Path(hass.config.path(DOMAIN))


def image_path(hass: HomeAssistant, image_id: str) -> Path:
    """File of a stored photo."""
    return image_dir(hass) / f"{image_id}.jpg"


def _store(source: Path, target: Path) -> None:
    """Shrink and save as JPEG (blocking)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image, ImageOps  # noqa: PLC0415

        with Image.open(source) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            img.save(target, "JPEG", quality=85)
    except ImportError:
        target.write_bytes(source.read_bytes())


async def async_store_upload(hass: HomeAssistant, file_id: str) -> str:
    """Store an uploaded photo and return its new image id."""
    image_id = uuid.uuid4().hex
    target = image_path(hass, image_id)

    def _run() -> None:
        with process_uploaded_file(hass, file_id) as source:
            _store(source, target)

    await hass.async_add_executor_job(_run)
    return image_id


async def async_read_upload(hass: HomeAssistant, file_id: str) -> bytes:
    """Return an uploaded photo as JPEG without metadata such as the location."""

    def _run() -> bytes:
        from PIL import Image, ImageOps  # noqa: PLC0415

        out = io.BytesIO()
        with process_uploaded_file(hass, file_id) as source, Image.open(source) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((IDENTIFY_SIDE, IDENTIFY_SIDE))
            img.info.clear()
            img.save(out, "JPEG", quality=90)
        return out.getvalue()

    return await hass.async_add_executor_job(_run)


async def async_delete(hass: HomeAssistant, image_id: str | None) -> None:
    """Delete a stored photo."""
    if not image_id:
        return
    path = image_path(hass, image_id)
    await hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))


async def async_prune(hass: HomeAssistant, keep: set[str]) -> None:
    """Delete photos that no plant uses any more."""
    folder = image_dir(hass)

    def _run() -> None:
        if not folder.is_dir():
            return
        for file in folder.glob("*.jpg"):
            # A photo that is just being added is not linked to its plant yet.
            if file.stem not in keep and time.time() - file.stat().st_mtime > 3600:
                file.unlink(missing_ok=True)

    await hass.async_add_executor_job(_run)
