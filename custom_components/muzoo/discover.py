"""Finds what Muzoo can watch. It asks what a thing does, never who made it. No Home Assistant in here."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .words import say

DOORS = {"door", "garage_door", "opening", "window"}
COVERS = {"door", "garage", "gate", "window"}
DANGER = {"smoke", "gas", "carbon_monoxide"}
COLD = re.compile(r"fridge|freezer|refrigerator|kühl(?!ung|mittel|wasser|kreis|körper|turm|er\b)|gefrier(?!punkt)|ثلاجة|فريزر|مجمد|nevera|frigo|congelador|congélateur|réfrig|koelkast|vriezer|diepvries|congelatore|lodówk|zamrażar", re.I)
FROZEN = re.compile(r"freezer|gefrier(?!punkt)|فريزر|مجمد|congelador|congélateur|vriezer|diepvries|congelatore|zamrażar", re.I)
NOT_COLD = re.compile(r"target|set ?point|ambient|outside|soll|ziel|objetivo|consigna|ambiente|exterior|consigne|cible|ambiant|extérieur|\bdoel|buiten|omgeving|ingesteld|obiettivo|impostat|estern|docelow|zadan|zewnętrz|otoczeni", re.I)  # numbers people set, or the air around it
WET = re.compile(r"\bleak|\bflood(?! ?(light|lamp|cam))|\bwater (sensor|detector|alarm)|wassermelder|wasserleck|تسرب|\bfugas?\b(?! de gas)|\bfuites?\b(?! de gaz)|inundaci|inondation|(sensor|detector) de agua|(capteur|détecteur) d.eau|waterlek|lekkage|lek(sensor|detect|melder)|water(sensor|melder)|\bperdit[ae]\b(?! di gas)|allagament|(sensore|rilevatore) d.acqua|\bwyciek(?!u? gazu)|zalani|czujnik wody", re.I)
RAINY = re.compile(r"\brain|\bregen(?!er)|niederschlag|مطر|أمطار|lluvia|pluie|pluvi|neerslag|pioggi|precipitazion|deszcz|\bopad", re.I)  # a sensor out in the rain is no leak
PANE = re.compile(r"window|skylight|fenster|نافذة|شباك|ventana|fen[êe]tre|velux|raam\b|\bramen\b|finestr|lucernari|\bokn[oa]|\bokien|świetlik", re.I)
DOORWAY = re.compile(r"door(?!bell)|\bgate\b|garage|tür(?!klingel)|\btor\b|باب|بوابة|puerta(?! de enlace)|portón|\bporte\b(?!-(?!fen))|portail|garaje|deur(?!bel)|\bpoort\b|\bporta\b(?! (usb|di rete|ethernet))|portone|portafinestra|cancello|drzwi|\bbram[aęy]\b|garaż|furtk", re.I)
BLIND = re.compile(r"blind|shade|curtain|awning|shutter|roll(o|lad)|jalousie|vorhang|markise|plissee|ستار|persiana|cortina|toldo|\bvolets?\b|rideau|store (banne|vénitien|enrouleur)|gordijn|rolluik|jaloezie|zonwering|zonnescherm|luxaflex|\btend[ae]\b|tapparell|persiane|venezian|rolet|żaluzj|zasłon|firan|markiz", re.I)
VISITOR = re.compile(r"(visitor|doorbell|besucher|klingel|زائر|جرس( الباب)?|visitante|timbre|visiteur|sonnette|bezoeker|deurbel|visitatore|campanello|citofono|gość|dzwonek( do drzwi)?|domofon)$", re.I)
WASHER = re.compile(r"wash|dryer|laundry|wasch|trockner|spül|غسال|غسّال|مجفف|نشاف|lavadora|secadora|lavavajillas|lavaplatos|lave-?(linge|vaisselle)|s[èe]che-?linge|machine à laver|wasmachine|wasdroger|droogkast|vaatwas|lavatrice|asciugatrice|lavastoviglie|pralk|suszark|zmywark|pranie", re.I)
DONE = {"finish", "finished", "program_ended", "end", "complete", "completed", "done"}  # how washing machines say it
CHARGE = re.compile(r"(battery( level)?|akku(stand)?|batterie(stand)?|بطارية|bater[íi]a|pila|pile|batterij(niveau)?|accu(niveau)?|batteria|baterii|akumulator)$", re.I)
UNSURE = {None, "", "motion", "occupancy", "problem"}  # what some water sensors call themselves
DISPLAY = re.compile(r"\b(screen|display|bildschirm)$|شاشة$|\b(pantalla|écran|(beeld)?scherm|schermo|ekran)$", re.I)
GROUPS = {"batteries", "people", "rain", "left", "guard", "silent", "rooms"}
MOVES = {"motion", "occupancy", "presence", "moving"}
OUTSIDE = re.compile(r"outdoor|outside|garden|terrace|balcony|patio|außen|draußen|garten|terrasse|balkon|خارج|حديقة|شرفة|بلكون|exterior|jard[íi]n|terraza|balc[óo]n|extérieur|jardin|buiten|\btuin|estern|giardino|terrazz|zewnętrz|ogr[óo]d|taras", re.I)
MACHINE = re.compile(r"\bcpu\b|\bgpu\b|processor|prozessor|\bchip\b|\bdisk|battery|akku|\bnas\b|boiler|heat ?pump|solar|inverter|printer|oven|backofen|kessel|\bwater|wasser|aquarium|\bpool", re.I)
AWAY = {"unavailable", "unknown", "", None}
# for alerts people make themselves: the states worth choosing from
WORDS = {
    "light": [("on", "turns on"), ("off", "turns off")],
    "switch": [("on", "turns on"), ("off", "turns off")],
    "fan": [("on", "turns on"), ("off", "turns off")],
    "input_boolean": [("on", "turns on"), ("off", "turns off")],
    "binary_sensor": [("on", "turns on"), ("off", "turns off")],
    "vacuum": [("error", "is stuck"), ("docked", "is back at its base"), ("cleaning", "starts cleaning")],
    "lawn_mower": [("error", "is stuck"), ("docked", "is back at its base"), ("mowing", "starts mowing")],
    "cover": [("open", "opens"), ("closed", "closes")],
    "lock": [("unlocked", "is unlocked"), ("locked", "is locked")],
    "media_player": [("playing", "starts playing"), ("off", "turns off")],
    "timer": [("idle", "is finished")],
    "person": [("home", "comes home"), ("not_home", "leaves home")],
}


@dataclass
class Thing:
    """One entity, in plain terms."""

    key: str  # stays the same when the entity is renamed
    eid: str
    name: str
    state: str | None = None
    cls: str | None = None
    unit: str | None = None
    area: str = ""
    device: str = ""  # which device it is a part of
    device_name: str = ""
    hidden: bool = False
    can: str = ""  # "lock" or "close": what it does when asked
    many: bool = False  # stands for several others
    aside: bool = False  # a detail of a device, not what it is for
    copy: bool = False  # sent here by another Home Assistant
    service: bool = False  # belongs to a program, not to a device
    says: tuple = ()  # all it can say, if that is a list
    phone: str = ""  # whose phone or computer, and which model: the same twice is one that was set up again
    born: float = 0
    made: str = ""  # the integration it comes from
    entry: str = ""  # and which account there
    unique: str = ""

    @property
    def domain(self) -> str:
        return self.eid.partition(".")[0]


@dataclass
class Item:
    """One line in the list people see."""

    id: str
    k: str
    n: str
    r: str
    on: bool
    ask: bool = False
    lost: bool = False
    d: str = ""
    lock: bool = False
    window: bool = False
    can: str = ""
    limit: float | None = None  # °C, more is too warm
    fahrenheit: bool = False
    where: dict[str, str] = field(default_factory=dict)  # of a group: what each one is called there
    new: bool = False
    keys: list[str] = field(default_factory=list)
    members: list[dict] = field(default_factory=list)  # of a group: each battery or person

    def public(self) -> dict:
        out = {"id": self.id, "k": self.k, "n": self.n, "r": self.r, "on": int(self.on)}
        for name in ("ask", "lost", "window", "lock", "new"):
            if getattr(self, name):
                out[name] = 1
        if self.can:
            out["can"] = self.can
        if self.limit is not None:
            out["limit"], out["frozen"], out["f"] = self.limit, int(self.limit < 0), int(self.fahrenheit)
        if self.k == "room":
            out["f"] = int(self.fahrenheit)
        if self.d:
            out["d"] = self.d
        if self.members:
            out["members"] = self.members
        return out


def ends(t: Thing) -> bool:
    """Tell whether this says by itself that the washing is done."""
    return t.domain == "sensor" and t.cls == "enum" and bool(DONE & set(t.says))


def pane(t: Thing) -> bool:
    """Tell a window from a door. Many contacts only say that they open, so their name has to do."""
    return t.cls == "window" or (t.cls == "opening" and bool(PANE.search(t.name)))


def vague(t: Thing) -> bool:
    """Tell whether nobody knows what this opens."""
    return t.cls == "opening" and not PANE.search(t.name) and not DOORWAY.search(t.name)


def kind(t: Thing) -> str | None:
    """Tell what an entity means to Muzoo."""
    d, c = t.domain, t.cls
    if d == "binary_sensor":
        if c == "opening" and t.aside:  # the cover of a camera
            return None
        if c in DOORS:
            return "door"
        if c == "moisture" and RAINY.search(t.name) and not WET.search(t.name):
            return None
        if c in (None, "", "occupancy") and t.device and not t.aside and VISITOR.search(t.name):
            return "camera"
        if c in UNSURE and t.device and not t.aside and WET.search(f"{t.device_name} {t.name}"):
            return "leak"
        if c in DANGER:
            return "smoke"
        return {"moisture": "leak", "battery": "battery"}.get(c)
    if d == "cover" and c == "window" and BLIND.search(t.name):
        return None
    if d == "lock" or (d == "cover" and c in COVERS):
        return "door"
    if d == "sensor":
        if t.unit == "%" and (c == "battery" or (not c and t.device and CHARGE.search(t.name))):
            return "battery"
        if ends(t) and WASHER.search(f"{t.device_name} {t.name} {t.eid}"):
            return "washer"
        if c == "power" and t.unit in ("W", "kW"):
            return "washer"
        if c == "carbon_dioxide" and t.unit == "ppm":
            return "air"
        if c == "temperature" and chills(t):
            return "warm"
    if d in ("vacuum", "lawn_mower"):
        return "stuck"
    if d == "event" and c == "doorbell":
        return "camera"
    if d == "person":
        return "welcome"
    return None


def chills(t: Thing) -> bool:
    """Tell whether this measures a fridge or a freezer."""
    name = f"{t.device_name} {t.name}"
    return bool(COLD.search(name)) and not NOT_COLD.search(name)


LIKELY = {  # what usually serves for each kind: classes, and words in a name for sensors without one
    "door": ({"door", "garage_door", "window", "opening", "lock"}, r"door|window|gate|garage|contact|entrance|tür|fenster|باب|شباك|نافذة|puerta(?! de enlace)|ventana|cerradura|\bporte\b|fen[êe]tre|portail|deur|raam\b|\bporta\b|finestr|serratura|cancello|drzwi|\bokn|zamek|\bbrama"),
    "smoke": ({"smoke", "gas", "carbon_monoxide", "heat", "safety"}, r"smoke|fire|gas|rauch|دخان|حريق|humo|fumée|incendi|gaz|rook|brand|fumo|\bdym"),
    "leak": ({"moisture"}, r"leak|water|flood|wasser|ماء|مياه|تسرب|\bagua\b|\bfuga|\beau\b|fuite|inond|inund|\blek|acqua|perdit|allag|\bwod[ay]\b|wyciek|zalan"),
    "camera": ({"motion", "occupancy", "presence", "doorbell"}, r"bell|motion|person|visitor|klingel|bewegung|جرس|حركة|timbre|movimiento|presencia|sonnette|mouvement|présence|beweging|deurbel|campanello|presenza|ruch|dzwonek|obecnoś"),
}
NEVER = {"battery", "battery_charging", "cold", "connectivity", "light", "plug", "power", "problem", "running", "tamper", "update"}


def likely(t: Thing) -> list[str]:
    """List what this probably is, so that the right ones come first."""
    if t.cls == "temperature":
        return ["warm"] if chills(t) else ["room"]
    if t.domain in ("lock", "cover", "event", "sensor", "vacuum", "lawn_mower"):
        return fits(t)
    return [k for k in fits(t) if (t.cls in LIKELY[k][0] if t.cls else re.search(LIKELY[k][1], t.name, re.I))]


def fits(t: Thing) -> list[str]:
    """List what this could be, if people say so."""
    d = t.domain
    if d == "binary_sensor":
        return [] if t.cls in NEVER else ["door", "smoke", "leak", "camera"]
    if d in ("lock", "cover"):
        return ["door"]
    if d == "event":
        return ["camera"]
    if d in ("vacuum", "lawn_mower"):
        return ["stuck"]
    if d == "sensor":
        if ends(t):
            return ["washer"]
        return {"W": ["washer"], "kW": ["washer"], "°C": ["warm", "room"], "°F": ["warm", "room"], "ppm": ["air"] if t.cls == "carbon_dioxide" else []}.get(t.unit, [])
    return []


def outside(t: Thing) -> bool:
    return bool(OUTSIDE.search(f"{t.device_name} {t.name} {t.area}"))


def rooms(things: list[Thing], again: set[str], settings: dict) -> list[Thing]:
    """List the thermometers of the rooms: those that measure the damp as well, or that people named. Not computers, ovens or the garden."""
    damp = {t.device for t in things if t.cls == "humidity" and t.device}
    seen, out = set(), []
    for t in sorted(things, key=lambda t: t.eid):
        told = settings["as"].get(t.key)
        if t.domain != "sensor" or t.unit not in ("°C", "°F") or (told and told != "room"):
            continue
        name = f"{t.device_name} {t.name}"
        if told == "room" or (t.cls == "temperature" and t.device in damp and t.device not in seen and t.key not in again and not (t.hidden or t.aside or t.service or outside(t) or NOT_COLD.search(name) or COLD.search(name) or MACHINE.search(name))):
            seen.add(t.device)
            out.append(t)
    return out


def twice(things: list[Thing]) -> set[str]:
    """List what is here a second time: copies from another home, and phones that were set up again."""
    phones = [t for t in things if t.phone and kind(t) == "battery"]
    newest: dict[tuple, Thing] = {}
    for t in phones:
        which = (t.phone, t.device_name)
        if which not in newest or (t.born, t.device) > (newest[which].born, newest[which].device):
            newest[which] = t
    out = {t.key for t in phones if t.device != newest[(t.phone, t.device_name)].device}
    own = any(t.domain == "person" and not t.copy and not t.hidden for t in things)
    for t in things:
        if t.copy and (own if t.domain == "person" else kind(t) == "battery" and any(f" {t.name}".endswith(f" {p.name}") for p in phones)):
            out.add(t.key)
    return out


def other(things: list[Thing]) -> set[str]:
    """List what looks like a part of the home and is not: doors and batteries of cars and machines."""
    has: dict[str, list[Thing]] = {}
    for t in things:
        if t.device:
            has.setdefault(t.device, []).append(t)
    out = set()
    for parts in has.values():
        gps = any(t.domain == "device_tracker" and t.cls == "gps" for t in parts) and not any(t.phone for t in parts)
        car = gps and any(t.domain in ("lock", "cover") or (t.domain == "binary_sensor" and t.cls in {*DOORS, "lock", "plug"}) for t in parts)
        robot = any(t.domain in ("vacuum", "lawn_mower") for t in parts)
        machine = any(ends(t) for t in parts)
        store = any(t.cls in ("power", "energy", "energy_storage") for t in parts)
        for t in parts:
            k = kind(t)
            if k == "door" and (car or (machine and not COLD.search(f"{t.device_name} {t.name}"))):
                out.add(t.key)
            if k == "battery" and (car or robot or (store and t.domain == "sensor" and not t.aside)):  # they charge themselves
                out.add(t.key)
    return out


def lamps(things: list[Thing]) -> list[Thing]:
    """List the lights people switch: no groups, no parts of a strip, no screens, no lamps of a camera."""
    cameras = {t.device for t in things if t.domain == "camera" and t.device}
    out = [t for t in things if t.domain == "light" and not (t.hidden or t.many or t.device in cameras or DISPLAY.search(t.name))]
    names = {(t.device, t.name) for t in out if t.device}
    return [t for t in out if not ((part := re.fullmatch(r"(.+?) (?:\S+ )?\d+", t.name)) and (t.device, part[1]) in names)]


def level(state) -> float | None:
    """Read a number, or nothing."""
    try:
        return float(state)
    except (TypeError, ValueError):
        return None


def low(t: Thing) -> bool:
    """Tell whether a battery is low."""
    if t.domain == "binary_sensor":
        return t.state == "on"
    n = level(t.state)
    return n is not None and n <= 20


def called(t: Thing) -> str:
    return t.device_name or t.name


def skies(things: list[Thing]) -> list[Thing]:
    """List the weather of this home, without the ones copied from another home."""
    return [t for t in sorted(things, key=lambda t: t.eid) if t.domain == "weather" and not (t.hidden or t.copy)]


def weather(things: list[Thing], settings: dict) -> Thing | None:
    """Give the weather people chose, or the first one. While the chosen one does not answer there is none, because another city would be wrong."""
    own = skies(things)
    mine = next((t for t in own if t.key == settings["skyFrom"]), None)
    return (mine if mine.state != "unavailable" else None) if mine else next((t for t in own if t.state != "unavailable"), None)


SPOKEN = re.compile(
    r"qur|koran|coran|kuran|sura[ht]?\b|adh?an\b|azan|ezan|athan|pray|prière|gebet|recit|rezit|tilaw|nasheed|dua\b|dhikr|zikr|ruqya|hadith|khutba|sermon|predigt|sheikh|shaykh|imam|makkah|mecca|madina|afasy|sudais|shuraim|shuraym|minshawi|husary|abdul ?bas[ie]t|ghamdi|muaiqly|ajmi|dosari|dussary|qatami|"
    r"mass\b|messe\b|worship|gospel|hymn|psalm|bible|bibel|torah|mantra|meditat|podcast|news|nachrichten|audiobook|hörbuch|cor[áa]n|\brez[oa]|oraci[óo]n|\bmisa\b|serm[óo]n|himno|salmo|evangeli|biblia|noticias|audiolibro|informativo|gebed|\bbidden\b|preek|kerkdienst|bijbel|nieuws|luisterboek|preghier|santo rosario|\bmessa\b|bibbia|vangelo|omelia|notizi|telegiornale|giornale radio|meditaz|modlitw|różaniec|\bmsz[aęy]\b|kazani|wiadomości|medytac|cantique|psaume|évangile|méditat|actualités|journal|livre audio|"
    r"قر[آا]ن|سور[ةه]|[أا]ذان|تلاو|تراتيل|ترتيل|الشيخ|دعاء|[أا]ذكار|رقية|حديث|خطبة|صلاة|الصلاة|الحرم|مكة|المدينة|العفاسي|السديس|المنشاوي|الحصري|عبد ?الباسط|الغامدي|المعيقلي|العجمي|الدوسري|[إا]نشاد|[أا]ناشيد|أخبار",
    re.I,
)


def musical(playing: list[dict]) -> bool:
    """Tell whether to dance: only to a song whose singer is known, and never while something holy or spoken plays anywhere."""
    songs = False
    for a in playing:
        if SPOKEN.search(" ".join(str(a.get(k) or "") for k in ("media_title", "media_artist", "media_album_name", "media_album_artist", "media_channel", "media_playlist", "media_content_id", "source", "app_name"))):
            return False
        songs = songs or bool(a.get("media_title") and a.get("media_artist") and a.get("media_content_type") == "music" and a.get("device_class") != "tv")
    return songs


FELT = {"lightning": "storm", "lightning-rainy": "storm", "hail": "storm", "snowy": "snow", "snowy-rainy": "snow", "rainy": "rain", "pouring": "rain", "windy": "wind", "windy-variant": "wind", "sunny": "sun"}


SEEN = FELT | {"cloudy": "cloud", "partlycloudy": "cloud", "fog": "cloud"}  # what an Echo Show paints. A clear night has nothing to show


PAINTED = SEEN | {"fog": "fog", "partlycloudy": "fair", "clear-night": "stars"}  # the other screens know more


def people(things: list[Thing], settings: dict) -> list[Thing]:
    """List whose coming home the pet notices: not those people left out, and nobody twice."""
    return [t for t in things if t.domain == "person" and not t.copy and not t.hidden and not settings["skip"].get(t.key)] if settings["greet"] else []


def comes(was: str | None, now: str | None) -> bool:
    """Tell whether somebody just came home. After a restart nobody did."""
    return now == "home" and was != "home" and was not in AWAY


def felt(state: str, warm, unit: str | None) -> str:
    """Tell what the pet feels of the weather: rain, snow, heat and so on, or nothing special."""
    kind = FELT.get(state, "")
    if kind in ("storm", "snow", "rain") or not isinstance(warm, int | float):
        return kind
    if unit and "F" in unit:
        warm = (warm - 32) / 1.8
    return "hot" if warm >= 32 else "cold" if warm <= 3 else kind


def find(things: list[Thing], settings: dict) -> list[Item]:
    """Make the list, with the useful ones already on."""
    lang = settings["lang"]
    groups: dict[str, list[Thing]] = {}
    again = twice(things) | other(things)
    wet = {t.device for t in things if t.cls == "moisture" and t.device}
    for t in things:
        told = settings["as"].get(t.key)
        k = told if told in fits(t) else None if t.hidden or t.key in again else kind(t)
        if k == "leak" and k != told and t.cls != "moisture" and t.device in wet:  # it has a real one
            k = None
        if not k and t.cls == "opening" and settings["on"].get(t.key):  # people wanted it
            k = "door"
        if k:
            groups.setdefault(k, []).append(t)
    out: list[Item] = []
    gone = settings["gone"]
    wet_ = {t.key for t in groups.get("leak", [])}
    plugs = {t.device for t in things if t.domain == "switch" and t.device}

    for k in ("door", "smoke", "leak", "camera", "washer", "stuck", "warm", "air"):
        part = groups.get(k, [])
        if k == "washer":  # what the machine says itself, else the power measured by a plug: not the solar panels or the whole house
            least: dict[str, int] = {}
            for t in part:
                if ends(t):  # some say it twice, the shorter list is the plainer one
                    least[t.device] = min(len(t.says), least.get(t.device, len(t.says)))
            part = [t for t in part if settings["as"].get(t.key) == "washer" or (len(t.says) == least[t.device] if ends(t) else t.device in plugs and t.device not in least)]
        per: dict[str, int] = {}
        for t in part:
            per[t.device] = per.get(t.device, 0) + 1
        for t in sorted(part, key=lambda t: (t.area, called(t))):
            single = t.device and per[t.device] == 1
            window, open_ = pane(t), vague(t)
            item = Item(t.key, k, called(t) if single and not open_ else t.name, t.area, k not in ("camera", "warm") and not window and not open_, lost=t.state == "unavailable",  # "unknown" only means that nothing was heard since the start
                        window=window, lock=t.domain == "lock", can=t.can if k == "door" else "", keys=[t.key])
            if k == "warm":
                item.limit = settings["limit"].get(t.key, -12 if FROZEN.search(f"{t.device_name} {t.name}") else 8)
                item.fahrenheit = t.unit == "°F"
            if k == "washer" and not ends(t):
                item.ask, item.on = True, False
                item.r = ", ".join(x for x in (t.area, say(lang, "smart plug")) if x)
            out.append(item)

    # one battery for a device, the number rather than the warning
    cells: dict[str, Thing] = {}
    for t in groups.get("battery", []):
        at = t.device or t.key
        if at not in cells or cells[at].domain == "binary_sensor":
            cells[at] = t
    if cells:
        parts = members(cells.values(), settings)
        cells = {at: t for at, t in cells.items() if not settings["skip"].get(t.key)}
        weak = [t for t in cells.values() if low(t)]
        out.append(Item("batteries", "battery", say(lang, "All batteries"), say(lang, "1 device, checked for you" if len(cells) == 1 else "{0} devices, checked for you", len(cells)), True, d=cell(weak[0]) if weak else "", keys=[t.key for t in cells.values()], members=parts))
    people = groups.get("welcome", [])
    if people:
        parts = members(people, settings)
        people = [t for t in people if not settings["skip"].get(t.key)]
        out.append(Item("people", "welcome", say(lang, "People at home"), say(lang, "1 person" if len(people) == 1 else "{0} people", len(people)), False, keys=[t.key for t in people], members=parts))

    # what belongs together: rain and windows, an empty home and what is still on
    sky = weather(things, settings)
    panes = [t for t in groups.get("door", []) if pane(t)]
    if sky and panes:
        parts = members(panes, settings)
        panes = [t for t in panes if not settings["skip"].get(t.key)]
        out.append(Item("rain", "raining", say(lang, "Windows and rain"), say(lang, "1 window" if len(panes) == 1 else "{0} windows", len(panes)), True, keys=[sky.key, *[t.key for t in panes]], members=parts))
    lights = lamps(things)
    mute = {i.id for i in out if i.k == "door" and not settings["on"].get(i.id, True)}  # a door somebody switched off starts switched off in the groups too
    if groups.get("welcome") and (groups.get("door") or lights):
        rest = [*groups.get("door", []), *lights]
        parts, rest = own_choice(rest, settings, "left", mute | {t.key for t in rest if settings["skip"].get(t.key)})
        out.append(Item("left", "left", say(lang, "When everyone leaves"), say(lang, "Doors, windows and lights"), False, keys=[*[t.key for t in groups["welcome"]], *[t.key for t in rest]], members=parts))

    warm = [t for t in rooms(things, again, settings) if not gone.get(t.key)]
    if warm:
        parts = members(warm, settings)
        warm = [t for t in warm if not settings["skip"].get(t.key)]
        out.append(Item("rooms", "room", say(lang, "Rooms"), say(lang, "Too cold or too hot"), True, fahrenheit=any(t.unit == "°F" for t in warm), keys=[t.key for t in warm], members=parts))

    # an empty home: whatever moves or opens there. Cameras see cars and cats, so they start switched off
    if groups.get("welcome"):
        eyes = {t.device for t in things if t.domain == "camera" and t.device}
        moves = [t for t in things if t.domain == "binary_sensor" and t.cls in MOVES and t.key not in wet_ and not (t.hidden or t.aside or t.phone or t.key in again)]
        rest = [*(t for t in groups.get("door", [])), *moves]
        off = {t.key for t in moves if t.device in eyes or outside(t)} | mute
        parts, use = own_choice(rest, settings, "guard", off)
        if parts:
            robots = [t for t in things if t.domain == "vacuum" and not t.hidden]
            out.append(Item("guard", "guard", say(lang, "While you are away"), say(lang, "Doors, windows and movement"), False, keys=[*[t.key for t in groups["welcome"]], *[t.key for t in use], *[t.key for t in robots]], members=parts))

    # what should answer at any time
    named = {i.id: i for i in out if i.k in ("smoke", "leak", "door", "camera", "warm")}
    alive = [t for t in things if (t.key in named or (t.domain == "camera" and not (t.hidden or t.copy))) and not gone.get(t.key)]
    parts, use = own_choice(alive, settings, "silent", {t.key for t in alive if t.key in named and not watched(named[t.key], settings)})
    if parts:
        out.append(Item("silent", "silent", say(lang, "Devices that stop answering"), say(lang, "Smoke detectors, locks, cameras and more"), True, keys=[t.key for t in use], members=parts, where={t.key: named[t.key].n for t in use if t.key in named}))

    here = {i.id for i in out}
    for key, was in settings["known"].items():  # it was here once, and people wanted it
        if key not in here and key not in GROUPS and settings["on"].get(key, was.get("on")):
            out.append(Item(key, was["k"], was["n"], was["r"], True, lost=True, keys=[]))
    for item in out:
        item.n = settings["name"].get(item.id, item.n)
    return [i for i in out if not gone.get(i.id)]


def members(things, settings: dict) -> list[dict]:
    out = [{"id": t.key, "n": settings["name"].get(t.key) or called(t), "r": t.area, "on": int(not settings["skip"].get(t.key)), "s": cell(t).removeprefix(called(t)).strip(", ") if t.domain == "sensor" else ""} for t in things]
    return sorted(out, key=lambda m: m["n"].lower())


def moves(things: list[Thing]) -> list[Thing]:
    """List the sensors that notice somebody in a room."""
    return sorted((t for t in things if t.domain == "binary_sensor" and t.cls in MOVES and not (t.hidden or t.aside or t.phone or OUTSIDE.search(f"{t.name} {t.area}"))), key=lambda t: t.name.lower())


def own_choice(things: list[Thing], settings: dict, group: str, off: set[str]) -> tuple[list[dict], list[Thing]]:
    """List the parts of a group with choices of its own: whoever leaves a door out here may still hear of it elsewhere."""
    out = lambda t: bool(settings["skip"].get(f"{group}:{t.key}", t.key in off))  # noqa: E731
    parts = [{"id": f"{group}:{t.key}", "n": settings["name"].get(t.key) or t.name, "r": t.area, "on": int(not out(t)), "s": ""} | ({"off": 1} if t.key in off else {}) for t in things]
    return sorted(parts, key=lambda m: m["n"].lower()), [t for t in things if not out(t)]


def removed(things: list[Thing], settings: dict) -> list[dict]:
    """List what people removed, so that it can come back."""
    names = {k: v["n"] for k, v in settings["known"].items()} | {t.key: called(t) for t in things}
    return [{"id": k, "n": settings["name"].get(k) or names[k]} for k, v in settings["gone"].items() if v and k in names]


def cell(t: Thing) -> str:
    n = level(t.state)
    return called(t) if n is None else f"{called(t)}, {n:.0f}%"


def watched(item: Item, settings: dict) -> bool:
    """Tell whether this one is on."""
    if item.ask and settings["kind"].get(item.id, "none") == "none":
        return False
    return bool(settings["on"].get(item.id, item.on))


def choices(things: list[Thing]) -> list[dict]:
    """List what people can make their own alerts from."""
    out = [{"id": t.key, "e": t.eid, "n": t.name, "r": t.area, "to": [["on", "opens"], ["off", "closes"]] if t.domain == "binary_sensor" and kind(t) == "door" else [list(w) for w in WORDS.get(t.domain, [])], "as": fits(t), "like": likely(t)} for t in things if not t.hidden and (t.domain in WORDS or fits(t))]
    return sorted(out, key=lambda c: c["n"].lower())[:1500]
