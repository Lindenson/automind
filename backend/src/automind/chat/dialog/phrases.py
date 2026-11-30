"""Fixed hub phrases in the supported chat languages (FR-001: replies follow the user's language).

Deterministic text (confirmations, fallbacks) is written in `locales/<lang>.yaml` (`messages`, spec 018 T314)
instead of by a model, so it is free, instant and testable; `t` reads it. Unknown languages fall back to English.
The word matchers below (`choose_for_me`, `go_ahead`, `GEARBOX_WORDS`) move to the extractors of T315.
"""

from __future__ import annotations

import re
from typing import Final

from automind.chat.domain.understanding.typed_answer import TypedAnswer, typed_answer
from automind.shared import messages
from automind.shared.messages import say

_ENERGY_INPUTS: Final = {  # the inputs domain/energy.py names when a cost cannot be computed → message keys
    "fuel consumption with an empty battery": "energy_input.fuel_empty_battery",
    "electric consumption (kWh/100 km)": "energy_input.electric_consumption",
    "electric range": "energy_input.electric_range",
    "fuel consumption": "energy_input.fuel_consumption",
}


def t(key: str, language: str | None, **kw: object) -> str:
    """The chat message `key` (`chat.<key>` in `locales/<lang>.yaml`) in `language`; see `messages.say`."""
    return say(f"chat.{key}", language, **kw)


def has(key: str) -> bool:
    """Whether `t` knows `key`."""
    return messages.has(f"chat.{key}")


def energy_input(name: str, language: str | None) -> str:
    """An input the energy cost lacks ("fuel consumption") in `language`; an unknown name as it is."""
    key = _ENERGY_INPUTS.get(name)
    return say(key, language) if key else name


def market_name(code: str | None, language: str | None) -> str:
    """A market code ("CN") as it follows "на рынке …" / "on sale in …" / "en el mercado de …" in `language`
    (owner 2026-11-06); an unknown code as it is."""
    key = f"market.{code}"
    return say(key, language) if code and messages.has(key) else str(code or "")


_CHOOSE = (
    "choose for me", "you choose", "any", "whatever", "doesn't matter", "dont care", "don't care",
    "любой", "любая", "любую", "любое", "выбери сам", "выбери ты", "на твой выбор", "на ваш выбор", "всё равно",
    "все равно", "неважно", "не важно", "cualquiera", "elige tú", "elige tu", "me da igual", "da igual",
)  # fmt: skip


# spec 007 F: a gearbox named in one word (a tapped chip or typed) answers the gearbox question by code
GEARBOX_WORDS: dict[str, str] = {
    "automatic": "automatic", "auto": "automatic", "automatic gearbox": "automatic", "автомат": "automatic",
    "автомат.": "automatic", "акпп": "automatic", "автоматическая": "automatic", "автоматическая коробка": "automatic",
    "робот": "automatic", "automático": "automatic", "automatico": "automatic", "cambio automático": "automatic",
    "manual": "manual", "manual gearbox": "manual", "механика": "manual", "мкпп": "manual", "ручка": "manual",
    "механическая": "manual", "механическая коробка": "manual", "cambio manual": "manual",
}  # fmt: skip


def choose_for_me(text: str | None) -> bool:
    """ "Any" / "choose for me": the hub takes the base version (spec 004 FR-029, US8 scenario 6)."""
    t = " ".join((text or "").lower().replace("!", " ").replace(".", " ").replace(",", " ").split())
    return bool(t) and len(t) <= 40 and any(t == c or t.startswith(c + " ") or t.endswith(" " + c) for c in _CHOOSE)


_GO = ("вперед", "вперёд", "давай", "продолжай", "дальше", "к сравнению", "сравнивай", "go ahead", "go on",
       "continue", "proceed", "adelante", "sigue", "continúa", "continua", "compara")  # fmt: skip


def go_ahead(text: str | None) -> bool:
    """ "Go ahead" / "вперёд к сравнению": a short reply that asks to move on (taken as "choose for me" by a
    pending identity question, chat 9b5c0b0c)."""
    t = " ".join((text or "").lower().replace("!", " ").replace(".", " ").replace(",", " ").split())
    return bool(t) and len(t) <= 40 and any(re.search(rf"(?<!\w){re.escape(g)}(?!\w)", t) for g in _GO)


def yes_or_no(text: str | None) -> str | None:
    """A typed answer to a confirmation: "yes", "no", or None — only a whole phrase of the lexicon counts, a reply
    with a yes/no word in it is not guessed (spec 018 T302, B1; `understanding.typed_answer`)."""
    answer = typed_answer(text)
    return answer.value if answer in (TypedAnswer.YES, TypedAnswer.NO) else None


def guess_language(texts: list[str]) -> str:
    """Language of the conversation from the user's own words (for button requests without text)."""
    t = " ".join(texts[-4:]).lower()
    if any("а" <= ch <= "я" or ch == "ё" for ch in t):
        return "ru"
    if any(ch in t for ch in "ñ¿¡áéíóú") or any(w in f" {t} " for w in (" el ", " los ", " coche", " qué ")):
        return "es"
    return "en"


def stable_language(detected: str | None, current: str, earlier: list[str]) -> str | None:
    """The conversation language with hysteresis (reviewer 2026-11-03): one message with an English model name
    or a quote must not switch a Russian chat. The language changes only when the new message is a sentence
    (4+ words) that is itself written in the detected language."""
    if not earlier or not detected:
        return detected
    prev = guess_language(earlier)
    if detected == prev:
        return detected
    words = len(current.split())
    if words >= 4 and (guess_language([current]) == detected or detected not in ("en", "ru", "es")):
        return detected
    return prev
