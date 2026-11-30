"""The texts the hub shows the person, per language, from `automind/locales/<lang>.yaml` (spec 018 T314).

A locale file holds a `messages` mapping beside its `lexicon`: key → text, with `{name}` parameters (`chat.stopped:
"Хорошо, остановился…"`, `report.pick: "Для вас: {car}"`). A key is dotted words: the first lower case (the group:
`chat`, `report`, `market`, `status`, …), the rest may hold upper case codes (`market.EU`, `chat.profile_PERSONA`).
Every language has the same keys, each with the same parameters and no format spec (`{eur:.2f}` is formatted by the
caller): the catalogs are checked together when first read, so a gap stops the app at start, not in a chat.
"""

from __future__ import annotations

import re
import string
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Final

import yaml

from automind.shared.kernel.lang import Lang

_LOCALES: Final = "automind.locales"
_KEY: Final = re.compile(r"[a-z][a-z0-9_]*(?:\.[A-Za-z0-9_]+)+")
FALLBACK: Final = Lang.EN
"""The language of a reply whose language the hub does not speak."""


class MessageError(ValueError):
    """A locale file whose messages are missing or malformed, catalogs that disagree, or a key no catalog has."""


@dataclass(frozen=True)
class Catalog:
    """The messages of one language by key."""

    lang: Lang
    entries: Mapping[str, str]

    def text(self, key: str) -> str:
        """The raw text of `key` (its parameters unfilled); an unknown key is a `MessageError`."""
        if key not in self.entries:
            raise MessageError(f"messages {self.lang} have no key {key!r}")
        return self.entries[key]


def parse_catalog(lang: Lang, document: object) -> Catalog:
    """The catalog of a parsed locale document (`{"messages": {key: text}, …}`); malformed → `MessageError`."""
    if not isinstance(document, dict) or not isinstance(document.get("messages"), dict):
        raise MessageError(f"locale {lang}: no `messages` mapping")
    entries: dict[str, str] = {}
    for key, text in document["messages"].items():
        if not isinstance(key, str) or not _KEY.fullmatch(key):
            raise MessageError(f"locale {lang}: key {key!r} is not a group and dotted words")
        if not isinstance(text, str) or not text.strip():
            raise MessageError(f"locale {lang}: {key} is not a non-empty text")
        parameters(text)  # a malformed template fails here, not when it is first said
        entries[key] = text
    return Catalog(lang, entries)


def parameters(text: str) -> frozenset[str]:
    """The `{name}` parameters of a message; a positional `{}`, a format spec or a conversion is a `MessageError`."""
    names: set[str] = set()
    try:
        fields = list(string.Formatter().parse(text))
    except ValueError as e:
        raise MessageError(f"malformed template {text!r}: {e}") from e
    for _, name, spec, conversion in fields:
        if name is None:
            continue
        if not name.isidentifier() or spec or conversion:
            raise MessageError(f"template {text!r}: {{{name}}} is not a plain named parameter")
        names.add(name)
    return frozenset(names)


def disagreements(catalogs: Mapping[Lang, Catalog]) -> list[str]:
    """Keys some language lacks and keys whose parameters differ between languages (empty: the catalogs agree)."""
    every = set().union(*(c.entries for c in catalogs.values()))
    out = [f"{lang}: no {key}" for lang, c in sorted(catalogs.items()) for key in sorted(every - set(c.entries))]
    for key in sorted(every):
        found = {lang: parameters(c.entries[key]) for lang, c in sorted(catalogs.items()) if key in c.entries}
        if len(set(found.values())) > 1:
            out.append(f"{key}: parameters differ: " + "; ".join(f"{lang} {sorted(p)}" for lang, p in found.items()))
    return out


@lru_cache(maxsize=1)
def catalogs() -> Mapping[Lang, Catalog]:
    """Every language's catalog, read once and checked together (`MessageError` listing every disagreement)."""
    read = {lang: parse_catalog(lang, _document(lang)) for lang in Lang}
    if problems := disagreements(read):
        raise MessageError("locale messages disagree:\n" + "\n".join(problems))
    return read


def _document(lang: Lang) -> object:
    text = resources.files(_LOCALES).joinpath(f"{lang.value}.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)
