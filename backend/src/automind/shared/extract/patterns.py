"""Patterns built from words at run time, with the word boundaries every extractor uses (spec 018 T313, ADR-046).

Fixed patterns live as named constants in the module that uses them; a pattern built from lexicon phrases is built
here, once per phrase set (cached).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import lru_cache


@lru_cache(maxsize=1024)
def whole_words(phrases: tuple[str, ...]) -> re.Pattern[str]:
    """One pattern finding any of `phrases` as whole words: no letter or digit right before or after it; a space
    inside a phrase matches any run of spaces. Longest phrase first, so "не нужен" wins over "не". Case-sensitive:
    match it on folded text (`lexicon.fold`)."""
    if not phrases or any(not p.strip() for p in phrases):
        raise ValueError("whole_words needs non-empty phrases")
    ordered = sorted({p.strip() for p in phrases}, key=lambda p: (-len(p), p))
    alternatives = (r"\s+".join(re.escape(w) for w in p.split()) for p in ordered)
    return re.compile(rf"(?<!\w)(?:{'|'.join(alternatives)})(?!\w)")


def spans_of(pattern: re.Pattern[str], text: str) -> Iterable[tuple[int, int]]:
    """The (start, end) of every match of `pattern` in `text`."""
    return ((m.start(), m.end()) for m in pattern.finditer(text))
