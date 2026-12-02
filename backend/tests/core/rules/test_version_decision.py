"""The version decision table (`version_decision.json`): every row is reached, the table decides every possible fact
set, it agrees with the legacy behaviour it replaces, and the engine is fail-closed."""

from __future__ import annotations

import itertools
import json
from importlib.resources import files

import pytest

from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import VersionDecision, VersionFacts, VersionVerdict
from automind.core.features.version_confirmation.rules import VERSION_DECISION
from automind.core.kernel import CarKey, RuleError
from automind.core.ports import DecisionTable

K = VersionVerdict


def facts(
    state: str = "unresolved", lookup: str = "found", candidates: int = 1, used: bool = False, in_catalog: bool = True
) -> VersionFacts:
    return VersionFacts(
        car=CarKey("c"), state=state, lookup=lookup, candidates=candidates, used=used, in_catalog=in_catalog
    )


# row id → (facts that reach it, verdict). One line per row of the table: a new row needs a new line here.
GOLDEN = {
    "settled-confirmed": (facts(state="confirmed", candidates=3), K.KEEP),
    "settled-auto": (facts(state="auto_matched"), K.KEEP),
    "unknown-now-found": (facts(state="unknown_model"), K.AUTO_ACCEPT),
    "settled-unknown": (facts(state="unknown_model", lookup="not_found", candidates=0), K.KEEP),
    "all-rejected": (facts(lookup="all_rejected", candidates=0, in_catalog=False), K.KEEP),
    "asked-again": (facts(state="proposed", lookup="not_found", candidates=0), K.PROPOSE),
    "no-such-model": (facts(lookup="not_found", candidates=0, in_catalog=False), K.ASK_MODEL),
    "wrong-generation": (facts(lookup="wrong_generation", candidates=0, in_catalog=False), K.ASK_GENERATION),
    "ambiguous": (facts(candidates=3), K.PROPOSE),
    "used-car": (facts(used=True), K.PROPOSE),
    "outside-catalogue": (facts(in_catalog=False), K.PROPOSE),
    "only-fit": (facts(), K.AUTO_ACCEPT),
}


def table_rows() -> list[str]:
    jdm = json.loads(files(VERSION_DECISION.package).joinpath(VERSION_DECISION.resource).read_text())
    return [r["_id"] for n in jdm["nodes"] if n["type"] == "decisionTableNode" for r in n["content"]["rules"]]


def test_every_row_has_a_golden_case() -> None:
    assert sorted(GOLDEN) == sorted(table_rows())


@pytest.mark.parametrize("row", GOLDEN)
def test_golden_row(rules: ZenDecisionEngine, row: str) -> None:
    given, verdict = GOLDEN[row]
    decided = rules.decide(VERSION_DECISION, given)
    assert (decided.value.verdict, decided.trace.rule) == (verdict, row)


def all_fact_sets() -> list[VersionFacts]:
    out = []
    for state, lookup, n, used, cat in itertools.product(
        ["unresolved", "proposed", "auto_matched", "confirmed", "unknown_model"],
        ["found", "not_found", "wrong_generation", "all_rejected"],
        [0, 1, 2, 5],
        [False, True],
        [False, True],
    ):
        if (lookup == "found") != (n > 0) or (lookup != "found" and cat):
            continue  # impossible: versions only when found; "in catalogue" only for found versions
        out.append(facts(state, lookup, n, used, cat))
    return out


def legacy(f: VersionFacts) -> VersionVerdict:
    """The behaviour being replaced: `dialog/policy/rules/confirm.needs_confirmation` deciding which cars go to
    `prepare_variants`, then `prepare_variants` (catalogue → resolver → GenerationMismatch / UnknownModel)."""
    needs = f.candidates != 1 or f.used or not f.in_catalog
    # legacy `auto_resolve` does not exclude UNKNOWN_MODEL: its only fitting new car is taken (owner, 2026-12-01).
    # `all_rejected` is new: legacy's S0 path never filters rejections (it offers a rejected version, see the
    # characterization's KNOWN_DIFFERENCES); the core keeps the car for a clarifying question (owner 2026-12-02, B23)
    settled = f.state in ("confirmed", "auto_matched") or f.lookup == "all_rejected"
    if settled or (f.state == "unknown_model" and needs):
        return K.KEEP
    if f.state == "proposed":
        return K.PROPOSE  # always confirmed by the person; the earlier proposal is kept when the lookup lost it
    if not needs:
        return K.AUTO_ACCEPT  # legacy: left out of the confirmation, identified as AUTO_OK
    if f.lookup == "not_found":
        return K.ASK_MODEL
    if f.lookup == "wrong_generation":
        return K.ASK_GENERATION
    return K.PROPOSE


@pytest.mark.parametrize(
    "given", all_fact_sets(), ids=lambda f: f"{f.state}-{f.lookup}-{f.candidates}-{f.used}-{f.in_catalog}"
)
def test_total_and_equal_to_legacy(rules: ZenDecisionEngine, given: VersionFacts) -> None:
    assert rules.decide(VERSION_DECISION, given).value.verdict == legacy(given)


def fixture_table(resource: str) -> DecisionTable[VersionFacts, VersionDecision]:
    return DecisionTable(resource, "tests.core.rules.fixtures", resource, VersionFacts, VersionDecision)


@pytest.mark.parametrize(
    ("resource", "message"),
    [
        ("gaps.json", "no rule matched"),
        ("bad_output.json", "does not fit"),
        ("broken.json", "cannot load"),
    ],
)
def test_engine_is_fail_closed(resource: str, message: str) -> None:
    with pytest.raises(RuleError, match=message):
        ZenDecisionEngine().decide(fixture_table(resource), facts(state="unresolved"))
