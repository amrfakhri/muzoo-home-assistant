"""The parcels a family waits for: read from a to-do list, or from a parcel tracker they already have. No Home Assistant in here.

A tracking number never leaves this file. What was seen is remembered by a mark that cannot be turned back into it."""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timedelta, timezone

MOST = 30  # so many a screen shows
KEPT = 300  # and so many are remembered
AGAIN = 15 * 60  # a tracker is asked this often
FRESH = 36 * 60 * 60  # what arrived stays on the page for so long
STATES = ("ordered", "shipped", "out", "pickup", "done", "problem", "cancelled")
FIRST = {"out": 0, "pickup": 1, "problem": 2, "shipped": 3, "ordered": 4, "done": 5}  # on the page
WEIGHT = {"problem": 0, "done": 1, "out": 2, "pickup": 3, "shipped": 4}  # when several things happened, this one is said
CLIP = {"shipped": "sent", "out": "coming", "pickup": "sent", "done": "parcel", "problem": "mishap"}
HEAD = {"shipped": "It’s on its way!", "out": "Out for delivery!", "pickup": "Ready to be picked up!", "done": "Your order is here!", "problem": "Trouble with an order!"}
CAPTION = {"sent": "Yay! Your order is on its way!", "coming": "Ooh! Your order comes today!", "parcel": "Your order is here! Open it, open it!", "mishap": "Oh no… something is wrong with your order."}
NAMES = {"ordered": "Ordered", "shipped": "On its way", "out": "Out for delivery", "pickup": "Ready to be picked up", "done": "Delivered", "problem": "Problem"}

# trackers people may have in Home Assistant already
TRACKERS = {"seventeentrack": "17TRACK", "parcelapp": "Parcel", "aftership": "AfterShip", "postnl": "PostNL", "mail_and_packages": "Mail and Packages"}
PARCELAPP = {0: "done", 1: "problem", 2: "shipped", 3: "pickup", 4: "out", 5: "ordered", 6: "problem", 7: "problem", 8: "ordered"}
MAIL = re.compile(r"_Mail (.+?) (Delivered|Delivering|Exception)(?:_|$)")

# the lines somebody writes under an entry of a list, in the languages of the pet
LINES = {
    "state": "status|state|stand|zustand|الحالة|estado|statut|état|stato|stan",
    "shop": "shop|store|seller|merchant|laden|händler|المتجر|tienda|magasin|boutique|winkel|negozio|sklep",
    "what": "item|items|product|artikel|produkt|المنتج|artículo|producto|article|produit|articolo|prodotto",
    "by": "courier|carrier|by|bote|versand|paketdienst|شركة الشحن|الناقل|transportista|mensajero|transporteur|livreur|bezorger|vervoerder|corriere|kurier|przewoźnik",
    "track": "tracking|tracking number|track|sendungsnummer|رقم التتبع|seguimiento|suivi|numéro de suivi|trackingcode|tracciamento|numer przesyłki",
    "number": "order|order number|number|bestellnummer|رقم الطلب|pedido|commande|bestelnummer|ordine|zamówienie",
    "step": "step|last step|location|schritt|الخطوة|paso|étape|stap|fase|etap",
    "at": "updated|update",
}
LINE = {word: key for key, words in LINES.items() for word in words.split("|")}

