"""The words extractors look for, per language, from `automind/locales/<lang>.yaml` (spec 018 T313, ADR-046).

A locale file holds a `lexicon` mapping: key → list of phrases (`negation.cues: [не, нет, без]`). Every language has
the same keys (an empty list is allowed: a language without such words says so explicitly). Phrases are stored and
matched folded (`fold`): lower case, "ё" as "е", "’" as "'", the accent of a Latin letter dropped ("sí" = "si").
`fold` keeps the length, so an offset in the folded text is the offset in the message.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Final

import yaml

from automind.shared.extract.patterns import spans_of, whole_words
from automind.shared.kernel.lang import Lang

_LOCALES: Final = "automind.locales"
_KEY: Final = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*")


class LexiconError(ValueError):
    """A locale file whose lexicon is missing or malformed, or a key no lexicon has."""


@lru_cache(maxsize=64)
def fold(text: str) -> str:
    """`text` in the form lexicon phrases are matched in, with the same length: lower case, "ё" as "е", "’" as "'", a
    Latin letter without its accent. Other letters keep their marks ("й" stays "й")."""
    low = text.lower()
    if len(low) != len(text):  # "İ".lower() is two characters: fold char by char to keep the offsets
        low = "".join(ch.lower() if len(ch.lower()) == 1 else ch for ch in text)
    return low.translate(_fold_table())


@dataclass(frozen=True)
class Lexicon:
    """The phrases of one language by key, folded."""

    lang: Lang
    entries: Mapping[str, tuple[str, ...]]

    def phrases(self, key: str) -> tuple[str, ...]:
        """The phrases of `key` (may be empty); an unknown key is a `LexiconError`."""
        if key not in self.entries:
            raise LexiconError(f"lexicon {self.lang} has no key {key!r}")
        return self.entries[key]

    def find(self, key: str, text: str) -> tuple[tuple[int, int], ...]:
        """(start, end) of every phrase of `key` in `text` as whole words, case and accents ignored."""
        phrases = self.phrases(key)
        if not phrases:
            return ()
        return tuple(spans_of(whole_words(phrases), fold(text)))


def parse_lexicon(lang: Lang, document: object) -> Lexicon:
    """The lexicon of a parsed locale document (`{"lexicon": {key: [phrase, …]}, …}`); malformed → `LexiconError`."""
    if not isinstance(document, dict) or not isinstance(document.get("lexicon"), dict):
        raise LexiconError(f"locale {lang}: no `lexicon` mapping")
    entries: dict[str, tuple[str, ...]] = {}
    for key, phrases in document["lexicon"].items():
        if not isinstance(key, str) or not _KEY.fullmatch(key):
            raise LexiconError(f"locale {lang}: key {key!r} is not dotted lower-case words")
        if not isinstance(phrases, list) or not all(isinstance(p, str) and p.strip() for p in phrases):
            raise LexiconError(f"locale {lang}: {key} is not a list of non-empty phrases")
        folded = tuple(" ".join(fold(p).split()) for p in phrases)
        if len(set(folded)) != len(folded):
            raise LexiconError(f"locale {lang}: {key} repeats a phrase")
        entries[key] = folded
    return Lexicon(lang, entries)


@lru_cache(maxsize=len(Lang))
def lexicon(lang: Lang) -> Lexicon:
    """The lexicon of `lang`, read once from `automind/locales/<lang>.yaml`."""
    text = resources.files(_LOCALES).joinpath(f"{lang.value}.yaml").read_text(encoding="utf-8")
    return parse_lexicon(lang, yaml.safe_load(text))


def key_gaps(lexicons: Mapping[Lang, Lexicon]) -> list[str]:
    """Keys some language has and another lacks (empty: every language has every key)."""
    every = set().union(*(lex.entries for lex in lexicons.values()))
    return [f"{lang}: no {key}" for lang, lex in sorted(lexicons.items()) for key in sorted(every - set(lex.entries))]


@lru_cache(maxsize=1)
def _fold_table() -> dict[int, str]:
    table = {ord("ё"): "е", ord("’"): "'"}
    for code in range(0xC0, 0x250):  # Latin-1 Supplement, Latin Extended-A and B
        base = unicodedata.normalize("NFD", chr(code))[0]
        if base != chr(code) and base.isascii() and base.isalpha():
            table[code] = base.lower()
    return table
