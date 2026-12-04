"""The version decision table (`version_decision.json`): every row is reached, the table decides every possible fact
set, it agrees with the legacy behaviour it replaces, and the engine is fail-closed."""

from __future__ import annotations

import itertools
import json
from importlib.resources import files

import pytest
from pydantic import ValidationError

from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import VersionDecision, VersionFacts, VersionVerdict
from automind.core.features.version_confirmation.rules import VERSION_DECISION
from automind.core.kernel import CarKey, RuleError
from automind.core.ports import DecisionTable

K = VersionVerdict


def facts(
    state: str = "unresolved",
    lookup: str = "found",
    candidates: int = 1,
    used: bool = False,
    in_catalog: bool = True,
) -> VersionFacts:
    """Facts whose `lead` follows the count: none, single, or narrow for several (no clear winner)."""
    lead = "none" if candidates == 0 else "single" if candidates == 1 else "narrow"
    return VersionFacts.model_validate(
        {
            "car": CarKey("c"),
            "state": state,
            "lookup": lookup,
            "candidates": candidates,
            "lead": lead,
            "used": used,
            "in_catalog": in_catalog,
        }
    )


def led(f: VersionFacts, lead: str) -> VersionFacts:
    """`f` with another lead, checked by the facts model."""
    return VersionFacts.model_validate({**f.model_dump(), "lead": lead})


def said(f: VersionFacts, stated: str) -> VersionFacts:
    """`f` with what the person said exactly (plan-1b 3b), checked by the facts model."""
    return VersionFacts.model_validate({**f.model_dump(), "stated": stated})


# row id → (facts that reach it, verdict). One line per row of the table: a new row needs a new line here.
GOLDEN = {
    "settled-confirmed": (facts(state="confirmed", candidates=3), K.KEEP),
    "settled-auto": (facts(state="auto_matched"), K.KEEP),
    "declined": (facts(state="declined", candidates=3, used=True), K.KEEP),
    "picked": (said(facts(used=True), "picked"), K.CONFIRM),
    "delegated": (said(facts(candidates=3, used=True), "delegated"), K.CONFIRM),
    "named-version": (said(facts(), "version"), K.PROPOSE),
    "unknown-now-found": (led(facts(state="unknown_model", candidates=4), "clear"), K.AUTO_ACCEPT),
    "settled-unknown": (facts(state="unknown_model", lookup="not_found", candidates=0, in_catalog=False), K.KEEP),
    "all-rejected": (facts(lookup="all_rejected", candidates=0, in_catalog=False), K.KEEP),
    "asked-again": (facts(state="proposed", lookup="not_found", candidates=0, in_catalog=False), K.PROPOSE),
    "no-such-model": (facts(lookup="not_found", candidates=0, in_catalog=False), K.ASK_MODEL),
    "wrong-generation": (facts(lookup="wrong_generation", candidates=0, in_catalog=False), K.ASK_GENERATION),
    "ambiguous": (facts(candidates=3), K.PROPOSE),
    "used-car": (facts(used=True), K.PROPOSE),
    "outside-catalogue": (facts(in_catalog=False), K.PROPOSE),
    "only-fit": (led(facts(candidates=3), "clear"), K.AUTO_ACCEPT),
}


def table_rows() -> list[str]:
    jdm = json.loads(files(VERSION_DECISION.package).joinpath(VERSION_DECISION.resource).read_text())
    return [r["_id"] for n in jdm["nodes"] if n["type"] == "decisionTableNode" for r in n["content"]["rules"]]


def test_every_row_has_a_golden_case() -> None:
    assert sorted(GOLDEN) == sorted(table_rows())


def test_no_dead_rows(rules: ZenDecisionEngine) -> None:
    """Every row is the first match somewhere on the grid; a row shadowed everywhere has a lying golden (C4)."""
    first = {rules.decide(VERSION_DECISION, f).trace.rule for f in all_fact_sets()}
    assert first == set(table_rows())


@pytest.mark.parametrize("row", GOLDEN)
def test_golden_row(rules: ZenDecisionEngine, row: str) -> None:
    given, verdict = GOLDEN[row]
    decided = rules.decide(VERSION_DECISION, given)
    assert (decided.value.verdict, decided.trace.rule) == (verdict, row)


def all_fact_sets() -> list[VersionFacts]:
    """The grid: every combination of fact values the facts model accepts (its refusals are written in
    `VersionFacts`, never here; spec 019 C4)."""
    out = []
    for state, lookup, n, lead, used, cat, stated in itertools.product(
        ["unresolved", "declined", "proposed", "auto_matched", "confirmed", "unknown_model"],
        ["found", "not_found", "wrong_generation", "all_rejected"],
        [0, 1, 2, 5],
        ["none", "single", "clear", "narrow"],
        [False, True],
        [False, True],
        ["none", "version", "picked", "delegated"],
    ):
        try:
            out.append(said(led(facts(state, lookup, n, used, cat), lead), stated))
        except ValidationError:
            continue
    return out


def s0_fact_sets() -> list[VersionFacts]:
    """The part of the grid the legacy S0 path (assess → policy → `prepare_variants`) can meet: nothing said
    exactly, nothing declined. The rest the legacy code decided elsewhere (picks, "choose for me", a version chip,
    "skip"); `legacy` below copies those decisions."""
    return [f for f in all_fact_sets() if f.stated == "none" and f.state != "declined"]


