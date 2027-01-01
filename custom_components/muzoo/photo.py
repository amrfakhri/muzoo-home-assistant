"""People's own picture as a wallpaper. It stays in this Home Assistant: one file, already made small by the page it was chosen on."""

import base64
import binascii
import hashlib
from pathlib import Path

from .const import DOMAIN

MOST = 900_000  # bytes
NAME = "photo.jpg"  # asked for where the files of Plus are: that address is only known to signed-in screens


def where(hass) -> Path:
    """Tell where the picture is kept."""
    return Path(hass.config.path(".storage", DOMAIN + ".photo"))


def read(path: Path) -> bytes:
    """Read it, or nothing."""
    try:
        data = path.read_bytes()
    except OSError:
        return b""
    return data if right(data) else b""


def right(data: bytes) -> bool:
    """Tell whether this is a picture as the settings page makes them."""
    return 100 < len(data) <= MOST and data[:3] == b"\xff\xd8\xff" and data[-2:] == b"\xff\xd9"


def unpack(text: str) -> bytes:
    """Take it out of the message of the page."""
    try:
        data = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        return b""
    return data if right(data) else b""


def write(path: Path, data: bytes) -> None:
    """Keep it, or remove it when there is none."""
    if not data:
        path.unlink(missing_ok=True)
        return
    new = path.with_name(path.name + ".new")
    new.write_bytes(data)
    new.replace(path)


def mark(data: bytes) -> str:
    """Tell one picture from the next."""
    return hashlib.sha256(data).hexdigest()[:8] if data else ""
