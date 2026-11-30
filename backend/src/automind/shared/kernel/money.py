"""Money (spec 018 T312): an exact Decimal amount with its currency, never a float.

Sums and comparisons need the same currency (`CurrencyMismatch` otherwise); a float is refused at construction, so
"0.1 + 0.2" can never leak into a budget.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

_CENT = Decimal("0.01")


class Currency(StrEnum):
    """ISO 4217 code."""

    EUR = "EUR"


class CurrencyMismatch(ValueError):
    """Two amounts of different currencies were combined."""


class InvalidAmount(ValueError):
    """The amount is not a finite Decimal (a float, NaN or infinity)."""


@dataclass(frozen=True, slots=True)
class Money:
    """An amount of one currency."""

    amount: Decimal
    currency: Currency

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal) or not self.amount.is_finite():
            raise InvalidAmount(repr(self.amount))

    @classmethod
    def eur(cls, amount: Decimal | int | str) -> Money:
        """Euros from an exact amount ("0.30", 5, Decimal("1.2")); a float is refused."""
        if isinstance(amount, float | bool):
            raise InvalidAmount(repr(amount))
        try:
            return cls(Decimal(amount), Currency.EUR)
        except ArithmeticError as e:
            raise InvalidAmount(repr(amount)) from e

    @classmethod
    def zero(cls, currency: Currency = Currency.EUR) -> Money:
        """No money of `currency`."""
        return cls(Decimal(0), currency)

    def __add__(self, other: Money) -> Money:
        return Money(self.amount + self._same(other).amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        return Money(self.amount - self._same(other).amount, self.currency)

    def __mul__(self, factor: Decimal | int) -> Money:
        return Money(self.amount * factor, self.currency)

    def __lt__(self, other: Money) -> bool:
        return self.amount < self._same(other).amount

    def __le__(self, other: Money) -> bool:
        return self.amount <= self._same(other).amount

    def __gt__(self, other: Money) -> bool:
        return self.amount > self._same(other).amount

    def __ge__(self, other: Money) -> bool:
        return self.amount >= self._same(other).amount

    def cents(self) -> Money:
        """Rounded half-up to whole cents (for display and stored totals)."""
        return Money(self.amount.quantize(_CENT, rounding=ROUND_HALF_UP), self.currency)

    def __str__(self) -> str:
        return f"{self.cents().amount} {self.currency.value}"

    def _same(self, other: Money) -> Money:
        if other.currency is not self.currency:
            raise CurrencyMismatch(f"{self.currency} vs {other.currency}")
        return other
