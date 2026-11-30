"""An interval of plausible values (spec 018 T312): low ≤ mid ≤ high, exact Decimals; a point is low = mid = high.

It is the `ValueSpread` of a fact (`uncertainty.py`): the evidence rules give the range, assessment reads it.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


class InvalidInterval(ValueError):
    """The bounds are not ordered or not finite."""


@dataclass(frozen=True, slots=True)
class Interval:
    """low ≤ mid ≤ high."""

    low: Decimal
    mid: Decimal
    high: Decimal

    def __post_init__(self) -> None:
        bounds = (self.low, self.mid, self.high)
        if not all(isinstance(b, Decimal) and b.is_finite() for b in bounds):
            raise InvalidInterval(repr(bounds))
        if not self.low <= self.mid <= self.high:
            raise InvalidInterval(f"{self.low} ≤ {self.mid} ≤ {self.high} does not hold")

    @classmethod
    def point(cls, value: Decimal) -> Interval:
        """One exact value."""
        return cls(value, value, value)

    @property
    def width(self) -> Decimal:
        """high − low (0 for a point)."""
        return self.high - self.low

    def contains(self, value: Decimal) -> bool:
        """low ≤ value ≤ high."""
        return self.low <= value <= self.high

    def within(self, other: Interval) -> bool:
        """Every value of this interval is in `other` (a narrower or equal range)."""
        return other.low <= self.low and self.high <= other.high
