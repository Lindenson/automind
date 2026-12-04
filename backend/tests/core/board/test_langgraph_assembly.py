"""The assembly on LangGraph with the board as a channel of a larger state (spec 019 §3.1, §3.2): the reference
slice runs beside an opaque legacy node, pauses, resumes, and the next turn starts from a fresh board."""

from __future__ import annotations

import operator
from enum import StrEnum
from typing import Annotated, TypedDict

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
from automind.core.domain.case import Case, VersionsConfirmed
from automind.core.features.version_confirmation import routes as versions
from automind.core.features.version_confirmation.dto import ConfirmVersions
from automind.core.kernel import ContractError
from tests.core.conftest import CASE, SPORTAGE, TUCSON, found, two_cars

CATALOGUE = {("Hyundai", "Tucson"): found("t1", "t2"), ("Kia", "Sportage"): found("s1")}


class Leg(StrEnum):
    DONE = "done"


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
        ("legacy", Leg.DONE): None,
    }
    a = assemble([versions.FRAGMENT, legacy], links, ("versions", "start"), pipe, ["turn", "action"])
    g = StateGraph(LegacyState)
    add_assembly(g, a, pipe, TurnBoard, channel="board")
    g.add_node("assess", assess)  # the opaque fragment's own node, wired by its owner
    assert a.opaque_exits == {"legacy": {Leg.DONE: None}}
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
        ("legacy", Back.AGAIN): ("versions", "start"),
        ("legacy", Back.DONE): None,
    }
    a = assemble([versions.FRAGMENT, legacy], links, ("versions", "start"), pipe, ["turn", "action"])
    assert a.passes == {"prepare_variants": frozenset({"versions_card", "versions_reply", "versions_answered"})}
    g = StateGraph(LegacyState)
    add_assembly(g, a, pipe, TurnBoard, channel="board")
    g.add_node("assess", assess)
    g.add_node("reread", reread)
    exits = a.opaque_exits["legacy"]
    assert exits == {Back.AGAIN: "prepare_variants", Back.DONE: None}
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


def test_sections_merge_into_the_board_and_a_whole_board_replaces_it() -> None:
    first = board("t1")
    assert merge_board(first, board("t2")).turn.turn_id == "t2"
    assert merge_board(first, {"versions_card": None}) == first
    with pytest.raises(ContractError, match="before the turn entry"):
        merge_board(None, {"versions_card": None})
