"""The locked packages: Plus with its pets, voices and outfits, and one for each extra pet. A key from the key service opens them for this home. They hold sounds, pictures and the movements of the pet. The movements run in the browser only, never here. No Home Assistant in here."""

from __future__ import annotations

import base64
from contextlib import suppress
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import zipfile

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAKER = "8UbM4IChLjLmZZLLnVymLVXiXYpnKUSpt490N94iq3s="  # whoever has the other half can make a package
SERVICE = "n/A7K2owMMJJp+R5YyZP3pSvN1ETHuHyQCA8c0qfhbE="  # and whoever has this one's can open it for a home
URL = "https://plus.lammahlabs.com"  # the key service
MARK = b"HOMEPETPLUS2\n"
MOST = 40_000_000  # bytes of the package, and four times that unpacked. Homes up to 0.54.2 stop at 15 million
NAME = re.compile(r"(voice|season|pet|pic)/[a-z_]{1,30}\.(json|webp)")
PACK = re.compile(r"[a-z]{1,20}")
KEY = re.compile(r"[A-Z0-9-]{12,80}")
MOVES = "pic/engine_a.json"  # the movements. Another letter when the pages and the movements no longer fit each other


class NotPlus(ValueError):
    """This is not a Plus package, or it was damaged, or it is for another home."""


def tidy(key: str) -> str:
    """Take a key the way people paste it."""
    key = "".join(key.split()).upper()
    return key if KEY.fullmatch(key) else ""


def home(instance: str) -> str:
    """Give this home a number that tells nothing about it."""
    return hashlib.sha256(f"pet-plus:{instance}".encode()).hexdigest()[:32]


def lease(text: str, sign: str, mine: str, now: float, service: str = "") -> dict:
    """Check what the key service answered: signed by it, for this home, and not too old."""
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(service or SERVICE)).verify(base64.b64decode(sign), text.encode())
        out = json.loads(text)
        if out["home"] != mine or not now < out["until"] or not 0 < len(out["packs"]) < 100 or not all(_sound(p) for p in out["packs"]):
            raise NotPlus
        return {k: out[k] for k in ("home", "tail", "until", "what", "version")} | {"packs": [{k: p[k] for k in ("name", "sha", "url", "lock")} for p in out["packs"]]}
    except (InvalidSignature, KeyError, TypeError, ValueError, AttributeError) as err:
        raise NotPlus from err


def _sound(p: dict) -> bool:
    return bool(PACK.fullmatch(p["name"]) and re.fullmatch(r"[0-9a-f]{64}", p["sha"]) and p["url"].startswith(("https://", "http://127.0.0.1:")) and len(base64.b64decode(p["lock"])) == 32)


def unlock(data: bytes, pack: dict, maker: str = "") -> dict[str, bytes]:
    """Open the package. What is inside stays in memory and is never written down."""
    head = len(MARK) + 64
    if len(data) > MOST or not data.startswith(MARK) or hashlib.sha256(data).hexdigest() != pack["sha"]:
        raise NotPlus
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(maker or MAKER)).verify(data[len(MARK) : head], data[head:])
        body = AESGCM(base64.b64decode(pack["lock"])).decrypt(data[head : head + 12], data[head + 12 :], MARK)
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            if sum(i.file_size for i in z.infolist()) > 4 * MOST or not all(NAME.fullmatch(n) for n in z.namelist()):
                raise NotPlus
            return {n: z.read(n) for n in z.namelist()}
    except (InvalidSignature, InvalidTag, zipfile.BadZipFile, KeyError, TypeError, ValueError) as err:
        raise NotPlus from err


def moves(files: dict[str, bytes], plain: bool) -> bytes | None:
    """Give the movements of a package, packed the way a browser unpacks them, or plain for old ones."""
    try:
        out = base64.b64decode(json.loads(files[MOVES])["gz"])
        return gzip.decompress(out) if plain else out
    except (KeyError, TypeError, ValueError, OSError, EOFError):
        return None


def kept(folder: Path, name: str) -> bytes:
    """Read the locked package from last time."""
    try:
        return (folder / f"{name}.pack").read_bytes()
    except OSError:
        return b""


def keep(folder: Path, name: str, data: bytes) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    new = folder / f"{name}.pack.new"
    new.write_bytes(data)
    new.replace(folder / f"{name}.pack")
    for old in folder.iterdir():  # opened files that versions before 0.25 wrote here
        if old.is_dir() and re.fullmatch(r"[0-9a-f]{12}", old.name):
            shutil.rmtree(old, ignore_errors=True)


def tidy_up(folder: Path, needed: set[str]) -> None:
    """Take away the packages no key needs any more. Only what is ours."""
    for old in folder.glob("*.pack"):
        if old.stem not in needed:
            old.unlink(missing_ok=True)
    if not needed:
        with suppress(OSError):  # not there, or something else is in it
            folder.rmdir()


def clear(folder: Path) -> None:
    """Take all of them away."""
    tidy_up(folder, set())


def place(home_: str, pack: dict) -> str:
    """Name the address of the opened files. Another home has another one."""
    return hashlib.sha256((pack["sha"] + home_ + pack["lock"]).encode()).hexdigest()[:20]
