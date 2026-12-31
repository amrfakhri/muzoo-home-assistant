"""Good night, good morning, and whether everything is okay. No Home Assistant in here."""

from __future__ import annotations

from datetime import datetime, timedelta
import re

from .discover import AWAY, Item, Thing, cell, lamps, low, watched
from .settings import quiet

DO = {"light": ("light", "turn_off"), "switch": ("switch", "turn_off"), "lock": ("lock", "lock"), "cover": ("cover", "close_cover")}  # nothing here opens, unlocks or switches on
AT_WORK = {"light": {"on"}, "switch": {"on"}, "lock": {"unlocked", "unlocking", "open", "opening", "jammed"}, "cover": {"open", "opening"}}
CHECKED = ("door", "smoke", "leak", "battery", "stuck", "warm", "air", "room")
# switches that are a setting of something, not a plug
SETTING = re.compile(r"child ?lock|do not disturb|shuffle|repeat|crossfade|autoplay|bluetooth|privacy|patrol|\bmut(e|ed)\b|microphone|beep|alarm|\bmode\b|screen|display|indicator|status led|detection|record|notification|schedule|\bauto\b|power sav|kindersicherung|nicht stören|zufall|wiederhol|privat|stumm|mikrofon|bildschirm|anzeige|modus|erkennung|aufnahme|zeitplan|قفل الأطفال|عدم الإزعاج|خصوصية|كتم|ميكروفون|شاشة|وضع|bloqueo (infantil|para niños)|no molestar|aleatori|repetir|privacidad|silenci|micrófono|alarma|\bmodo\b|pantalla|indicador|detecci|grabaci|notificaci|horario|(verrouillage|sécurité) enfant|ne pas déranger|aléatoire|répét|confidentialité|muet|sourdine|\bmicro\b|écran|indicateur|détection|enregistrement|programmation|kinderslot|niet storen|willekeurig|herhal|dempen|microfoon|\bscherm\b|melding|detectie|opname|tijdschema|(blocco|sicurezza) bambini|non disturbare|casuale|\bripet|microfono|allarme|modalità|schermo|indicatore|rilevament|registrazion|notific|programmazion|blokada (rodzic|dziec|przed)|nie przeszkadza|losow|powtarz|prywatno|wycisz|\btryb\b|ekran|wskaźnik|wykrywani|nagrywani|powiadomie|harmonogram", re.I)
STRIP = re.compile(r"power switch|gradient|toggle", re.I)  # of a light that is in the list already
STAYS = re.compile(r"router|modem|internet|wi-?fi|wlan|server|\bnas\b|\bhub\b|bridge|gateway|home ?assistant|raspberry|fridge|freezer|refrigerator|kühl|gefrier|aquarium|pump|heizung|boiler|medical|راوتر|مودم|إنترنت|ثلاجة|فريزر|مجمد|routeur|servidor|serveur|pasarela|passerelle|nevera|frigo|congelador|congélateur|réfrig|acuario|\bbomba\b|calefac|caldera|\bpompe\b|chauffage|chaudière|koelkast|vriezer|verwarming|cv.?ketel|\bpomp(a|en|y)?\b|pomp\b|congelatore|acquario|riscaldament|caldaia|lodówk|zamrażar|akwarium|ogrzewan|\bkocioł|\bpiec\b", re.I)
OTHER = {"media_player", "climate", "camera", "vacuum", "lawn_mower", "humidifier", "fan", "water_heater", "lock", "cover", "alarm_control_panel", "assist_satellite", "device_tracker"}  # its switches are settings
SHORT, LONG = timedelta(hours=3), timedelta(hours=12)


def offers(things: list[Thing]) -> list[Thing]:
    """List what could be switched off, locked or closed at bedtime."""
    lights = {t.key for t in lamps(things)}
    fits = {"light": lambda t: t.key in lights, "switch": lambda t: not t.aside, "lock": lambda t: t.can == "lock", "cover": lambda t: t.can == "close"}
    return sorted((t for t in things if t.domain in DO and not (t.hidden or t.many or t.copy) and fits[t.domain](t)), key=lambda t: t.name.lower())


def plugs(things: list[Thing]) -> set[str]:
    """List the switches that are most likely a plug or a light, and may go off at night. The others are still there, but further down."""
    busy = {t.device for t in things if t.domain in OTHER and t.device}
    strips = {t.device for t in things if t.domain == "light" and t.device}
    lights = {t.name for t in things if t.domain == "light" and not t.copy}  # the same thing, shown as a light already
    return {t.key for t in things if t.domain == "switch" and not (t.service or t.name in lights or SETTING.search(t.name) or STAYS.search(f"{t.device_name} {t.name}")) and (t.cls == "outlet" or not (t.device in busy or (t.device in strips and STRIP.search(t.name))))}


