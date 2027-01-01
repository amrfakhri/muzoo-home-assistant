"""Listens to sentences of Home Assistant's own voice assistant: "Good night, Muzoo"."""

from __future__ import annotations

import asyncio
import logging
import re

from .words import LANGS

LOG = logging.getLogger(__name__)
# In the order of LANGS: what the assistant hears, without punctuation. (a|b) is one or the other, [a] may be missing.
ASKS = {
    "night": ("(good night|goodnight)", "gute nacht", "(تصبح على خير|تصبحين على خير|تصبحون على خير)", "buenas noches", "bonne nuit", "(welterusten|goedenacht|goede nacht|slaap lekker)", "(buonanotte|buona notte)", "dobranoc"),
    "morning": ("good morning", "guten morgen", "صباح الخير", "(buenos días|buenos dias|buen día)", "bonjour", "(goedemorgen|goede morgen)", "(buongiorno|buon giorno)", "dzień dobry"),
    "check": (
        "(is everything|everything) (okay|ok|all right|alright|fine)",
        "(ist alles|alles) (in ordnung|okay|ok|gut)",
        "[هل] كل (شيء|شي|شئ) (بخير|تمام|على ما يرام)",
        "(está todo|todo está|va todo|todo) (bien|en orden)",
        "(est-ce que tout|est ce que tout|tout) (va bien|est en ordre)",
        "(is alles|alles) (in orde|goed|oké|oke|ok)",
        "(è tutto|tutto|va tutto) (a posto|in ordine|bene|ok|okay)",
        "(czy wszystko|wszystko) [jest] (w porządku|dobrze|ok|okej)",
    ),
}
HOME = ("at home", "zu hause", "في البيت", "en casa", "à la maison", "thuis", "(a casa|in casa)", "w domu")
PET = ("[my] friend", "mein freund", "رفيقي", "amigo", "mon ami", "vriend", "amico", "przyjacielu")  # for a name the assistant does not understand
ONCE = ("[my] pet", "haustier", "صغيري", "mascota", "petit compagnon", "huisdier", "cucciolo", "pupilu")  # what it was before 0.56: who learned it can go on saying it
O = {"ar": "[يا] "}  # what stands before a name


def plain(name: str) -> str:
    """Take from a name what a sentence cannot hold."""
    return " ".join(re.sub(r"[^\w\s'’-]|_", " ", name).split())


def sentences(lang: str, name: str) -> dict[str, list[str]]:
    """List what people can say, with the name first or last."""
    at = LANGS.index(lang) if lang in LANGS else 0
    called = O.get(lang, "") + "(" + "|".join(n for n in (plain(name), PET[at], ONCE[at]) if n) + ")"
    out = {what: [f"{ask[at]} {called}", f"{called} {ask[at]}"] for what, ask in ASKS.items()}
    check = ASKS["check"][at]
    out["check"] += [f"{check} {HOME[at]}", f"{check} {HOME[at]} {called}", f"{called} {check} {HOME[at]}"]
    return out


class Voice:
    """Joins the sentences with the pet, as long as there is somebody to answer."""

    def __init__(self, muzoo) -> None:
        self.muzoo = muzoo
        self.heard = None  # what the assistant listens for now
        self._stops: list = []
        self._closed = False
        self._one = asyncio.Lock()  # one change after the other

    def want(self) -> tuple | None:
        s = self.muzoo.settings
        ready = self.muzoo.ready and self.muzoo.plus and s["done"] and s["hear"] and "conversation" in self.muzoo.hass.config.components
        return (s["lang"], self.muzoo.name()) if ready and not self._closed else None

    def look(self) -> None:
        """Listen for the right sentences after a change of the name, the language or Plus."""
        if self.want() != self.heard:
            self.muzoo.hass.async_create_task(self._change(), "Pet: sentences")

    async def _change(self) -> None:
        async with self._one:
            await self._listen()

    async def _listen(self) -> None:
        from homeassistant.helpers.trigger import async_initialize_triggers, async_validate_trigger_config

        if (want := self.want()) == self.heard:
            return
        self.heard = want
        self._stop()
        for what, say in sentences(*want).items() if want else ():
            try:
                config = await async_validate_trigger_config(self.muzoo.hass, [{"platform": "conversation", "command": say}])
                stop = await async_initialize_triggers(self.muzoo.hass, config, self._answer(what), "muzoo", self.muzoo.name(), LOG.log)
            except Exception as err:  # noqa: BLE001 - a strange name must not stop the pet
                LOG.warning("The voice assistant cannot listen for me: %s", err)
                continue
            if stop:
                self._stops.append(stop)
        if self._closed:  # meanwhile
            self._stop()

    def _answer(self, what: str):
        async def answer(_variables, context=None):
            from homeassistant.helpers.script import ScriptRunResult

            text = await self.muzoo.ask(what, context, spoken=True)
            return ScriptRunResult(text or None, None, {})

        return answer

    def _stop(self) -> None:
        for stop in self._stops:
            stop()
        self._stops = []

    def stop(self) -> None:
        self._closed, self.heard = True, None
        self._stop()
