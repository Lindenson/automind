"""A typed answer to a yes/no question that may spend money (spec 018 T302, bug B1): yes or no only when the whole
reply is a phrase of the lexicon, never by a prefix or one word in a longer sentence. Pure.

`YES` / `NO`: the reply, normalised, is one phrase of the lexicon ("да", "давайте остановимся", "no problem, go on").
`NO` also when a contrast ends on an unmistakable stop ("ok but stop"): a "no" never spends money.
`UNCLEAR`: the reply has a yes/no word but is not one phrase ("да нет", "yes but cheaper", "si, pero para") — the
  caller asks once more with buttons, never guesses.
`OTHER`: no yes/no word at all ("данные устарели", "добавь X5") — a new message, not an answer.

The lexicon moves to `locales/<lang>.yaml` and this module to the `YesNo` extractor in F1 (T314, T315).
"""

from __future__ import annotations

import re
import unicodedata
from enum import StrEnum
from typing import Final


class TypedAnswer(StrEnum):
    """What a typed reply to a yes/no question about money says: yes, no, unclear (ask again) or other."""

    YES = "yes"
    NO = "no"
    UNCLEAR = "unclear"
    OTHER = "other"


YES_PHRASES: Final = frozenset({
    # ru
    "да", "ага", "угу", "ок", "окей", "хорошо", "ладно", "конечно", "давай", "давайте", "да давай", "да давайте",
    "да конечно", "конечно давай", "продолжай", "продолжайте", "продолжить", "дальше", "давай дальше", "поехали",
    "вперед", "запускай", "запускайте", "согласен", "согласна", "да продолжай", "да продолжайте", "да запускай",
    "ок давай", "ок продолжай", "нет проблем продолжай", "без проблем продолжай", "нет проблем давай",
    # en
    "yes", "yeah", "yep", "yup", "sure", "ok", "okay", "fine", "alright", "all right", "yes please", "go", "go on",
    "go ahead", "continue", "proceed", "keep going", "run it", "do it", "yes continue", "ok continue",
    "sure go ahead", "ok go ahead", "yes go ahead", "no problem go on", "no problem continue", "no problem go ahead",
    # es
    "si", "vale", "claro", "de acuerdo", "adelante", "sigue", "continua", "si por favor", "si sigue", "vale sigue",
    "si adelante", "claro que si", "dale", "venga", "perfecto", "hazlo", "sin problema sigue",
    "sin problema adelante", "sin problemas sigue", "si continua",
    # the limit's buttons typed out (phrases limit_continue)
    "continue research", "продолжить исследование", "seguir investigando",
})  # fmt: skip

NO_PHRASES: Final = frozenset({
    # ru
    "нет", "неа", "не", "не надо", "не нужно", "нет спасибо", "не сейчас", "стоп", "стой", "хватит", "достаточно",
    "отмена", "отменить", "отменяй", "останови", "остановись", "остановитесь", "давай остановимся",
    "давайте остановимся", "прекрати", "прекращай", "не продолжай", "не надо продолжать", "нет не надо", "нет стоп",
    "нет хватит", "отвечай", "ответь", "отвечай так", "нет дальше не надо",
    # en
    "no", "nope", "nah", "no thanks", "no thank you", "stop", "stop it", "please stop", "stop please", "cancel",
    "enough", "that's enough", "thats enough", "not now", "don't", "do not", "don't continue", "do not continue",
    "no stop", "no don't", "abort", "answer", "answer now", "no need", "nein",
    # es ("no" above)
    "no gracias", "no por favor", "para", "parar", "detente", "basta", "ya basta", "no sigas", "no continues",
    "cancela", "cancelar", "ahora no", "no hace falta", "suficiente", "es suficiente", "responde", "contesta",
    "no para", "no basta",
    # the limit's buttons typed out (phrases limit_stop)
    "answer with what you have", "ответить по собранному", "responder con lo que hay",
})  # fmt: skip

# a contrast ("X but Y") whose last part is one of these is a stop, whatever came before it ("ok but stop")
STOP_AFTER_CONTRAST: Final = frozenset({
    "стоп", "хватит", "остановись", "остановитесь", "давай остановимся", "давайте остановимся", "отмена",
    "stop", "please stop", "cancel", "enough", "abort", "basta", "ya basta", "detente",
})  # fmt: skip
CONTRAST_WORDS: Final = frozenset({"но", "однако", "but", "however", "pero", "sino"})

# a word of a yes/no phrase, or a stem of one, inside a longer reply makes it unclear rather than a new message
_NOT_SIGNALS: Final = frozenset({"не", "para", "go", "fine", "answer", "ответь", "отвечай", "responde", "contesta"})
_SIGNAL_WORDS: Final = frozenset(p for p in YES_PHRASES | NO_PHRASES if " " not in p) - _NOT_SIGNALS
_SIGNAL_STEMS: Final = ("продолж", "останов", "отмен", "прекрат", "запуск", "continu", "cancel", "proceed", "stop")

_PUNCT: Final = re.compile(r"[!?.,;:…—–\-\"«»()]+")


def normalised(text: str | None) -> str:
    """Lower case, "ё" as "е", the acute accent dropped ("sí" = "si"), punctuation as spaces, single spaces."""
    t = unicodedata.normalize("NFD", (text or "").lower().replace("ё", "е").replace("’", "'"))
    t = unicodedata.normalize("NFC", t.replace("́", ""))
    return " ".join(_PUNCT.sub(" ", t).split())


def typed_answer(text: str | None) -> TypedAnswer:
    """What a typed reply to a yes/no question about money says (see the module docstring)."""
    t = normalised(text)
    if not t:
        return TypedAnswer.OTHER
    if t in NO_PHRASES:  # checked first: "no" is both English and Spanish, and a no is always the safe reading
        return TypedAnswer.NO
    if t in YES_PHRASES:
        return TypedAnswer.YES
    words = t.split()
    cut = max((i for i, w in enumerate(words) if w in CONTRAST_WORDS), default=None)
    if cut is not None and " ".join(words[cut + 1 :]) in STOP_AFTER_CONTRAST:
        return TypedAnswer.NO
    if any(w in _SIGNAL_WORDS or w.startswith(_SIGNAL_STEMS) for w in words):
        return TypedAnswer.UNCLEAR
    return TypedAnswer.OTHER
