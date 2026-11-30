"""Which parts of a message are negated, clause by clause (spec 018 T313, ADR-046): one rule for every extractor.

A clause ends at punctuation (". , ; : ! ? … ( ) — –", a spaced hyphen, a line break; a "." or "," between digits is a
decimal, not a break) and at a contrast word of the lexicon (`clause.breaks`: "но", "а", "but", "pero" …). Inside a
clause:
- a cue (`negation.cues`: "не", "без", "not", "without", "sin" …) negates what follows it to the clause end:
  "нужен новый, не б/у" → "б/у" negated, "новый" not; "без 48V" → "48V" negated;
- a whole-clause cue (`negation.whole_clause`: "не нужен", "not needed", "no me interesa" …) negates the whole clause,
  before it too: "дизель не нужен";
- a phrase of `negation.not_negating` ("нет проблем", "not only", "sin problema") holds a cue that negates nothing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from automind.shared.extract.lexicon import Lexicon, lexicon
from automind.shared.kernel.lang import Lang

_BREAK: Final = re.compile(r"[;:!?…()\[\]\n—–]|(?<![0-9])[.,]|[.,](?![0-9])|\s-\s")


def clauses(text: str, lex: Lexicon) -> tuple[tuple[int, int], ...]:
    """(start, end) of every clause of `text`, in text order, without the breaks and the spaces around a clause; a
    clause of spaces only is skipped."""
    breaks = sorted([(m.start(), m.end()) for m in _BREAK.finditer(text)] + list(lex.find("clause.breaks", text)))
    out: list[tuple[int, int]] = []
    at = 0
    for start, end in [*breaks, (len(text), len(text))]:
        trimmed = _trim(text, at, start)
        if trimmed:
            out.append(trimmed)
        at = max(at, end)
    return tuple(out)


@dataclass(frozen=True)
class NegationScope:
    """The negated ranges of one message, as (start, end) offsets, sorted and disjoint."""

    ranges: tuple[tuple[int, int], ...]

    @classmethod
    def of(cls, text: str, lang: Lang, lex: Lexicon | None = None) -> NegationScope:
        """The negation scope of `text` in `lang` (`lex`: the lexicon to use instead of the locale file's)."""
        lex = lex or lexicon(lang)
        ignored = lex.find("negation.not_negating", text)
        whole = [w for w in lex.find("negation.whole_clause", text) if not _inside_any(w, ignored)]
        cues = [c for c in lex.find("negation.cues", text) if not _inside_any(c, ignored)]
        ranges: list[tuple[int, int]] = []
        for start, end in clauses(text, lex):
            if any(start <= w_start and w_end <= end for w_start, w_end in whole):
                ranges.append((start, end))
                continue
            # `< end` = `<= end`: a cue starts with a letter, a clause ends before a space or a break
            first = min((c_end for c_start, c_end in cues if start <= c_start < end), default=None)  # pragma: no mutate
            after = _trim(text, first, end) if first is not None else None
            if after:
                ranges.append(after)
        return cls(tuple(ranges))

    def covers(self, start: int, end: int) -> bool:
        """True when the text at `start`..`end` begins inside a negated range."""
        return end > start and any(r_start <= start < r_end for r_start, r_end in self.ranges)


def _trim(text: str, start: int, end: int) -> tuple[int, int] | None:
    """`start`..`end` without the spaces at its edges; None when nothing else is left."""
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return (start, end) if start < end else None


def _inside_any(span: tuple[int, int], outer: tuple[tuple[int, int], ...]) -> bool:
    """True when `span` starts inside one of `outer` (phrases are whole words: a cue never straddles one)."""
    # `< o_end` = `<= o_end`: a phrase ends at a word edge, so nothing starting with a letter starts right there
    return any(o_start <= span[0] < o_end for o_start, o_end in outer)  # pragma: no mutate