def picked(t: Thing, settings: dict) -> bool:
    """Tell whether people want this one. Lights all go off, except the ones they leave out."""
    return bool(settings["bed"].get(t.key, t.domain == "light" and settings["bedLights"]))


def public(things: list[Thing], settings: dict) -> list[dict]:
    first = plugs(things)
    return [{"id": t.key, "n": settings["name"].get(t.key, t.name), "r": t.area, "d": t.domain} | ({"o": 1} if t.domain == "switch" and t.key not in first else {}) for t in offers(things)][:1000]


def todo(things: list[Thing], settings: dict) -> dict[str, list[str]]:
    """Give what has to be done now: for each kind the entities."""
    out: dict[str, list[str]] = {}
    for t in offers(things):
        if picked(t, settings) and t.state in AT_WORK[t.domain]:
            out.setdefault(t.domain, []).append(t.eid)
    return out


def left(things: list[Thing], items: list[Item], settings: dict) -> list[str]:
    """Name what is still on, open or unlocked although it should not be."""
    by = {t.key: t for t in things}
    out = {t.key: t for t in offers(things) if picked(t, settings) and t.state in AT_WORK[t.domain]}
    for item in items:
        if item.k == "door" and watched(item, settings):
            out |= {k: by[k] for k in item.keys if k in by and by[k].state in ("on", "open", "unlocked", "unlocking", "opening")}
    return [settings["name"].get(k, t.name) for k, t in out.items()]


def check(things: list[Thing], items: list[Item], settings: dict, bad: set[str]) -> tuple[list[str], int]:
    """Give what needs somebody, the worst first, and how many devices were looked at. `bad`: too warm or stale."""
    by, found, seen = {t.key: t for t in things}, [], set()
    for item in sorted((i for i in items if i.k in CHECKED and watched(i, settings)), key=lambda i: CHECKED.index(i.k) if i.k not in ("smoke", "leak") else -1):
        if not item.keys:  # it is gone, but people want it
            found.append(item.n)
        for key in item.keys:
            t = by.get(key)
            if not t:
                continue
            seen.add(key)
            name = settings["name"].get(key, item.n if not item.members else t.name)
            if t.state == "unavailable" and item.k not in ("battery", "room"):  # a sleeping phone is no trouble
                found.append(name)
            elif t.state in AWAY:
                continue
            elif item.k == "battery":
                found += [cell(t)] if low(t) else []
            elif item.k in ("warm", "air", "room"):
                found += [name] if key in bad else []
            elif t.state in ("on", "open", "opening", "unlocked", "unlocking", "error", "jammed"):
                found.append(name)
    return list(dict.fromkeys(found)), len(seen)


def uneasy(things: list[Thing], items: list[Item], settings: dict, since: dict[str, float], now: float) -> bool:
    """Tell whether something is wet, burning or stuck, or open for longer than people allow."""
    by = {t.key: t for t in things}
    for item in items:
        if item.k not in ("smoke", "leak", "stuck", "door") or not watched(item, settings):
            continue
        for key in item.keys:
            t = by.get(key)
            if t and t.state in ("on", "open", "unlocked", "error", "jammed") and (item.k != "door" or now - since.get(key, now) >= 60 * settings["wait"].get(item.id, 5)):
                return True
    return False


def until(settings: dict, now: datetime) -> datetime:
    """Give the next time quiet hours end, also for people who do not use them."""
    hour, minute = map(int, settings["to"].split(":"))
    end = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return end if end > now else end + timedelta(days=1)


def sleep(settings: dict, now: datetime) -> None:
    """Sleep until the quiet hours end. Who goes to bed in the morning gets eight hours."""
    end = until(settings, now)
    if not SHORT <= end - now <= LONG:
        end = now + timedelta(hours=8)
    settings["nap"] = {"on": 1, "until": end.timestamp()}


def wake(settings: dict, now: datetime) -> None:
    """Somebody is up. If that is before the end of the quiet hours, the pet is up too."""
    settings["nap"] = None
    if not settings["hush"] and quiet(settings, now.strftime("%H:%M")):
        settings["nap"] = {"on": 0, "until": until(settings, now).timestamp()}


def over(settings: dict, now: float) -> bool:
    """Forget a night that has passed."""
    if settings["nap"] and now >= settings["nap"]["until"]:
        settings["nap"] = None
        return True
    return False


def nap(value) -> dict | None:
    """Read what was saved."""
    if isinstance(value, dict) and value.get("on") in (0, 1) and isinstance(value.get("until"), int | float):
        return {"on": value["on"], "until": value["until"]}
    return None


def asks(items: list[Item], settings: dict, clock: str) -> list[str]:
    """List what people can ask for on a screen now."""
    if settings["hush"]:
        return []
    if quiet(settings, clock):
        return ["morning"] if settings["bye"] or settings["nap"] else []  # whoever sleeps can be woken
    out = ["night"] if settings["bye"] else []
    return out + (["check"] if any(i.k in CHECKED and watched(i, settings) for i in items) else [])
