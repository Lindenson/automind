"""Numbers as written in a message, with their digit boundaries (spec 018 T313, ADR-046); word boundaries are
`patterns.whole_words`.

A number token is a run of ASCII digits with "." / "," separators, or digits grouped by spaces ("25 000"). Its edges:
- never glued to a letter or a digit on the left: "X5", "i3", "A4" hold no number (model names);
- anything may follow it: "25k", "2.0d", "1120km" — the unit is the extractor's business.

Separators, the same in ru, en and es (people mix them: a Russian living in Spain writes "25.000 €"):
- one separator before exactly three digits after one to three digits, not starting with 0, is a thousands group:
  "25.000", "1,500" → 25000, 1500. The decimal reading of that shape is kept as `alt_decimal` (25.0, 1.5) for the
  extractor that sees a multiplier ("1,500 млн");
- any other single separator is a decimal point: "1,5", "12.75", "2.0", "0.500";
- repeated identical separators are thousands groups: "1.500.000";
- two different separators: the last is the decimal point, the earlier ones thousands groups: "25.000,50", "1,500.50";
- spaces group thousands only when every group after the first has three digits: "100 000", "25 000,50"; "Golf 7 2015"
  is 7 and 2015.
A run that fits none of these ("31.12.2026", "1.2.3", "99.99.99") is an `UnreadableNumber`: a date, a version, an
id — never silently read as a number.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

# spaces that group thousands: space, no-break space, thin space, narrow no-break space
_GROUP_SPACE: Final = "[    ]"
_NUMBER_RUN: Final = re.compile(
    rf"(?<![\w.,])(?:[0-9]{{1,3}}(?:{_GROUP_SPACE}[0-9]{{3}})+(?![0-9])(?:[.,][0-9]+)?|[0-9]+(?:[.,][0-9]+)*)"
)
_SEPARATOR: Final = re.compile(r"[.,]")
_SPACES: Final = re.compile(_GROUP_SPACE)


@dataclass(frozen=True)
class NumberToken:
    """A number read from `text` (= `source[start:end]`). `grouped`: thousands separators were read.
    `alt_decimal`: the decimal reading of a single three-digit group ("1,500" → 1.5), else None."""

    value: Decimal
    start: int
    end: int
    text: str
    grouped: bool = False
    alt_decimal: Decimal | None = None


@dataclass(frozen=True)
class UnreadableNumber:
    """A run of digits and separators that is no number ("31.12.2026", "1.2.3")."""

    start: int
    end: int
    text: str


def number_tokens(text: str) -> tuple[NumberToken | UnreadableNumber, ...]:
    """Every digit run of `text`, read or unreadable, in text order."""
    out: list[NumberToken | UnreadableNumber] = []
    for m in _NUMBER_RUN.finditer(text):
        out.append(_read(m.group(), m.start(), m.end()))
    return tuple(out)


def numbers_in(text: str) -> tuple[NumberToken, ...]:
    """Every number of `text`, in text order (unreadable runs left out)."""
    return tuple(t for t in number_tokens(text) if isinstance(t, NumberToken))


def _read(run: str, start: int, end: int) -> NumberToken | UnreadableNumber:
    if _SPACES.search(run):
        return _space_grouped(run, start, end)
    parts = _SEPARATOR.split(run)
    seps = _SEPARATOR.findall(run)
    if not seps:
        return NumberToken(Decimal(run), start, end, run)
    if len(seps) == 1:
        head, tail = parts
        whole = Decimal(f"{head}.{tail}")
        if _thousands(head, [tail]):
            return NumberToken(Decimal(head + tail), start, end, run, grouped=True, alt_decimal=whole)
        return NumberToken(whole, start, end, run)
    if len(set(seps)) == 1:
        if _thousands(parts[0], parts[1:]):
            return NumberToken(Decimal("".join(parts)), start, end, run, grouped=True)
        return UnreadableNumber(start, end, run)
    if len(set(seps[:-1])) == 1 and seps[-1] != seps[0] and _thousands(parts[0], parts[1:-1]):
        return NumberToken(Decimal(f"{''.join(parts[:-1])}.{parts[-1]}"), start, end, run, grouped=True)
    return UnreadableNumber(start, end, run)


def _space_grouped(run: str, start: int, end: int) -> NumberToken | UnreadableNumber:
    groups = _SPACES.sub("", run)
    parts = _SEPARATOR.split(groups)
    if len(parts) == 1:
        return NumberToken(Decimal(groups), start, end, run, grouped=True)
    return NumberToken(Decimal(f"{parts[0]}.{parts[1]}"), start, end, run, grouped=True)


def _thousands(head: str, groups: list[str]) -> bool:
    """True when `head` then `groups` are thousands groups: 1–3 digits not starting with 0, then threes."""
    return 1 <= len(head) <= 3 and not head.startswith("0") and all(len(g) == 3 for g in groups)
