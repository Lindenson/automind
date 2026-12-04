"""The reference slice on LangGraph, assembled from its fragment: card → interrupt → answer → case changed, through
the real pipeline."""

from __future__ import annotations

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph
from langgraph.types import Command

from automind.core.adapters.langgraph import LangGraphWait, add_assembly, board_serde
from automind.core.adapters.memory import InMemoryCases, StaticCatalogue
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.app.board import TurnBoard
from automind.core.app.wiring import container, pipeline
from automind.core.board import Pipeline, TurnInput, assemble
from automind.core.domain.case import CarDropped, Confirmed, NeedsReading, Proposed, VersionsConfirmed
from automind.core.features.version_confirmation import routes as versions
from automind.core.features.version_confirmation.dto import ConfirmVersions
from tests.core.conftest import CASE, SPORTAGE, TUCSON, found, two_cars

CATALOGUE = {("Hyundai", "Tucson"): found("t1", "t2"), ("Kia", "Sportage"): found("s1")}


def slice_graph(pipe: Pipeline, saver: InMemorySaver):  # type: ignore[no-untyped-def]
    """The reference slice alone, the board as the whole state; every exit ends the turn."""
    ends = {("versions", e): None for e in versions.Exit}
    assembly = assemble([versions.FRAGMENT], ends, ("versions", "start"), pipe, ["turn", "action"])
    g = StateGraph(TurnBoard)
    add_assembly(g, assembly, pipe, TurnBoard)
    return g.compile(checkpointer=saver)


def setup(used: bool = True):  # type: ignore[no-untyped-def]
    cases = InMemoryCases(two_cars(used=used))
    deps = container(cases, StaticCatalogue(CATALOGUE), ZenDecisionEngine(), LangGraphWait())
    graph = slice_graph(pipeline(deps), InMemorySaver(serde=board_serde(TurnBoard)))
    start = TurnBoard(
        turn=TurnInput(chat_id="chat", turn_id="t1", case_id=CASE, language="ru"),
        action=ConfirmVersions(cars=(TUCSON, SPORTAGE)),
    )
    return cases, graph, start, {"configurable": {"thread_id": "chat"}}


async def test_card_pause_answer() -> None:
    cases, graph, start, cfg = setup()
    paused = await graph.ainvoke(start, cfg)
    card = paused["__interrupt__"][0].value
    assert card["feature"] == "version_confirmation" and len(card["lines"]) == 2
    done = await graph.ainvoke(Command(resume={"button": "option:car1:t2"}), cfg)
    assert done["versions_answered"].outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    stored = await cases.load(CASE)
    assert stored.car(TUCSON).version.variant.id == "t2"  # type: ignore[union-attr]
    assert isinstance(stored.car(SPORTAGE).version, Confirmed)


async def test_typed_words_leave_the_question_open() -> None:
    cases, graph, start, cfg = setup()
    await graph.ainvoke(start, cfg)
    done = await graph.ainvoke(Command(resume={"text": "а есть дизель?"}), cfg)
    assert isinstance(done["versions_answered"].outcome, NeedsReading)
    assert isinstance((await cases.load(CASE)).car(TUCSON).version, Proposed)


async def test_remove_a_car() -> None:
    cases, graph, start, cfg = setup()
    await graph.ainvoke(start, cfg)
    done = await graph.ainvoke(Command(resume={"button": "remove:car1"}), cfg)
    assert done["versions_answered"].outcome == CarDropped(car=TUCSON)
    assert [c.key for c in (await cases.load(CASE)).cars] == [SPORTAGE]