def legacy(f: VersionFacts) -> VersionVerdict:
    """The behaviour being replaced: `dialog/policy/rules/confirm.needs_confirmation` deciding which cars go to
    `prepare_variants`, then `prepare_variants` (catalogue → resolver → GenerationMismatch / UnknownModel). Before
    them: a pick in the ladder and "choose for me" wrote CONFIRMED (`version_writes.pick`, `propose_found`; the one
    catalogue row of a new car was taken AUTO_OK instead), a version chip wrote PROPOSED; "skip" left UNRESOLVED."""
    if f.state == "declined":
        f = f.model_copy(update={"state": "unresolved"})
    if (exactly := legacy_said(f)) is not None:
        return exactly
    if f.lookup == "all_rejected":  # legacy's S0 path never filters rejections: it sees the one rejected version
        f = facts(f.state, "found", 1, f.used, in_catalog=True)
    # legacy's `candidates` was the fuzzy rank's verdict: one row when a row clearly wins (lead single or clear)
    needs = f.lead not in ("single", "clear") or f.used or not f.in_catalog
    # legacy `auto_resolve` does not exclude UNKNOWN_MODEL: its only fitting new car is taken (owner, 2026-12-01)
    if f.state in ("confirmed", "auto_matched") or (f.state == "unknown_model" and needs):
        return K.KEEP
    if f.state == "proposed":
        return K.PROPOSE  # always confirmed by the person; the earlier proposal is kept when the lookup lost it
    if not needs:
        return K.AUTO_ACCEPT  # legacy: left out of the confirmation, identified as AUTO_OK
    if f.lookup == "not_found":
        return K.ASK_MODEL
    return K.ASK_GENERATION if f.lookup == "wrong_generation" else K.PROPOSE


def legacy_said(f: VersionFacts) -> VersionVerdict | None:
    """What legacy wrote before the policy when the person said the version exactly; None: nothing said, or the car
    already settled."""
    if f.state in ("confirmed", "auto_matched") or f.stated == "none":
        return None
    if f.stated == "delegated" and f.lead in ("single", "clear") and not f.used and f.in_catalog:
        return K.AUTO_ACCEPT
    return K.PROPOSE if f.stated == "version" else K.CONFIRM


def point_id(f: VersionFacts) -> str:
    return f"{f.state}-{f.lookup}-{f.candidates}-{f.lead}-{f.used}-{f.in_catalog}-{f.stated}"


# grid point → why the table differs from the legacy behaviour (spec 018 §G, T401); each one decided by the owner.
# `all_rejected`: the catalogue holds one version and the person rejected it. Legacy's S0 path never filters
# rejections, so it takes or offers that version again; the core keeps the car for a clarifying question
# (owner 2026-12-02, row `all-rejected`; the question itself is B23, slice S1). Checked here against the copy of the
# legacy rules and in the characterization against the real legacy code.
REJECTED_AGAIN = "legacy offers or takes the rejected version again; the core keeps the car (row all-rejected, B23)"
KNOWN_DIFFERENCES: dict[str, str] = {
    "unresolved-all_rejected-0-none-False-False-none": REJECTED_AGAIN,
    "unresolved-all_rejected-0-none-True-False-none": REJECTED_AGAIN,
    "proposed-all_rejected-0-none-False-False-none": REJECTED_AGAIN,
    "proposed-all_rejected-0-none-True-False-none": REJECTED_AGAIN,
    "unknown_model-all_rejected-0-none-False-False-none": REJECTED_AGAIN,
}
# plan-1b 3d (owner 2026-12-04): legacy offered a skipped car again on the next message; the core waits until the
# person says something new about it ("tell me which exact versions you mean")
SKIPPED = "legacy offers the skipped versions again; the core keeps a declined car until it changes (3d)"
# plan-1b 3b: "choose for me" in the ladder; legacy took the one catalogue row of a new car AUTO_OK, the core
# confirms it with the basis ASSUMED (the person did choose, by letting us)
DELEGATED = "legacy took the one row AUTO_OK after choose for me; the core confirms it, basis ASSUMED (3b)"


def known_difference(f: VersionFacts) -> str | None:
    """Why the table differs from the legacy behaviour at `f` (owner-decided), None where they must agree."""
    if point_id(f) in KNOWN_DIFFERENCES:
        return KNOWN_DIFFERENCES[point_id(f)]
    if f.state == "declined" and legacy(f) is not K.KEEP:
        return SKIPPED
    if f.stated == "delegated" and legacy(f) is K.AUTO_ACCEPT:
        return DELEGATED
    return None


@pytest.mark.parametrize("given", all_fact_sets(), ids=point_id)
def test_total_and_equal_to_legacy(rules: ZenDecisionEngine, given: VersionFacts) -> None:
    table, old = rules.decide(VERSION_DECISION, given).value.verdict, legacy(given)
    if known_difference(given) is not None:
        assert table != old, f"listed as a difference but equal: {point_id(given)}"
    else:
        assert table == old, f"{point_id(given)}: table {table}, legacy {old}"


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
