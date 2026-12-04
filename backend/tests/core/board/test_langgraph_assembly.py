"""The assembly on LangGraph with the board as a channel of a larger state (spec 019 §3.1, §3.2): the reference
slice runs beside an opaque legacy node, pauses, resumes, and the next turn starts from a fresh board. The legacy
graph also enters the slice with a typed answer to its card (`typed`) and with the intake card's yes (`confirm`)."""

from __future__ import annotations

import operator
from enum import StrEnum
from typing import Annotated, Literal, TypedDict

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import Command

from automind.core.adapters.langgraph import LangGraphWait, add_assembly, board_serde, merge_board
from automind.core.adapters.memory import InMemoryCases, StaticCatalogue
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.app.board import TurnBoard
from automind.core.app.wiring import container, pipeline
from automind.core.board import Opaque, TurnInput, assemble
from automind.core.domain.case import Case, Confirmed, Declined, NeedsReading, VersionsConfirmed, VersionsSkipped
from automind.core.features.version_confirmation import routes as versions
from automind.core.features.version_confirmation.dto import ConfirmVersions, VersionsTyped
from automind.core.kernel import ContractError
from tests.core.conftest import CASE, SPORTAGE, TUCSON, found, two_cars

CATALOGUE = {("Hyundai", "Tucson"): found("t1", "t2"), ("Kia", "Sportage"): found("s1")}


class Leg(StrEnum):
    TYPED = "typed"
    CONFIRM = "confirm"
    DONE = "done"


GIVEN = ["turn", "action", "versions_typed"]  # in the live graph a seam writes `versions_typed` (spec 019 3a)
LEGACY_ENTERS = {"typed": "apply_typed", "confirm": "confirm_cars"}


class LegacyState(TypedDict, total=False):
    board: Annotated[TurnBoard, merge_board]
    trail: Annotated[list[str], operator.add]


class CountingCases(InMemoryCases):
    saves = 0

    async def save(self, case: Case) -> Case:
        self.saves += 1
        return await super().save(case)


async def assess(state: LegacyState) -> LegacyState:
    return {"trail": ["assess"]}


def board(turn_id: str) -> TurnBoard:
    return TurnBoard(
        turn=TurnInput(chat_id="chat", turn_id=turn_id, case_id=CASE, language="ru"),
        action=ConfirmVersions(cars=(TUCSON, SPORTAGE)),
    )


def setup():  # type: ignore[no-untyped-def]
    cases = CountingCases(two_cars(used=True))
    pipe = pipeline(container(cases, StaticCatalogue(CATALOGUE), ZenDecisionEngine(), LangGraphWait()))
    legacy = Opaque(name="legacy", exits=Leg, entries={"assess": "assess"})
    links = {
        ("versions", versions.Exit.ASSESS): ("legacy", "assess"),
        ("versions", versions.Exit.REREAD): None,
        ("versions", versions.Exit.END): None,
        ("versions", versions.Exit.SKIPPED): None,
        ("legacy", Leg.TYPED): ("versions", "typed"),
        ("legacy", Leg.CONFIRM): ("versions", "confirm"),
        ("legacy", Leg.DONE): None,
    }
    a = assemble([versions.FRAGMENT, legacy], links, ("versions", "start"), pipe, GIVEN)
    g = StateGraph(LegacyState)
    add_assembly(g, a, pipe, TurnBoard, channel="board")
    g.add_node("assess", assess)  # the opaque fragment's own node, wired by its owner
    assert a.opaque_exits == {"legacy": {Leg.TYPED: "apply_typed", Leg.CONFIRM: "confirm_cars", Leg.DONE: None}}
    g.add_edge("assess", END)
    graph = g.compile(checkpointer=InMemorySaver(serde=board_serde(TurnBoard)))
    return cases, graph, {"configurable": {"thread_id": "chat"}}


async def test_the_slice_runs_in_a_channel_and_leaves_into_the_legacy_graph() -> None:
    cases, graph, cfg = setup()
    paused = await graph.ainvoke({"board": board("t1")}, cfg)
    assert paused["__interrupt__"][0].value["feature"] == "version_confirmation"
    assert cases.saves == 1  # the proposal
    done = await graph.ainvoke(Command(resume={"button": "option:car1:t2"}), cfg)
    assert done["board"].versions_answered.outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done["trail"] == ["assess"]
    assert cases.saves == 2  # the WAIT ran twice (pause, resume) and wrote nothing


async def test_the_next_turn_starts_from_a_fresh_board() -> None:
    cases, graph, cfg = setup()
    await graph.ainvoke({"board": board("t1")}, cfg)
    await graph.ainvoke(Command(resume={"button": "option:car1:t2"}), cfg)
    second = await graph.ainvoke({"board": board("t2")}, cfg)
    assert second["board"].turn.turn_id == "t2" and second["board"].versions_reply is None


class Back(StrEnum):
    AGAIN = "again"
    TYPED = "typed"
    CONFIRM = "confirm"
    DONE = "done"


async def reread(state: LegacyState) -> LegacyState:
    return {"trail": ["reread"]}


