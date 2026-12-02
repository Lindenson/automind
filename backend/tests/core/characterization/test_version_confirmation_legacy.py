"""Spec 018 T401 (slice S0): the version table against the REAL legacy code it replaces, on the table's full grid.

The legacy decision for one car is three steps of today's turn, run here as they are:
1. `assessment.auto_resolve` — the car-checked stage takes the only fitting catalogue version of a new car;
2. `policy.rules.confirm.needs_confirmation` — which cars go to the versions card;
3. the node `prepare_variants` — catalogue candidates, else the resolver (`GenerationMismatch`, `UnknownModel`).

A grid point becomes a `CaseCar` and an `Assessment` (the facts the table reads); the resolver and the catalogue are
stubbed at the node's module, nothing else is. The legacy outcome is read back from the case and the node's output.
Intended differences are listed in `KNOWN_DIFFERENCES`, each with the reason; every other point must be equal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from automind.chat.application.services.identification import assessment
from automind.chat.application.services.identification.contracts import (
    Assessment,
    GenerationMismatch,
    UnknownModel,
)
from automind.chat.dialog.nodes import confirm
from automind.chat.dialog.policy.contracts import CarFacts
from automind.chat.dialog.policy.rules.confirm import needs_confirmation
from automind.chat.dialog.turn.context import TurnContext
from automind.chat.domain.case import CaseCar, CaseFile
from automind.chat.domain.decision import CarState
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import VersionFacts, VersionVerdict
from automind.core.features.version_confirmation.rules import VERSION_DECISION
from automind.core.kernel import CarKey
from tests.core.rules.test_version_decision import all_fact_sets

K = VersionVerdict
KEY = "car#1"
PREVIOUS = "v-previous"  # the version a proposed / settled car already holds

RESOLUTION = {
    "unresolved": "UNRESOLVED",
    "proposed": "PROPOSED",
    "auto_matched": "AUTO_OK",
    "confirmed": "CONFIRMED",
    "unknown_model": "UNKNOWN_MODEL",
}


def point_id(f: VersionFacts) -> str:
    return f"{f.state}-{f.lookup}-{f.candidates}-{f.used}-{f.in_catalog}"


# grid point → why the core differs from the legacy outcome (spec 018 §G, T401). Each one is decided by the owner.
# `all_rejected`: the catalogue holds one version and the person rejected it. Legacy's S0 path never filters
# rejections, so it takes or offers that version again; the core keeps the car for a clarifying question
# (owner 2026-12-02, table row `all-rejected`; the question itself is B23, slice S1).
REJECTED_AGAIN = "legacy offers or takes the rejected version again; the core keeps the car (row all-rejected, B23)"
KNOWN_DIFFERENCES: dict[str, str] = {
    "unresolved-all_rejected-0-False-False": REJECTED_AGAIN,
    "unresolved-all_rejected-0-True-False": REJECTED_AGAIN,
    "proposed-all_rejected-0-False-False": REJECTED_AGAIN,
    "proposed-all_rejected-0-True-False": REJECTED_AGAIN,
    "unknown_model-all_rejected-0-False-False": REJECTED_AGAIN,
}


@dataclass
class Store:
    """The case of one chat, in memory (the node reads and saves it through the turn context)."""

    case: dict[str, Any] | None = None
    versions: list[list[str]] = field(default_factory=list)

    async def latest(self, chat_id: str) -> tuple[int, dict[str, Any] | None, str | None]:
        return len(self.versions), self.case, None

    async def save_version(self, chat_id: str, data: dict[str, Any], changed_by: str, change_log: list[str], *,
                           expected: int) -> int:  # fmt: skip
        self.case = data
        self.versions.append(change_log)
        return len(self.versions)

    async def publish(self, chat_id: str, turn_id: str | None, type_: str, payload: dict[str, Any]) -> int:
        return 0


def row(i: int | str, label: str | None = None) -> dict[str, Any]:
    """A catalogue row as `catalogue.variant_dict` makes it."""
    return {"id": f"v{i}" if label is None else i, "label": label or f"Version {i}", "make": "Make", "model": "Model",
            "generation": "G1", "generation_years_from": 2020, "generation_years_to": None, "variant_name": "2.0",
            "powertrain": "ICE", "trim": None, "trim_level": None, "price_eur": None, "transmission": None,
            "drive": None, "engine_cc": 1998, "power_kw": 110, "body_class": None, "fuel": "petrol"}  # fmt: skip


def car_of(f: VersionFacts) -> CaseCar:
    settled = f.state in ("proposed", "auto_matched", "confirmed")
    return CaseCar(key=KEY, request_text="Make Model", make="Make", model="Model", year=2024,
                   condition="USED" if f.used else "NEW", resolution=RESOLUTION[f.state],
                   variant_id=PREVIOUS if settled else None, label="Previous" if settled else None)  # fmt: skip


def assessment_of(f: VersionFacts) -> Assessment:
    """What the car-checked stage hands the policy: catalogue rows only when the version comes from the catalogue;
    `ambiguous` = more than one row fits (the legacy `rank` decides by margin; the table reads the count)."""
    if f.lookup == "all_rejected":  # the one catalogue version is the rejected one: legacy does not know that
        return Assessment(state=CarState(in_catalog=True, ambiguous=False), candidates=[row(0)])
    rows = [row(i) for i in range(f.candidates)] if f.lookup == "found" and f.in_catalog else []
    return Assessment(state=CarState(in_catalog=bool(rows), ambiguous=len(rows) > 1), candidates=rows)


def resolver_for(f: VersionFacts) -> Any:
    async def resolve(ports: Any, car: CaseCar, year: int, level: str) -> Any:
        if f.lookup == "not_found":
            raise UnknownModel(car.request_text, ["Other"])
        if f.lookup == "wrong_generation":
            raise GenerationMismatch(f"{car.request_text}: generation outside the years")
        return SimpleNamespace(id="v-resolver", label="Resolver version"), SimpleNamespace(note=None)

    return resolve


async def previous_variant(variant_id: str) -> Any:
    return SimpleNamespace(id=variant_id, label="Previous")


def variant_row(v: Any) -> dict[str, Any]:
    return row(v.id, v.label)


def context(store: Store) -> SimpleNamespace:
    clock = SimpleNamespace(now=lambda: datetime(2026, 12, 1, tzinfo=UTC))
    ports = SimpleNamespace(cases=store, events=store, clock=clock)
    return SimpleNamespace(context=TurnContext(ports=ports, chat_id="chat-s0", turn_id="turn-s0", budget=None))  # type: ignore[arg-type]


async def prepared(f: VersionFacts, car: CaseCar, a: Assessment, monkeypatch: pytest.MonkeyPatch) -> VersionVerdict:
    """Step 3: the node `prepare_variants` on this car; the verdict read from what it left."""
    monkeypatch.setattr(confirm.resolver, "resolve_with_llm", resolver_for(f))
    monkeypatch.setattr(confirm.catalogue, "get_variant", previous_variant)
    monkeypatch.setattr(confirm.catalogue, "variant_dict", variant_row)
    store = Store(case=CaseFile(cars=[car]).model_dump(mode="json"))
    state = {"decision": {"cars": [KEY]}, "assessments": {KEY: {"candidates": a.candidates}}, "language": "en"}
    out = await confirm.prepare_variants(state, context(store))  # type: ignore[arg-type]
    after = CaseFile.model_validate(store.case).car(KEY) if store.case else car
    if after.resolution == "UNKNOWN_MODEL":
        return K.ASK_MODEL
    if out["confirm_payload"] is None and [n["level"] for n in out["notices"]] == ["warning"]:
        return K.ASK_GENERATION  # the car was left out with the "generation mismatch" warning
    assert after.resolution == "PROPOSED" and out["confirm_payload"] is not None, (after.resolution, out)
    return K.PROPOSE


async def legacy(f: VersionFacts, monkeypatch: pytest.MonkeyPatch) -> VersionVerdict:
    car, a = car_of(f), assessment_of(f)
    if assessment.auto_resolve(car, a):
        return K.AUTO_ACCEPT
    if not needs_confirmation(car, CarFacts.of(KEY, a.state)):
        return K.KEEP
    return await prepared(f, car, a, monkeypatch)


@pytest.mark.parametrize("given", all_fact_sets(), ids=point_id)
async def test_the_table_equals_the_real_legacy_code(given: VersionFacts, monkeypatch: pytest.MonkeyPatch) -> None:
    given = given.model_copy(update={"car": CarKey(KEY)})
    table = ZenDecisionEngine().decide(VERSION_DECISION, given).value.verdict
    old = await legacy(given, monkeypatch)
    if point_id(given) in KNOWN_DIFFERENCES:
        assert table != old, f"listed as a difference but equal: {point_id(given)}"
    else:
        assert table == old, f"{point_id(given)}: table {table}, legacy {old}"
