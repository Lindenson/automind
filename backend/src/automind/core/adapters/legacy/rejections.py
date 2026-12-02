"""The person's rejections applied to a legacy catalogue row on every aspect (spec 018 §G5, T402): the core's
`Rejected` speaks the legacy filter `exclude_rejected` through the row's facts; TRIM, which the legacy filter does not
know, is matched on the row's trim name; VERSION also by the row's id."""

from __future__ import annotations

from collections.abc import Sequence

from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.application.services.identification.rejected import row_facts
from automind.chat.domain.identification.rejection import Rejection, RejectLevel, is_rejected, same_value
from automind.core.domain.case import Aspect, Rejected


def without_rejected(rows: Sequence[VariantRow], rejected: Sequence[Rejected]) -> list[VariantRow]:
    """The rows of `rows` no rejection hits, in their order."""
    return [row for row in rows if not any(_hits(row, r) for r in rejected)]


def _hits(row: VariantRow, r: Rejected) -> bool:
    if r.aspect is Aspect.TRIM:
        return same_value(r.value, row["trim"])
    if r.aspect is Aspect.VERSION and r.value.casefold() == row["id"].casefold():
        return True
    return is_rejected(row_facts(row), [Rejection(level=RejectLevel[r.aspect.name], value=r.value)])
