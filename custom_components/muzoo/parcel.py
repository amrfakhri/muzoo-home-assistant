"""For homes that got the pet file by file, by the buttons of the start page. Beside the code then lies parcel.json: every file with its size and fingerprint.

Every other home has no parcel.json: its app or the Marketplace takes care of updates."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).parent
LIST = "parcel.json"
MARK = b"MUZOO-LIST-1\n"  # so that a signature for a list fits nothing else
MOST = 12_000_000  # no single file is larger


class Broken(Exception):
    """What came is not what was promised."""


def read(text: str) -> dict:
    """Look a list over before anything is done with it."""
    try:
        new = json.loads(text)
        ok = re.fullmatch(r"\d+\.\d+\.\d+", new["version"]) and all(re.fullmatch(r"[\w@.-]+(/[\w@.-]+)*", n) and ".." not in n and 0 <= size <= MOST and re.fullmatch(r"[0-9a-f]{64}", mark) for n, (size, mark) in new["files"].items()) and {"manifest.json", "__init__.py"} <= set(new["files"])
    except (ValueError, KeyError, TypeError, AttributeError) as err:
        raise Broken("list") from err
    if not ok:
        raise Broken("list")
    return new


def body(new: dict) -> bytes:
    """Give what is signed: the version and every file with its size and fingerprint."""
    return MARK + json.dumps({k: new[k] for k in ("version", "files")}, sort_keys=True, separators=(",", ":")).encode()


def signed(text: str, maker: str) -> dict:
    """Look a list over that came over the internet. Only whoever has the other half of the key can make one, and it lies on no server."""
    from cryptography.exceptions import InvalidSignature  # noqa: PLC0415  comes with Home Assistant
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey  # noqa: PLC0415

    new = read(text)
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(maker)).verify(base64.b64decode(json.loads(text)["sign"], validate=True), body(new))
    except (InvalidSignature, KeyError, TypeError, ValueError) as err:
        raise Broken("signature") from err
    return new


def newer(a: str, b: str) -> bool:
    return [int(n) for n in a.split(".")] > [int(n) for n in b.split(".")]


def here() -> dict | None:
    """Give the list of this home, or nothing."""
    try:
        return read((HERE / LIST).read_text())
    except (OSError, Broken):
        return None


def missing() -> list[str]:
    """Name what did not arrive."""
    def bad(name: str, size: int) -> bool:
        try:
            return (HERE / name).stat().st_size != size
        except OSError:
            return True

    return [n for n, (size, _) in (here() or {"files": {}})["files"].items() if bad(n, size)]


def right(data: bytes, want: list) -> bool:
    return len(data) == want[0] and hashlib.sha256(data).hexdigest() == want[1]


def old(new: dict) -> dict[str, bytes]:
    """Give the files that are the same in the new version, so they are not fetched again."""
    out = {}
    for name, want in new["files"].items():
        try:
            data = (HERE / name).read_bytes()
        except OSError:
            continue
        if right(data, want):
            out[name] = data
    return out


def beside(to: Path, what: str) -> Path:
    """Name a folder of ours outside custom_components, because Home Assistant takes everything in there for a part of itself."""
    return to.parent.parent / f".{to.name}-{what}"


def lay(new: dict, text: str, files: dict[str, bytes], to: Path = HERE) -> None:
    """Put the new version beside the old one, whole or not at all. Nothing that runs is touched."""
    if set(files) != set(new["files"]) or not all(right(files[n], w) for n, w in new["files"].items()):
        raise Broken("files")
    fresh = beside(to, "new")
    shutil.rmtree(fresh, ignore_errors=True)
    for name, data in files.items():
        (fresh / name).parent.mkdir(parents=True, exist_ok=True)
        (fresh / name).write_bytes(data)
    (fresh / LIST).write_text(text)  # last: without it the folder does not count


def waits(than: str, to: Path = HERE) -> str:
    """Name the version that lies beside this one and waits for a restart, or nothing."""
    fresh = beside(to, "new")
    try:
        new = read((fresh / LIST).read_text())
        whole = all((fresh / n).stat().st_size == size for n, (size, _) in new["files"].items())
    except (OSError, Broken):
        return ""
    return new["version"] if whole and newer(new["version"], than) else ""


def change(than: str, to: Path = HERE) -> bool:
    """Change the whole folder at once, or not at all. Done while Home Assistant goes down, so the old version runs whole until then."""
    if not waits(than, to):
        return False
    fresh, away = beside(to, "new"), beside(to, "old")
    shutil.rmtree(away, ignore_errors=True)
    to.rename(away)
    try:
        fresh.rename(to)
    except OSError:
        away.rename(to)
        raise
    shutil.rmtree(away, ignore_errors=True)
    return True


def forget(to: Path = HERE) -> None:
    """Take a version away that still waits."""
    shutil.rmtree(beside(to, "new"), ignore_errors=True)
