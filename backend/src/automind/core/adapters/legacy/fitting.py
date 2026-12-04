"""Catalogue rows that fit what the person said (spec 019 plan-1b 3h): a row a rejection hits (`without_rejected`)
or that contradicts the person's words (`verify`: make, model, generation, a used car's year, the engine named) is
left out the same way. A lookup whose every row was left out is `AllRejected` (the table keeps the car), never
`NotFound` (which would ask for the model again)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.domain.case import CaseCar
from automind.chat.domain.identification.verify import verify
from automind.core.adapters.legacy.rejections import without_rejected
from automind.core.domain.case import Rejected


def fitting(rows: Sequence[VariantRow], car: CaseCar, rejected: Sequence[Rejected]) -> list[VariantRow]:
    """The rows of `rows` no rejection hits and nothing the person said about `car` contradicts, in their order."""
    return [row for row in without_rejected(rows, rejected) if verify(RowFacts.of(row), car).ok]


@dataclass
class RowFacts:
    """A plain catalogue row read as the facts `verify` compares (the row carries no model year of its own). Not
    frozen: `VariantFacts` declares plain attributes."""

    id: str
    label: str
    make: str
    model: str
    generation: str | None
    variant_name: str
    model_year_from: int | None
    generation_years_from: int | None
    generation_years_to: int | None
    transmission: str | None
    drive: str | None
    trim_level: str | None
    engine_cc: int | None
    power_kw: int | None
    fuel: str | None

    @classmethod
    def of(cls, row: VariantRow) -> RowFacts:
        return cls(
            id=row["id"],
            label=row["label"],
            make=row["make"],
            model=row["model"],
            generation=row["generation"],
            variant_name=row["variant_name"],
            model_year_from=None,
            generation_years_from=row["generation_years_from"],
            generation_years_to=row["generation_years_to"],
            transmission=row["transmission"],
            drive=row["drive"],
            trim_level=row["trim_level"],
            engine_cc=row["engine_cc"],
            power_kw=row["power_kw"],
            fuel=row["fuel"],
        )
