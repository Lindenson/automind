"""`situation_from` (spec 015 T211, T213): the facts of a pass from the turn state, the estimate rounded half-up to
the cent, and one error per broken invariant beside a situation built as before."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

import pytest

from automind.chat.dialog.policy import situation_from
from automind.chat.dialog.policy.goals import lead
from automind.chat.domain.case import Approval, CaseCar, CaseFile
from automind.chat.domain.decision import CarState, RequestKind, ResearchStatus
from automind.chat.domain.understanding.intent import Goal, GoalKind, Intent, IntentSource
from automind.shared.contracts.json import JsonObject

FRESH: JsonObject = {"state": CarState(in_catalog=True, data_fresh=True).model_dump()}


@dataclass
class Facts:
    """A `PolicyIn` stand-in: the case at version 3 with car#1 assessed on it."""

    request_kind: RequestKind | None = "compare"
    assessments: dict[str, JsonObject] = field(default_factory=lambda: {"car#1": FRESH})
    assessed_version: int | None = 3
    cost_estimate: float | None = None
    research_plan: JsonObject | None = None
    research_declined: bool | None = None
    research_done: bool | None = None
    case_changed: bool | None = True
    feasibility_pending: bool | None = None
    intent: JsonObject | None = None
    language: str | None = "ru"
    versions_done: list[str] = field(default_factory=list)


def _case(*keys: str) -> CaseFile:
    return CaseFile(cars=[CaseCar(key=k, request_text=k) for k in keys or ("car#1",)])


def _read(facts: Facts, case: CaseFile | None = None, version: int = 3):  # noqa: ANN202
    return situation_from(facts, case=case or _case(), case_version=version, last_fingerprint="fp", pass_no=2)


def test_the_facts_of_a_consistent_pass() -> None:
    read = _read(Facts(research_done=True, feasibility_pending=True))
    s = read.situation
    assert read.errors == ()
    assert s.car("car#1").data_fresh and s.pass_no == 2 and s.last_fingerprint == "fp"
    assert s.research is ResearchStatus.DONE and s.feasibility_pending and lead(s.intent) is GoalKind.COMPARE
    assert s.intent.source is IntentSource.TEXT and s.intent.language == "ru"


def test_the_understanding_s_intent_is_read_before_the_request() -> None:
    """Spec 013 T041: typed words the understanding decided carry their intent; the request is the old path's."""
    said = Intent(source=IntentSource.TEXT, language="ru", goals=[Goal(kind=GoalKind.STOP)])
    s = _read(Facts(intent=said.model_dump(mode="json"))).situation
    assert s.intent == said


@pytest.mark.parametrize(
    ("request_kind", "source"), [("rescore", IntentSource.UI), ("report_saved", IntentSource.SYSTEM)]
)
def test_a_button_and_the_system_keep_their_source(request_kind: RequestKind, source: IntentSource) -> None:
    s = _read(Facts(request_kind=request_kind)).situation
    assert s.intent.source is source and not s.intent.goals


@pytest.mark.parametrize(("estimate", "eur"), [(None, None), (0.304, "0.30"), (0.305, "0.31"), (1.0, "1.00")])
def test_the_estimate_is_rounded_half_up_to_the_cent(estimate: float | None, eur: str | None) -> None:
    s = _read(Facts(cost_estimate=estimate)).situation
    assert s.cost_estimate_eur == (None if eur is None else Decimal(eur))


def test_a_case_car_without_an_assessment_is_an_error_and_gets_empty_facts() -> None:
    read = _read(Facts(), _case("car#1", "car#2"))
    assert [e.field for e in read.errors] == ["cars"] and "car#2" in str(read.errors[0])
    assert read.situation.car("car#2") == read.situation.car("car#2").of("car#2", CarState())


def test_an_assessment_of_a_car_the_case_does_not_have_is_an_error() -> None:
    read = _read(Facts(assessments={"car#1": FRESH, "car#9": FRESH}))
    assert [e.field for e in read.errors] == ["cars"] and "car#9" in str(read.errors[0])
    assert [f.key for f in read.situation.cars] == ["car#1"]


@pytest.mark.parametrize("assessed", [None, 2])
def test_cars_assessed_on_another_case_version_are_an_error(assessed: int | None) -> None:
    read = _read(Facts(assessed_version=assessed))
    assert [e.field for e in read.errors] == ["assessed_version"]


PLAN = "x:price|x:specs"
APPROVED = Approval(plan_key=PLAN, max_eur=Decimal("0.50"))


@pytest.mark.parametrize(("approval", "key", "estimate", "declined", "done", "status"), [
    (None, "", None, False, False, ResearchStatus.NOT_NEEDED),
    (None, PLAN, 0.5, False, False, ResearchStatus.PENDING),
    (APPROVED, PLAN, 0.5, False, False, ResearchStatus.APPROVED),
    (APPROVED, "x:price", 0.2, False, False, ResearchStatus.APPROVED),  # what a round left of the approved plan
    (APPROVED, PLAN, 0.51, False, False, ResearchStatus.PENDING),  # dearer than the yes
    (APPROVED, f"{PLAN}|y:price", 0.5, False, False, ResearchStatus.PENDING),  # a car added after the yes (B2)
    (APPROVED, PLAN, 0.5, True, False, ResearchStatus.DECLINED),
    (APPROVED, PLAN, 0.5, True, True, ResearchStatus.DONE),
])  # fmt: skip
def test_research_status_binds_the_yes_to_the_plan_and_the_sum(
    approval: Approval | None, key: str, estimate: float | None, declined: bool, done: bool, status: ResearchStatus
) -> None:
    """Spec 018 T303 (B2): a yes on the case covers only its plan's jobs (or fewer) at no more than its sum."""
    case = _case()
    case.approval = approval
    facts = Facts(research_plan={"key": key}, cost_estimate=estimate, research_declined=declined, research_done=done)
    assert _read(facts, case).situation.research is status
