"""Expected outcomes every context may return (spec 018 T312, source §16): typed results, not exceptions.

- `LimitReached`: a budget is used up — the dialog's LLM calls of a turn or the research money; the policy handles
  it.
- `InsufficientData`: a stage cannot finish on the data it has (a rule stayed `UNKNOWN` after its one fallback).
Context-specific outcomes (`IdentifyOutcome.NotFound`, …) live in that context's `api_types.py`.
"""

from __future__ import annotations

from dataclasses import dataclass

from automind.shared.kernel.money import Money


@dataclass(frozen=True, slots=True)
class CallLimitReached:
    """The turn has made all the LLM calls its kind allows."""

    limit: int
    used: int


@dataclass(frozen=True, slots=True)
class SpendLimitReached:
    """The next step would cost more than the approved money left."""

    approved: Money
    needed: Money


type LimitReached = CallLimitReached | SpendLimitReached


@dataclass(frozen=True, slots=True)
class InsufficientData:
    """What was missing (attribute names or rule ids)."""

    missing: tuple[str, ...]
