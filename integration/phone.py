"""Builds the messages for phones. No Home Assistant in here."""

from __future__ import annotations

from .const import DOMAIN
from .discover import Thing

ACTION = DOMAIN.upper() + "_"  # what a button of ours is called
LIVES = 60 * 60  # so long a button in a message works
LOUD = ("smoke", "leak")  # these may ring on a silent phone
MORE = ("timer", "days", "chores", "doses")  # not found at home, but the phone can hear of them too


def system(name: str) -> str:
    """Tell which kind of phone it is, empty when it does not say."""
    name = (name or "").lower()
    return "ios" if name in ("ios", "ipados") else "android" if name.startswith("android") else ""


def kind(data: dict) -> str:
    """Say what somebody holds in their hand, so they find the right one in the list."""
    on, model = data.get("os_name") or "", data.get("model") or ""
    if system(on) == "ios":
        return "iPad" if "ipad" in (on + model).lower() else "iPhone"
    if system(on) == "android":
        return f"Android, {model}"[:40] if model else "Android"
    return "Mac" if on.lower() == "macos" else ""


def eye(things: list[Thing], key: str) -> str:
    """Find the camera that looks at the same door: a part of the same device, or the only one in that room."""
    here = next((t for t in things if t.key == key), None)
    if not here:
        return ""
    all_ = [t for t in things if t.domain == "camera" and not t.hidden and t.state != "unavailable"]
    near = [t for t in all_ if here.device and t.device == here.device] or [t for t in all_ if here.area and t.area == here.area]
    return near[0].eid if near and len({t.device or t.key for t in near}) == 1 else ""


def gone(about: str) -> dict:
    """Take a message away again: nobody should give the medicine twice."""
    return {"message": "clear_notification", "data": {"tag": tag(about)}}


def tag(about: str) -> str:
    return f"{DOMAIN}-{about}"[:60]


def message(title: str, head: str, detail: str, about: str, kind: str = "", *, urgent: bool = False, loud: bool = False, camera: str = "", buttons: tuple = (), on: str = "") -> dict:
    """One message. A newer one about the same thing takes the place of the old one."""
    to = f"/?more-info-entity-id={camera}" if camera else f"/{DOMAIN}"
    data: dict = {"tag": tag(about), "group": DOMAIN, "url": to, "clickAction": to}
    if urgent or kind in ("camera", "guard", "doses"):  # at once, also when the phone sleeps
        data |= {"ttl": 0, "priority": "high", "push": {"interruption-level": "time-sensitive"}}
    if urgent and loud and kind in LOUD:
        if on != "android":
            data["push"] = {"interruption-level": "critical", "sound": {"name": "default", "critical": 1, "volume": 1.0}}
        if on != "ios":
            data["channel"] = "alarm_stream"
    if camera:
        if on != "ios":
            data["image"] = f"/api/camera_proxy/{camera}"
        if on != "android":
            data["entity_id"] = camera
    if buttons:  # one that moves something at home wants the phone unlocked
        data["actions"] = [{"action": ACTION + name, "title": label} | ({"authenticationRequired": True} if safe else {}) for name, label, safe in buttons[:3]]
    return {"title": title, "message": f"{head}\n{detail}" if detail else head, "data": data}
