"""The alternatives table (`version_alternatives.json`, spec 019 §3.5): a golden per row, total and without dead rows
on the grid of the facts model, and tied to `version_decision` on their shared grid (C4)."""

from __future__ import annotations

import json
from importlib.resources import files

import pytest

from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import AlternativesDecision, Circle, Pool, VersionFacts, VersionVerdict
from automind.core.features.version_confirmation.rules import VERSION_ALTERNATIVES, VERSION_DECISION
from tests.core.rules.test_version_decision import all_fact_sets, facts, led, point_id

SAME_GEN = Circle.SAME_GENERATION


def alt(n: int, pool: Pool, circle: Circle) -> AlternativesDecision:
    return AlternativesDecision(alternatives=n, pool=pool, circle=circle)


NONE = alt(0, Pool.NONE, Circle.NONE)

# row id → (facts that reach it, decision). One line per row of the table: a new row needs a new line here.
GOLDEN = {
    "nothing": (facts(lookup="not_found", candidates=0, in_catalog=False), NONE),
    "used-list": (led(facts(candidates=4, used=True), "clear"), alt(3, Pool.CANDIDATES, SAME_GEN)),
    "used-single": (facts(used=True), alt(3, Pool.SIBLINGS, SAME_GEN)),
    "resolver": (facts(in_catalog=False), alt(3, Pool.SIBLINGS, SAME_GEN)),
    "new-auto": (led(facts(candidates=2), "clear"), NONE),
    "new-open": (facts(candidates=5), alt(5, Pool.CANDIDATES, SAME_GEN)),
}


def table_rows() -> list[str]:
    jdm = json.loads(files(VERSION_ALTERNATIVES.package).joinpath(VERSION_ALTERNATIVES.resource).read_text())
    return [r["_id"] for n in jdm["nodes"] if n["type"] == "decisionTableNode" for r in n["content"]["rules"]]


def test_every_row_has_a_golden_case() -> None:
    assert sorted(GOLDEN) == sorted(table_rows())


@pytest.mark.parametrize("row", GOLDEN)
def test_golden_row(rules: ZenDecisionEngine, row: str) -> None:
    given, decision = GOLDEN[row]
    decided = rules.decide(VERSION_ALTERNATIVES, given)
    assert (decided.value, decided.trace.rule) == (decision, row)


def test_no_dead_rows(rules: ZenDecisionEngine) -> None:
    first = {rules.decide(VERSION_ALTERNATIVES, f).trace.rule for f in all_fact_sets()}
    assert first == set(table_rows())


def test_the_rows_do_not_overlap(rules: ZenDecisionEngine) -> None:
    """Written without overlaps (C4 SHOULD): on the table's own facts each point matches one row, so the order of
    rows does not matter. Checked by asking each point of (used, in_catalog, lead) against every row alone."""
    jdm = json.loads(files(VERSION_ALTERNATIVES.package).joinpath(VERSION_ALTERNATIVES.resource).read_text())
    rows = [r for n in jdm["nodes"] if n["type"] == "decisionTableNode" for r in n["content"]["rules"]]
    points = {(f.used, f.in_catalog, f.lead) for f in all_fact_sets()}
    for used, cat, lead in points:
        hits = [r["_id"] for r in rows if _matches(r, used, cat, lead)]
        assert len(hits) == 1, f"used={used} in_catalog={cat} lead={lead}: rows {hits}"


def _matches(row: dict[str, str], used: bool, cat: bool, lead: str) -> bool:
    def ok(cell: str, value: str) -> bool:
        return cell == "" or value in [c.strip().strip('"') for c in cell.split(",")]

    return ok(row["used"], str(used).lower()) and ok(row["in_catalog"], str(cat).lower()) and ok(row["lead"], lead)


@pytest.mark.parametrize("given", all_fact_sets(), ids=point_id)
def test_shared_grid_with_the_version_table(rules: ZenDecisionEngine, given: VersionFacts) -> None:
    """Invariants on the two tables' verdicts (spec 019 §3.5): taken without asking ⇒ no alternatives; a used car
    proposed with versions found ⇒ some (D17; a proposal asked again after the lookup lost it has none to show).
    For ask_model, ask_generation, keep and confirm the domain does not read alternatives."""
    verdict = rules.decide(VERSION_DECISION, given).value.verdict
    others = rules.decide(VERSION_ALTERNATIVES, given).value
    if verdict is VersionVerdict.AUTO_ACCEPT:
        assert others.alternatives == 0
    if verdict is VersionVerdict.PROPOSE and given.used and given.lookup == "found":
        assert others.alternatives > 0