# what a status says, the bad news first: "not delivered" is no delivery
SAYS = [
    ("shipped", r"(?:will|to) be delivered"),
    ("problem", r"undeliver|not delivered|could not be deliver|unsuccess|fail|exception|problem|alert|expired|return|refus|reject|damag|\blost\b|frozen|nicht zugestellt|fehlgeschlagen|مشكلة|تعذر|فشل|problema|fallid|probl[eè]me|échou|échec|mislukt|fallit|nieudan"),
    ("cancelled", r"cancel|storniert|ملغ|إلغاء|anulad|annul|geannuleerd|anulowan"),
    ("pickup", r"pick(?:ed)?[ _-]?up by (?:the )?(?:recipient|you)|ready (?:to be |for )?(?:pick|collect)|available for ?pickup|availableforpickup|to be picked up|awaiting collection|abholbereit|zur abholung|جاهز للاستلام|listo para recoger|à retirer|prêt au retrait|klaar om op te halen|pronto per il ritiro|do odbioru"),
    ("out", r"out[ _-]?for[ _-]?deliver|outfordelivery|delivering|with (?:the )?courier|arriving today|in zustellung|zustellung heute|خرج للتوصيل|مع المندوب|en reparto|en cours de livraison|wordt bezorgd|in consegna|w doręczeniu"),
    ("done", r"deliver(?:ed|y completed)|completed|zugestellt|geliefert|تم التوصيل|تم التسليم|entregad|livré|bezorgd|geleverd|consegnat|dostarczon|doręczon"),
    ("shipped", r"in[ _-]?transit|shipped|dispatched|\bsent\b|on (?:its|the) way|picked up|enroute|en route|unterwegs|versandt|verschickt|تم الشحن|في الطريق|enviad|en camino|expédi|en chemin|verzonden|onderweg|spedit|in viaggio|wysłan|w drodze"),
]
SAYS = [(k, re.compile(v, re.IGNORECASE)) for k, v in SAYS]


def state(text: object) -> str:
    """Tell which of the few states these words mean. What nobody knows is only ordered."""
    text = str(text or "").strip()
    return text if text in STATES else next((k for k, v in SAYS if v.search(text)), "ordered")


def mark(*what: object) -> str:
    """Name an order, so that it is known again, without telling what it is."""
    return hashlib.sha256("|".join(str(w) for w in what).encode()).hexdigest()[:16]


def tidy(value: object, most: int, *hide: str) -> str:
    """One short line, without numbers that belong to a parcel."""
    text = " ".join(str(value or "").split())
    for number in hide:
        if len(number) > 3:
            text = re.sub(re.escape(number), "", text, flags=re.IGNORECASE)
    text = re.sub(r"\b\d{3,}(?: \d{3,}){2,}\b", "", text)  # any long number, whoever wrote it there
    text = " ".join(w for w in text.split() if sum(c.isdigit() for c in w) < 7 or re.match(r"\d{4}-\d\d-\d\d", w))
    text = re.sub(r"\(\W*\)", "", text)
    return re.sub(r"\s+([,.;:)])", r"\1", " ".join(text.split())).strip(" ·,;:-–(#")[:most].strip()


