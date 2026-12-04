"""Builders shared by the tests: cars, variants, a case, the in-memory world."""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from automind.core.adapters.memory import InMemoryCases, StaticCatalogue
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import (
    AlternativesDecision,
    Car,
    Case,
    Circle,
    Condition,
    Found,
    Lookup,
    Pool,
    ProposeOutcome,
    VariantRef,
    VersionVerdict,
)
from automind.core.kernel import CarKey, CaseId, VariantId

CASE = CaseId("case-1")
TUCSON, SPORTAGE = CarKey("car1"), CarKey("car2")


def variant(vid: str, label: str | None = None) -> VariantRef:
    return VariantRef(id=VariantId(vid), label=label or vid.upper())


def found(*ids: str) -> Found:
    return Found(variants=tuple(variant(i) for i in ids))


# the alternatives before spec 019 §3.5: the next two versions of the lookup, any generation
TWO_MORE = AlternativesDecision(alternatives=2, pool=Pool.CANDIDATES, circle=Circle.SAME_MODEL)


def propose(
    case: Case,
    lookups: Mapping[CarKey, Lookup],
    verdicts: Mapping[CarKey, VersionVerdict],
    alternatives: AlternativesDecision = TWO_MORE,
) -> tuple[Case, ProposeOutcome]:
    """`case.propose_versions` with one alternatives decision for every car that has a verdict."""
    return case.propose_versions(lookups, verdicts, dict.fromkeys(verdicts, alternatives))


def two_cars(used: bool = False) -> Case:
    return Case.start(
        CASE,
        (
            Car(key=TUCSON, make="Hyundai", model="Tucson"),
            Car(key=SPORTAGE, make="Kia", model="Sportage", condition=Condition.USED if used else Condition.NEW),
        ),
    )


@pytest.fixture
def rules() -> ZenDecisionEngine:
    return ZenDecisionEngine()


def world(case: Case, table: dict[tuple[str, str], Lookup]) -> tuple[InMemoryCases, StaticCatalogue]:
    return InMemoryCases(case), StaticCatalogue(table)