def looping():  # type: ignore[no-untyped-def]
    """Typed words on the card are read again by the legacy graph, which sends the turn back into the fragment."""
    cases = CountingCases(two_cars(used=True))
    pipe = pipeline(container(cases, StaticCatalogue(CATALOGUE), ZenDecisionEngine(), LangGraphWait()))
    legacy = Opaque(name="legacy", exits=Back, entries={"assess": "assess", "reread": "reread"})
    links = {
        ("versions", versions.Exit.ASSESS): ("legacy", "assess"),
        ("versions", versions.Exit.REREAD): ("legacy", "reread"),
        ("versions", versions.Exit.END): None,
        ("versions", versions.Exit.SKIPPED): None,
        ("legacy", Back.AGAIN): ("versions", "start"),
        ("legacy", Back.TYPED): ("versions", "typed"),
        ("legacy", Back.CONFIRM): ("versions", "confirm"),
        ("legacy", Back.DONE): None,
    }
    a = assemble([versions.FRAGMENT, legacy], links, ("versions", "start"), pipe, GIVEN)
    sections = frozenset({"versions_card", "versions_reply", "versions_answered", "typed_answered", "cars_confirmed"})
    assert a.passes == dict.fromkeys(("prepare_variants", *LEGACY_ENTERS.values()), sections)
    g = StateGraph(LegacyState)
    add_assembly(g, a, pipe, TurnBoard, channel="board")
    g.add_node("assess", assess)
    g.add_node("reread", reread)
    exits = a.opaque_exits["legacy"]
    assert exits == {Back.AGAIN: "prepare_variants", **{Back(k): v for k, v in LEGACY_ENTERS.items()}, Back.DONE: None}
    g.add_edge("reread", "prepare_variants")
    g.add_edge("assess", END)
    graph = g.compile(checkpointer=InMemorySaver(serde=board_serde(TurnBoard)))
    return cases, graph, {"configurable": {"thread_id": "chat"}}


async def test_a_second_pass_in_the_same_turn_starts_from_the_fragments_sections_reset() -> None:
    cases, graph, cfg = looping()
    await graph.ainvoke({"board": board("t1")}, cfg)
    again = await graph.ainvoke(Command(resume={"text": "нет, дизель"}), cfg)  # read again → a new pass, a new card
    assert again["trail"] == ["reread"] and again["__interrupt__"][0].value["feature"] == "version_confirmation"
    state = (await graph.aget_state(cfg)).values["board"]
    assert state.versions_reply is None and state.versions_answered is None and state.turn.turn_id == "t1"
    done = await graph.ainvoke(Command(resume={"button": "option:car1:t2"}), cfg)
    assert done["board"].versions_answered.outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done["trail"] == ["reread", "assess"]


def typing(answer: Literal["yes", "choose_for_me", "no"] = "yes"):
    """The legacy graph reads typed words on the card as `answer` (the interpreter named it), writes `versions_typed`
    with the question open when it read them, and enters the slice by `typed`."""
    cases = CountingCases(two_cars(used=True))
    pipe = pipeline(container(cases, StaticCatalogue(CATALOGUE), ZenDecisionEngine(), LangGraphWait()))
    legacy = Opaque(name="legacy", exits=Back, entries={"assess": "assess", "reread": "reread"})
    links = {
        ("versions", versions.Exit.ASSESS): ("legacy", "assess"),
        ("versions", versions.Exit.REREAD): ("legacy", "reread"),
        ("versions", versions.Exit.END): None,
        ("versions", versions.Exit.SKIPPED): None,
        ("legacy", Back.AGAIN): ("versions", "start"),
        ("legacy", Back.TYPED): ("versions", "typed"),
        ("legacy", Back.CONFIRM): ("versions", "confirm"),
        ("legacy", Back.DONE): None,
    }
    a = assemble([versions.FRAGMENT, legacy], links, ("versions", "start"), pipe, GIVEN)
    g = StateGraph(LegacyState)
    add_assembly(g, a, pipe, TurnBoard, channel="board")

    async def read_yes(state: LegacyState) -> dict[str, object]:
        answered = state["board"].versions_answered
        assert answered is not None and isinstance(answered.outcome, NeedsReading)
        typed = VersionsTyped(question=answered.outcome.question, answer=answer)
        return {"trail": ["reread"], "board": {"versions_typed": typed}}

    g.add_node("assess", assess)
    g.add_node("reread", read_yes)
    g.add_edge("reread", a.opaque_exits["legacy"][Back.TYPED])
    g.add_edge("assess", END)
    graph = g.compile(checkpointer=InMemorySaver(serde=board_serde(TurnBoard)))
    return cases, graph, {"configurable": {"thread_id": "chat"}}


async def test_a_typed_yes_enters_by_typed_and_confirms_the_open_question() -> None:
    cases, graph, cfg = typing()
    await graph.ainvoke({"board": board("t1")}, cfg)
    done = await graph.ainvoke(Command(resume={"text": "да, верно"}), cfg)
    assert done["trail"] == ["reread", "assess"]
    assert done["board"].typed_answered.outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done["board"].versions_answered is None  # the typed entry started a new pass
    assert isinstance((await cases.load(CASE)).car(TUCSON).version, Confirmed)


async def test_a_typed_no_declines_like_the_button_and_leaves_skipped() -> None:
    cases, graph, cfg = typing("no")
    await graph.ainvoke({"board": board("t1")}, cfg)
    done = await graph.ainvoke(Command(resume={"text": "нет"}), cfg)
    assert done["trail"] == ["reread"]  # SKIPPED ends the turn here; the live graph says `variants_skipped`
    assert done["board"].typed_answered.outcome == VersionsSkipped()
    assert all(c.version == Declined() for c in (await cases.load(CASE)).cars)


def test_sections_merge_into_the_board_and_a_whole_board_replaces_it() -> None:
    first = board("t1")
    assert merge_board(first, board("t2")).turn.turn_id == "t2"
    assert merge_board(first, {"versions_card": None}) == first
    with pytest.raises(ContractError, match="before the turn entry"):
        merge_board(None, {"versions_card": None})