def _day(value: object) -> str:
    """Give a day as 2026-12-29, or nothing."""
    text = str(value or "").strip()[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return ""


def _moment(value: object) -> float:
    """Give a moment in seconds, or 0."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    try:
        at = datetime.fromisoformat(str(value or "").strip())
    except ValueError:
        return 0
    return (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).timestamp()


def _order(id_: str, st: str, **more) -> dict:
    return {"id": id_, "s": st, "shop": "", "what": "", "by": "", "step": "", "due": "", "at": 0} | {k: v for k, v in more.items() if v}


# ---- where orders come from


def lists(things: list) -> list:
    """List the to-do lists. They are only read here, so any will do."""
    return sorted((t for t in things if t.domain == "todo" and not (t.hidden or t.copy)), key=lambda t: t.name.lower())


def offers(things: list) -> list[dict]:
    """List everything orders can be read from: the trackers first, each with its sensors."""
    found: dict[str, dict] = {}
    for t in things:
        if t.made in TRACKERS and t.domain == "sensor" and not t.copy:
            one = found.setdefault(f"{t.made}|{t.entry}", {"id": f"{t.made}|{t.entry}", "n": TRACKERS[t.made], "r": "", "kind": t.made, "entry": t.entry, "eids": []})
            one["eids"].append(t.eid)
    out = sorted(found.values(), key=lambda o: o["id"])
    return out + [{"id": t.key, "n": t.name, "r": t.area, "kind": "todo", "entry": "", "eids": [t.eid]} for t in lists(things)]


def picked(things: list, settings: dict) -> list[dict]:
    return [o for o in offers(things) if settings["orders"].get(o["id"])]


def likely(source: dict) -> bool:
    """Tell whether this is probably meant for orders, so that it can come first."""
    return source["kind"] != "todo" or bool(re.search(r"order|parcel|deliver|package|bestell|paket|liefer|طلب|شحن|توصيل|pedido|paquet|envío|commande|colis|livraison|pakket|ordin|pacc|consegn|zamówi|paczk|przesył", source["n"], re.IGNORECASE))


# ---- reading


def from_list(items: object) -> dict[str, dict]:
    """Read a to-do list. Under an entry there may be lines such as "Status: shipped"."""
    out = {}
    for i in items if isinstance(items, list) else []:
        name = " ".join(str(i.get("summary") or "").split())
        if not name:
            continue
        has = {}
        for line in str(i.get("description") or "").splitlines():
            word, colon, value = line.partition(":")
            if colon and value.strip() and (key := LINE.get(word.strip().lower())):
                has.setdefault(key, value.strip())
        hide = (has.get("track", ""), has.get("number", ""))
        shop = tidy(has.get("shop"), 40, *hide)
        what = tidy(has.get("what"), 80, *hide)
        if not shop and not what:
            what = tidy(name, 80, *hide)  # only a name: nobody knows whether it gives away a present
        st = state(has.get("state"))
        if i.get("status") == "completed" and st != "cancelled":
            st = "done"
        id_ = mark("todo", i.get("uid") or name)
        out[id_] = _order(id_, st, shop=shop, what=what, by=tidy(has.get("by"), 40, *hide), step=tidy(has.get("step"), 80, *hide), due=_day(i.get("due")), at=_moment(has.get("at")))
    return out


def from_17track(packages: object) -> dict[str, dict]:
    out = {}
    for p in packages if isinstance(packages, list) else []:
        number = str(p.get("tracking_number") or "")
        if not number:
            continue
        id_, name = mark("17", number), str(p.get("friendly_name") or "")
        out[id_] = _order(id_, state(p.get("status")), what=tidy(name, 80, number) if name != number else "", step=tidy(p.get("info_text") or p.get("location"), 80, number), at=_moment(p.get("timestamp")))
    return out


def from_aftership(trackings: object) -> dict[str, dict]:
    out = {}
    for p in trackings if isinstance(trackings, list) else []:
        number = str(p.get("tracking_number") or "")
        if not number:
            continue
        id_, name = mark("after", number), str(p.get("name") or "")
        out[id_] = _order(id_, state(p.get("status")), what=tidy(name, 80, number) if name != number else "", by=tidy(str(p.get("slug") or "").replace("-", " ").title(), 40), due=_day(p.get("expected_delivery")), at=_moment(p.get("last_update")))
    return out


def from_parcelapp(attributes: dict) -> dict[str, dict]:
    """Read all deliveries where that sensor is switched on, or else the newest one."""
    out = {}
    all_ = attributes.get("deliveries")
    for p in all_ if isinstance(all_, list) else [attributes | {"description": attributes.get("full_description"), "carrier_code": attributes.get("carrier")}]:
        number = str(p.get("tracking_number") or "")
        if not number or number.lower() == "none":
            continue
        code = p.get("status_code")
        try:
            st = PARCELAPP.get(int(code), "ordered") if code is not None else state(p.get("status"))
        except (TypeError, ValueError):
            st = state(p.get("status"))
        if code is None and "pickup by the recipient" in str(p.get("status")):
            st = "pickup"
        events = p.get("events")
        last = events[0] if isinstance(events, list) and events and isinstance(events[0], dict) else {}
        id_ = mark("parcel", number)
        out[id_] = _order(id_, st, what=tidy(p.get("description"), 80, number), by=tidy(p.get("carrier_code"), 40).upper(), step=tidy(last.get("event") or p.get("event"), 80, number), due=_day(p.get("date_expected")), at=_moment(last.get("date") or p.get("event_date")))
    return out


def from_postnl(attributes: dict) -> dict[str, dict]:
    out = {}
    for group, st in (("enroute", "shipped"), ("delivered", "done")):
        all_ = attributes.get(group)
        for p in all_ if isinstance(all_, list) else []:
            if not isinstance(p, dict) or not (number := str(p.get("key") or p.get("barcode") or p.get("url") or "")):
                continue
            id_ = mark("postnl", number)
            said = state(p.get("status_message"))
            out[id_] = _order(id_, said if st == "shipped" and said in ("out", "pickup", "problem") else st, what=tidy(p.get("name"), 80, number), by="PostNL", due=_day(p.get("planned_date") or p.get("expected_datetime")), at=_moment(p.get("delivery_date")))
    return out


def from_mail(counts: list[tuple[str, object]]) -> dict[str, dict]:
    """Read what only counts: so many parcels of a carrier today. The next one that is counted is a new one."""
    out = {}
    for unique, value in counts:
        if not (m := MAIL.search(unique)):
            continue
        try:
            many = min(20, int(float(str(value))))
        except ValueError:
            continue
        if m[1] in ("USPS Mail", "Packages"):
            continue
        for n in range(many):
            id_ = mark("mail", m[1], m[2], n)
            out[id_] = _order(id_, {"Delivered": "done", "Delivering": "out", "Exception": "problem"}[m[2]], by=m[1])
    return out


# ---- what is new


def news(seen: dict[str, str] | None, now: dict[str, dict]) -> list[dict]:
    """Give the orders with something to tell. The first look at a list tells nothing."""
    if seen is None:
        return []
    return [o for id_, o in now.items() if o["s"] in WEIGHT and o["s"] != seen.get(id_) and not _back(seen.get(id_), o["s"])]


def _back(old: str | None, new: str) -> bool:
    """Couriers sometimes write an older step again. That is no news."""
    return old in ("done", "cancelled") or new == "shipped" and old in ("out", "pickup", "problem")


def remember(seen: dict[str, str] | None, now: dict[str, dict], counts: bool = False) -> dict[str, str]:
    """Give what is known from now on. An order that is missing for a while is not new when it comes back, only where things are counted."""
    old = {} if counts or seen is None else {k: v for k, v in seen.items() if k not in now}
    new = {k: seen[k] if seen and k in seen and _back(seen[k], o["s"]) else o["s"] for k, o in now.items()}
    return dict([*old.items(), *new.items()][-KEPT:])


def clean(value: object) -> dict[str, dict[str, str]]:
    """Read what was saved."""
    if not isinstance(value, dict):
        return {}
    return {str(k): {str(i): s for i, s in v.items() if s in STATES} for k, v in value.items() if isinstance(v, dict)}


def name(order: dict, whole: bool, other: str) -> str:
    """Say which order it is. What is inside stays a secret unless people chose otherwise, for it may be a present."""
    if whole and order["what"]:
        return f"{order['shop']} · {order['what']}" if order["shop"] and order["shop"].lower() not in order["what"].lower() else order["what"]
    return order["shop"] or order["by"] or other


def first(orders: list[dict]) -> list[dict]:
    return sorted(orders, key=lambda o: WEIGHT[o["s"]])


def board(sources: dict[str, dict[str, dict]], now: float) -> list[dict]:
    """Give the page: what is coming, what comes first on top, and what has just arrived."""
    all_ = {o["id"]: o for orders in sources.values() for o in orders.values()}.values()
    mine = [o for o in all_ if o["s"] in FIRST and (o["s"] != "done" or 0 <= now - o["at"] < FRESH)]
    return sorted(mine, key=lambda o: (FIRST[o["s"]], o["due"] or "9", -o["at"]))


def due(order: dict, today: date) -> str:
    """Tell when it should come: today, tomorrow, a day, or nothing. What should have come already is not promised again."""
    if order["s"] in ("done", "problem", "out") or not order["due"]:
        return ""
    day = date.fromisoformat(order["due"])
    return "" if day < today else "today" if day == today else "tomorrow" if day == today + timedelta(days=1) else order["due"]
