"""Understanding nodes: load_case → interpret (the interpretation service: model or code) → apply_delta (code) →
assess (the assessment service: catalogue, research plan, cost); the policy follows (nodes/policy.py)."""

from __future__ import annotations

from langgraph.runtime import get_runtime

from automind.chat.application.services.assessment import AssessmentService, CarsAssessed, PlanRequest
from automind.chat.application.services.interpretation.contracts import Interpretation
from automind.chat.application.services.interpretation.service import ApplyRequest, InterpretationService
from automind.chat.dialog.context import ctx, current_year, history, intake_log
from automind.chat.dialog.contract import Retry, node
from automind.chat.dialog.nodes.understand_io import (
    ApplyDeltaIn,
    ApplyDeltaOut,
    AssessIn,
    AssessOut,
    InterpretIn,
    InterpretOut,
    LoadCaseIn,
    LoadCaseOut,
)
from automind.chat.dialog.phrases import t
from automind.chat.dialog.report_wording import WORDING
from automind.chat.dialog.state import PER_TURN_RESET, TurnState
from automind.chat.dialog.turn.context import TurnContext
from automind.chat.dialog.understanding_shadow import read_with_shadow
from automind.chat.domain.case import CaseFile, core_projection
from automind.chat.domain.decision import RequestKind
from automind.shared.messages import say


@node("load_case", reads=LoadCaseIn, writes=LoadCaseOut)
async def load_case_node(inp: LoadCaseIn, c: TurnContext) -> LoadCaseOut:
    """The start of a turn: the turn's ids and the case version, every per-turn key reset."""
    version = await c.case_version()
    await c.status("understanding", say("status.understanding", inp.language))
    return LoadCaseOut.model_validate({**PER_TURN_RESET, "chat_id": c.chat_id, "turn_id": c.turn_id,
                                       "case_version": version})  # fmt: skip


@node("interpret", reads=InterpretIn, writes=InterpretOut, retry=Retry.PROVIDER)
async def interpret_node(inp: InterpretIn, c: TurnContext) -> InterpretOut:
    """The message read into an interpretation (the interpretation service), or a question asked back; spec 013
    S3: the new understanding runs beside it in the shadow and is recorded (`understanding_shadow`)."""
    case, hist, text = await c.case(), await history(c), inp.user_text or ""
    reading = await read_with_shadow(c, case, hist, text, inp.preset,
                                     lambda: _service(c).read(case, hist, text, inp.preset))  # fmt: skip
    return InterpretOut.from_reading(reading, t(reading.ask, reading.language or inp.language) if reading.ask else "")


@node("apply_delta", reads=ApplyDeltaIn, writes=ApplyDeltaOut)
async def apply_delta_node(inp: ApplyDeltaIn, c: TurnContext) -> ApplyDeltaOut:
    """The interpretation applied to the case by code; the case is saved when something changed."""
    case = await c.case()
    i = Interpretation.model_validate(inp.interpretation)
    edit = (inp.preset or {}).get("kind") == "car_edit"  # the edit's label is not the person's words
    text = "" if edit else inp.user_text or ""
    option = (inp.preset or {}).get("option_id")  # spec 013 T013: a tapped chip's id
    applied = _service(c).apply(ApplyRequest(case, i, text, bool(inp.picked), current_year(c), option))
    if applied.ask is not None:  # the request stays the interpretation's (applied.request is i.request here)
        return ApplyDeltaOut(action="ASK", done=True, reply_text=t(applied.ask, i.language),
                             request_kind=applied.request)  # fmt: skip
    if applied.saved:
        await c.save_case(applied.case, applied.changes)
    return ApplyDeltaOut.from_applied(applied)


@node("assess", reads=AssessIn, writes=AssessOut)
async def assess_node(inp: AssessIn, c: TurnContext) -> AssessOut:
    """The case's cars assessed (the case saved when that changed it), then the research plan and its cost."""
    case = await c.case()
    service = AssessmentService(c.ports.ref, c.ports.research, c.ports.estimator, c.ports.clock, WORDING,
                                c.ports.market_facts, c.ports.feasibility)  # fmt: skip
    cars = await service.cars(case, current_year(c))
    if cars.changes:
        await c.save_case(case, cars.changes)
    planned = await service.plan(_plan_request(inp, case, cars))
    return AssessOut.from_planned(planned, inp.notices, assessed_version=await c.case_version())


def route_after_interpret(state: TurnState) -> str:
    return "end" if state.get("done") else "apply_delta"


def route_after_apply(state: TurnState) -> str:
    return "end" if state.get("done") else "assess"


TYPED_ANSWERS: frozenset[RequestKind] = frozenset({"confirm_yes", "choose_for_me", "confirm_no"})


async def route_after_identify(state: TurnState) -> str:
    """`typed` when the words answer the open versions card (the interpreter named them a yes, a "choose for me" or
    a no, and the projection's versions question is pending): the core takes the answer (spec 019 3a); else assess."""
    if state.get("request_kind") not in TYPED_ANSWERS:
        return "assess"
    pending = (await ctx(get_runtime(TurnContext)).case()).pending
    return "typed" if pending is not None and pending.kind == core_projection.PENDING_KIND else "assess"


def _service(c: TurnContext) -> InterpretationService:
    return InterpretationService(c.ports.llm, c.ports.ref, WORDING, intake_log(c))


def _plan_request(inp: AssessIn, case: CaseFile, cars: CarsAssessed) -> PlanRequest:
    """What to plan: "find it" or a critique researches more (once a turn), for the cars and areas it names."""
    interp = inp.interpretation or {}
    more = inp.request_kind in ("research_more", "critique") and not inp.research_done
    return PlanRequest(
        case, cars.assessments, research_more=more, focus=tuple(interp.get("focus_cars") or []),
        areas=tuple(interp.get("focus_areas") or []), shown=frozenset(n["text"] for n in inp.notices),
        checked=inp.feasibility, language=inp.language,
    )  # fmt: skip
