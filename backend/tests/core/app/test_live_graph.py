"""The live turn graph (spec 019 §3.1, §3.2, steps 1a, 1b): the legacy graph assembled as an opaque fragment beside
the core's versions fragment;
the turn entry writes a fresh board; a resume leaves it alone."""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from automind.chat.dialog.graph import NODES, TERMINALS, contracted_nodes
from automind.core.app.board import TurnBoard
from automind.core.app.graph import BOARD, TurnGraph, build_graph, turn_pipeline
from automind.core.board import TurnInput
from automind.core.domain import case as domain_case
from automind.core.kernel import CaseId


def test_the_live_graph_has_every_legacy_node_and_the_cores_and_starts_at_load_case() -> None:
    g = build_graph().get_graph()
    legacy = {n.name for n in (*NODES, *contracted_nodes())}
    core = set(turn_pipeline().writers.values())  # the versions fragment and its seams (spec 019 1b)
    assert set(g.nodes) - {"__start__", "__end__"} == legacy | core and not legacy & core
    assert [e.target for e in g.edges if e.source == "__start__"] == ["load_case"]
    assert {e.source for e in g.edges if e.target == "__end__"} >= set(TERMINALS)


class Recorder:
    """A compiled graph stand-in: records what the turn entry hands it."""

    checkpointer: Any = None

    def __init__(self, before: dict[str, Any] | None = None) -> None:
        self.seen: list[Any] = []
        if before is not None:
            self.checkpointer, self.before = InMemorySaver(), before

    async def ainvoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        self.seen.append(input)
        return {}

    async def aget_state(self, config: Any, **kwargs: Any) -> Any:
        return type("Snapshot", (), {"values": self.before})()


CFG = {"configurable": {"thread_id": "chat-1"}}


async def test_a_new_turn_starts_from_a_board_with_only_the_turn() -> None:
    inner = Recorder(before={"language": "ru", BOARD: "the last turn's board"})
    await TurnGraph(inner).ainvoke({"chat_id": "chat-1", "turn_id": "t2", "user_text": "hi"}, CFG)
    board = inner.seen[0][BOARD]
    expected = TurnInput(chat_id="chat-1", turn_id="t2", case_id=CaseId("chat-1"), language="ru")
    assert board == TurnBoard(turn=expected)


async def test_the_presets_language_wins_and_a_first_turn_falls_back_to_the_legacy_default() -> None:
    inner = Recorder()
    await TurnGraph(inner).ainvoke({"chat_id": "c", "turn_id": "t", "preset": {"language": "es"}}, CFG)
    await TurnGraph(inner).ainvoke({"chat_id": "c", "turn_id": "t", "preset": None}, CFG)
    assert [i[BOARD].turn.language for i in inner.seen] == ["es", "en"]


async def test_a_resume_or_a_restart_passes_through() -> None:
    inner = Recorder()
    resume = Command(resume={"choice": "confirm"})
    await TurnGraph(inner).ainvoke(resume, CFG)
    await TurnGraph(inner).ainvoke(None, CFG)
    assert inner.seen == [resume, None]


def test_no_section_of_the_board_holds_a_case_type() -> None:
    """The board is the turn's process, never the truth about the case (spec 019 §3.2, SPEC.md §6)."""
    case_types = {getattr(domain_case, n) for n in domain_case.__all__}
    for section, tp in TurnBoard.sections().items():
        members = set(getattr(tp, "__args__", (tp,)))
        assert not members & case_types, f"section {section!r} holds a type of domain/case"
