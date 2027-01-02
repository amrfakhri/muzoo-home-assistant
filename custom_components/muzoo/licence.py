"""Asks the key service whether the keys belong to this home, once a day. It sends a key and a number for this home, nothing else."""

from __future__ import annotations

import asyncio
from datetime import datetime
import hashlib
import logging
from pathlib import Path
import time
from types import SimpleNamespace

from aiohttp import ClientError, ClientTimeout, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.helpers import instance_id
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from . import photo, plus
from .const import DOMAIN, FILES

LOG = logging.getLogger(__name__)
DAY, HOUR = 86400, 3600
KEPT = DOMAIN + "_keys"
MANY = 40  # keys in one home
ASK = 5  # seconds between two looks for a new key
WORRY = 3 * DAY  # so long without an answer before people are told
NO = {"moved", "taken", "blocked", "unknown", "locked", "tried"}  # clear answers. Everything else is only trouble on the way


class Refused(Exception):
    """The key service said no, or could not be reached."""


class Key:
    """One key of this home, and the packages it opens."""

    def __init__(self, all_: Licence, kept: dict) -> None:
        self.all, self.hass = all_, all_.hass
        self.kept = kept  # key, token, lease, sign, and when it was last checked
        self.allowed: dict = {}  # the checked answer
        self.packs: dict[str, dict[str, bytes]] = {}  # address: its files
        self.trouble = kept.get("trouble", "")  # why it went off
        self.again = 0.0  # when to ask next
        self.size, self.came = 0, 0  # of all packages together: how large they are, and how much is done

    @property
    def on(self) -> bool:
        return bool(self.packs) and time.time() < self.allowed.get("until", 0)

    @property
    def id(self) -> str:
        """Name it on the settings page, without showing it."""
        return hashlib.sha256(self.kept.get("key", "").encode()).hexdigest()[:12]

    def places(self) -> dict[str, dict[str, bytes]]:
        """Say where the opened files are."""
        return self.packs if self.on else {}

    def about(self) -> dict:
        out = {"id": self.id, "trouble": self.trouble, "tail": self.kept.get("key", "")[-4:]}
        if self.on:
            out |= {"what": self.allowed["what"], "version": self.allowed["version"]}
            if time.time() - self.kept.get("seen", 0) > WORRY:
                out["until"] = datetime.fromtimestamp(self.allowed["until"]).date().isoformat()
        return out

    def _address(self, pack: dict) -> str:
        return f"{FILES}/plus/{plus.place(self.all.home, pack)}/"

    async def load(self) -> None:
        if not self.kept.get("lease"):
            return
        try:
            self.allowed = plus.lease(self.kept["lease"], self.kept["sign"], self.all.home, time.time())
            self.packs = {self._address(p): await self.hass.async_add_executor_job(lambda p=p: plus.unlock(plus.kept(self.all.folder, p["name"]), p)) for p in self.allowed["packs"]}
        except (plus.NotPlus, KeyError):  # too old, from another home, or a package is gone: only the service can help
            self.allowed, self.packs, self.trouble = {}, {}, "late"

    async def _ask(self, what: str, **more) -> dict:
        try:
            async with asyncio.timeout(25):
                async with async_get_clientsession(self.hass).post(f"{plus.URL}/{what}", json={"key": self.kept.get("key"), "home": self.all.home, "most": plus.MOST} | more, allow_redirects=False) as r:
                    out = await r.json(content_type=None) if r.content_length is None or r.content_length < 60_000 else {}
        except (ClientError, TimeoutError, ValueError) as err:
            raise Refused("away") from err
        if r.status != 200 or not isinstance(out, dict):
            why = out.get("error") if isinstance(out, dict) else ""
            raise Refused(why if why in NO else "away")
        return out

    async def _take(self, got: dict) -> None:
        """Open the packages with a new answer. Fetches only what is not here yet."""
        allowed = plus.lease(got.get("lease", ""), got.get("sign", ""), self.all.home, time.time())
        self.kept |= {"token": got["token"], "seen": time.time()}  # the old token is used up, whatever happens next
        self.again = time.time() + DAY
        run, folder = self.hass.async_add_executor_job, self.all.folder
        try:
            packs = {}
            self.size, self.came = sum(p.get("size") or 0 for p in allowed["packs"]), 0
            for p in allowed["packs"]:
                files = self.packs.get(at := self._address(p))
                if files is None:
                    try:
                        files = await run(plus.unlock, await run(plus.kept, folder, p["name"]), p)
                    except plus.NotPlus:
                        data = await self._fetch(p["url"])
                        files = await run(plus.unlock, data, p)
                        await run(plus.keep, folder, p["name"], data)
                packs[at] = files
                self.came += p.get("size") or 0
            self.allowed, self.packs, self.trouble = allowed, packs, ""
            self.kept |= {"lease": got["lease"], "sign": got["sign"], "trouble": ""}
        except (Refused, plus.NotPlus, OSError):
            self.again = time.time() + HOUR
            raise

    async def _fetch(self, url: str) -> bytes:
        try:
            # as long as something arrives it goes on, also on a slow line. Half a minute of silence is an end
            async with async_get_clientsession(self.hass).get(url, timeout=ClientTimeout(total=900, sock_connect=20, sock_read=30)) as r:
                if r.status != 200:
                    raise Refused("away")
                out = bytearray()
                async for part in r.content.iter_chunked(65536):
                    out += part
                    if len(out) > plus.MOST:
                        raise Refused("away")
                    # Plus comes in several packages. Somebody who waits sees one way, that never goes back
                    if self.all.far is not None and (size := self.size or r.content_length):
                        self.all.far = max(self.all.far, min(99, 100 * (self.came + len(out)) // size))
                return bytes(out)
        except (ClientError, TimeoutError) as err:
            raise Refused("away") from err

    async def activate(self) -> None:
        await self._take(await self._ask("activate"))

    async def check(self) -> None:
        """Ask whether the key is still ours."""
        try:
            await self._take(await self._ask("check", token=self.kept["token"]))
        except Refused as err:
            if str(err) in NO:
                self.off(str(err))
        except (plus.NotPlus, OSError, KeyError) as err:
            LOG.warning("A key could not be renewed, I will try again: %s", type(err).__name__)

    async def release(self) -> bool:
        try:
            await self._ask("release", token=self.kept.get("token"))
        except Refused as err:
            return str(err) in NO
        return True

    def off(self, why: str) -> None:
        self.trouble = why
        if why != "late":  # then it goes on asking
            self.kept = {"key": self.kept.get("key", ""), "trouble": why}
        self.allowed, self.packs = {}, {}


class Licence:
    """The keys of this home: Plus, extra pets, or everything."""

    def __init__(self, muzoo, folder: str) -> None:
        self.muzoo, self.hass = muzoo, muzoo.hass
        self.folder = Path(self.hass.config.path(folder))
        self.store = Store(self.hass, 1, DOMAIN + ".plus", private=True)
        self.keys: list[Key] = []
        self.trial: Key | None = None  # the seven free days, while they run
        self.over = 0.0  # when they ended here
        self.home = ""
        self.one = asyncio.Lock()
        self.ticket, self.until, self.sold = "", 0.0, ""  # a payment we wait for: its number, until when, and how it ended
        self.shop, self.asked = False, 0.0  # is Plus on sale, and when to ask again
        self.loaded = self.gone = False
        self.far: int | None = None  # how much of a package has arrived, in percent. None: nothing is being fetched for somebody
        self.starting: asyncio.Task | None = None  # the free days, while they are being fetched

    @classmethod
    def of(cls, muzoo, folder: str) -> Licence:
        """Give the one of this home. It outlives a reload: a payment we wait for goes on, and nobody else writes down the keys meanwhile."""
        mine = muzoo.hass.data.get(KEPT)
        if mine is None:
            mine = muzoo.hass.data[KEPT] = cls(muzoo, folder)
        mine.muzoo = muzoo
        return mine

    async def buying(self, ticket: str) -> dict:
        """Wait for the key of a payment somebody just started. The same number again: tell how it goes. None: stop waiting."""
        if ticket != self.ticket:
            self.ticket, self.until, self.sold = ticket, time.time() + HOUR, ""
            if ticket:
                self.hass.async_create_background_task(self._fetch_key(ticket), "Pet: new key")
        return {"wait": bool(self.ticket and not self.sold), "sold": self.sold}

    async def selling(self) -> bool:
        """Is the shop open? Asked when somebody opens the Plus page, once an hour at most. Nothing about this home is sent."""
        if time.time() > self.asked:
            try:
                async with asyncio.timeout(8), async_get_clientsession(self.hass).get(f"{plus.URL}/shop", allow_redirects=False) as r:
                    out = await r.json(content_type=None) if r.status == 200 else {}
                self.shop, self.asked = isinstance(out, dict) and out.get("open") is True, time.time() + HOUR
            except (ClientError, TimeoutError, ValueError):
                self.asked = time.time() + 60  # keep what we knew
        return self.shop

    async def _fetch_key(self, ticket: str) -> None:
        """Ask the key service until the payment is through. The number is known to us and the buyer only."""
        while self.ticket == ticket and time.time() < self.until:
            await asyncio.sleep(ASK)
            try:
                async with asyncio.timeout(20), async_get_clientsession(self.hass).post(f"{plus.URL}/order", json={"ticket": ticket}, allow_redirects=False) as r:
                    out = await r.json(content_type=None) if r.status == 200 else {}
            except (ClientError, TimeoutError, ValueError):
                continue
            if self.ticket != ticket:
                return
            if isinstance(out, dict) and isinstance(key := out.get("key"), str) and key:
                why = await self.use(key)
                if why == "away" and not any(k.kept.get("key") == plus.tidy(key) for k in self.keys):
                    continue  # paid, but the line broke before the key was on: once more. A key that is kept is looked after by tick
                self.sold = why or "ok"
                return
        if self.ticket == ticket:
            self.sold = "late"

    def _all(self) -> list[Key]:
        return [*self.keys, *([self.trial] if self.trial else [])]

    def places(self) -> dict[str, dict[str, bytes]]:
        return {at: files for k in self._all() for at, files in k.places().items()}

    @property
    def at(self) -> str:
        """Where the voices and outfits are, empty without Plus."""
        return next((at for at, files in self.places().items() if "voice/en.json" in files), "")

    @property
    def moves(self) -> str:
        """Where the movements of Plus and the other pets are, empty while no package has them."""
        return next((at for at, files in self.places().items() if plus.MOVES in files), "")

    @property
    def own(self) -> dict[str, str]:
        """Which pets were opened, and where they are."""
        return {n[4:-5]: at for at, files in self.places().items() for n in files if n.startswith("pet/") and n.endswith(".json")}

    def about(self) -> list[dict]:
        """What the Plus page tells."""
        return [k.about() for k in self.keys]

    def free_days(self) -> dict:
        """Tell about the seven free days: they can begin, they run until a day, or they ended on one."""
        day = lambda at: datetime.fromtimestamp(at).date().isoformat()  # noqa: E731
        if any(k.on and k.allowed["what"] in ("plus", "all") for k in self.keys):
            return {}
        if self.trial and self.trial.on:
            return {"until": day(self.trial.allowed["until"])}
        if self.over:
            return {"over": day(self.over), "days": int((time.time() - self.over) // DAY)}
        return {"can": True} | ({"far": self.far or 0} if self.starting and not self.starting.done() else {})

    async def begin(self) -> str:
        """Start the seven free days. Gives nothing, or what is wrong. It goes on when the page is closed, and a second press waits for the first."""
        if not self.starting or self.starting.done():
            self.starting = self.hass.async_create_background_task(self._begin(), "Pet: first free days")
        return await asyncio.shield(self.starting)

    async def _begin(self) -> str:
        self.far = 0
        try:
            return await self._start()
        finally:
            self.far = None

    async def _start(self) -> str:
        async with self.one:
            if self.gone:
                return "away"
            if self.trial and self.trial.on:
                return ""
            new, why = Key(self, {}), ""
            try:
                await new._take(await new._ask("try"))
                self.trial, self.over = new, 0.0
            except (Refused, plus.NotPlus, OSError, KeyError) as err:
                why = str(err) if isinstance(err, Refused) else "away"
                if why == "tried":  # by this home, before it was installed again
                    self.over = self.over or time.time() - 30 * DAY
            await self._save()
        self.muzoo.plus_changed()
        return why

    async def load(self) -> None:
        if self.loaded:  # after a reload: what is in memory is newer than what was written down
            return
        self.home = plus.home(await instance_id.async_get(self.hass))
        kept = await self.store.async_load() or {}
        self.keys, self.over = [Key(self, k) for k in kept.get("keys", [])], kept.get("over", 0.0)
        for key in self.keys:
            await key.load()
        if kept.get("trial"):
            self.trial = Key(self, kept["trial"])
            await self.trial.load()
            if not self.trial.on:
                self._ended()
        self.loaded = True

    def _ended(self) -> None:
        """The free days are over. What was set up stays, for a key."""
        self.trial, self.over = None, time.time()

    async def _save(self) -> None:
        if self.keys or self.trial or self.over:
            await self.store.async_save({"keys": [k.kept for k in self.keys], "trial": self.trial.kept if self.trial else None, "over": self.over})
        else:
            await self.store.async_remove()
        if not any(k.kept.get("token") and not k.allowed for k in self.keys):  # one that is only late still needs its own
            await self.hass.async_add_executor_job(plus.tidy_up, self.folder, {p["name"] for k in self._all() if k.allowed for p in k.allowed["packs"]})

    def tick(self) -> None:
        """Look whether it is time to ask."""
        now, late = time.time(), [k for k in self.keys if k.allowed and time.time() >= k.allowed["until"]]
        for k in late:
            k.off("late")
        ended = self.trial and not self.trial.on
        if ended:
            self._ended()
            self.hass.async_create_background_task(self._tidy(), "Pet: free days")
        if late or ended:
            self.muzoo.plus_changed()
        if not self.one.locked() and (due := [k for k in self.keys if k.kept.get("token") and now >= k.again]):
            for k in due:
                k.again = now + HOUR
            self.hass.async_create_background_task(self.check(due), "Pet: Plus")
        if not self.one.locked() and self.trial and now >= self.trial.again:  # the free days get a newer package too
            self.trial.again = now + HOUR
            self.hass.async_create_background_task(self.renew(), "Pet: newer free days")

    async def _tidy(self) -> None:
        async with self.one:
            if not self.gone:
                await self._save()

    async def renew(self) -> None:
        """Ask for the free days again. They end on the same day, but what they open may be newer."""
        async with self.one:
            if self.gone or not (self.trial and self.trial.on):
                return
            before = self.trial.allowed["version"]
            try:
                await self.trial._take(await self.trial._ask("try"))
            except (Refused, plus.NotPlus, OSError, KeyError):
                return  # what is here stays until its day
            await self._save()
            new = self.trial.allowed["version"] != before
        if new:
            self.muzoo.plus_changed()

    async def check(self, due: list[Key]) -> None:
        async with self.one:
            for k in due:
                if k in self.keys and k.kept.get("token"):
                    await k.check()
                    await self._save()
        self.muzoo.plus_changed()

    async def use(self, text: str) -> str:
        """Switch a key on here. Gives nothing, or what is wrong."""
        if not (text := plus.tidy(text)):
            return "unknown"
        self.far = 0
        try:
            return await self._use(text)
        finally:
            self.far = None

    async def _use(self, text: str) -> str:
        async with self.one:
            if self.gone:  # the pet was taken away meanwhile. The key was not used up
                return "away"
            old = next((k for k in self.keys if k.kept.get("key") == text), None)
            if not old and len(self.keys) >= MANY:
                return "away"
            key = Key(self, {"key": text})
            if old:
                key.packs = old.packs
            why = ""
            try:
                await key.activate()
            except (Refused, plus.NotPlus, OSError, KeyError) as err:
                why = str(err) if isinstance(err, Refused) else "away"
            if key.kept.get("token"):  # otherwise nothing was used up, so nothing changes
                if why:
                    key.packs = {}
                self.keys = [k for k in self.keys if k is not old and (k.on or k.kept.get("token"))] + [key]  # one that went off for good makes room
                await self._save()
        self.muzoo.plus_changed()
        return why

    async def free(self, which: str = "") -> str:
        """Give one key back, or all, so another home can have them."""
        why = ""
        async with self.one:
            for k in [k for k in self.keys if which in ("", k.id)]:
                if await k.release():
                    self.keys.remove(k)
                else:
                    why = "away"
            await self._save()
        self.muzoo.plus_changed()
        return why


async def forget(hass, folder: str) -> None:
    """Give the keys back and leave nothing behind."""
    if live := hass.data.pop(KEPT, None):  # it may still wait for a payment, or be writing
        live.ticket = ""
        async with live.one:
            live.gone, live.keys, live.trial = True, [], None
    old = Licence(SimpleNamespace(hass=hass, plus_changed=lambda: None), folder)
    old.home = plus.home(await instance_id.async_get(hass))
    old.keys = [Key(old, k) for k in (await old.store.async_load() or {}).get("keys", [])]
    for k in old.keys:
        if k.kept.get("token"):
            await k.release()
    await old.store.async_remove()
    await hass.async_add_executor_job(plus.clear, old.folder)


class PlusFiles(HomeAssistantView):
    """Gives the opened files to the screens of this home, from memory."""

    url = FILES + "/plus/{place}/{name:.+}"
    name = "muzoo:plus"
    requires_auth = False  # pictures carry no sign-in. The address is only known to signed-in screens

    async def get(self, request, place: str, name: str):
        muzoo = request.app["hass"].data.get(DOMAIN)
        licence = muzoo and muzoo.licence
        if licence and name == photo.NAME and licence.at == f"{FILES}/plus/{place}/" and muzoo.photo:
            return web.Response(body=muzoo.photo, content_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})
        if licence and name in ("engine.bin", "engine.wasm"):
            files = licence.places().get(f"{FILES}/plus/{place}/", {})
            data = await request.app["hass"].async_add_executor_job(plus.moves, files, name == "engine.wasm")
            if data is None:
                return web.Response(status=404)
            return web.Response(body=data, content_type="application/octet-stream", headers={"Cache-Control": "private, max-age=86400"})
        if not licence or (data := licence.places().get(f"{FILES}/plus/{place}/", {}).get(name)) is None:
            return web.Response(status=404)
        kind = {"json": "application/json", "webp": "image/webp", "png": "image/png"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
        return web.Response(body=data, content_type=kind, headers={"Cache-Control": "private, max-age=86400"})
