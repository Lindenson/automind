"""Seams (spec 019 §3.3): nodes that read fields of the outer state besides the board, or write one of them instead
of a section. Bound and checked like any node; run on LangGraph only with the board as a channel of that state."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, TypedDict

import pytest
from langgraph.graph import END, StateGraph

from automind.core.adapters.langgraph import add_assembly, merge_board
from automind.core.app.board import TurnBoard
from automind.core.board import Fragment, NodeKind, Opaque, Pipeline, Route, TurnInput, assemble, node
from automind.core.features.version_confirmation.dto import ConfirmVersions
from automind.core.kernel import CarKey, CaseId, ContractError

TURN = TurnInput(chat_id="c", turn_id="t", case_id=CaseId("k"), language="ru")
OUTSIDE: dict[str, object] = {"said": str | None, "note": str}


@node("take", writes="action")
async def take(turn: TurnInput, said: str | None) -> ConfirmVersions:
    return ConfirmVersions(cars=(CarKey(said or "nothing"),))


@node("tell", writes="note")
async def tell(action: ConfirmVersions) -> str:
    return ",".join(action.cars)


def test_a_seam_reads_and_writes_outer_fields_beside_the_board() -> None:
    p = Pipeline(TurnBoard, [take, tell], {}, OUTSIDE)
    shape = {n: (p.bound(n).reads, p.bound(n).outside, p.bound(n).writes_outside) for n in ("take", "tell")}
    assert shape == {"take": (("turn",), ("said",), False), "tell": (("action",), (), True)}
    assert p.bound("take").seam and p.bound("tell").seam
    assert p.writers == {"action": "take", "note": "tell"}


async def test_a_seam_runs_with_the_outer_fields_it_reads_and_hands_out_the_field_it_writes() -> None:
    p = Pipeline(TurnBoard, [take, tell], {}, OUTSIDE)
    board = await p.run("take", TurnBoard(turn=TURN), {"said": "kia"})
    assert board.action == ConfirmVersions(cars=(CarKey("kia"),))
    assert await p.run("take", TurnBoard(turn=TURN)) != board  # a missing outer field is None, its type allows it
    assert await p.value("tell", board) == "kia"
    with pytest.raises(ContractError, match="run it with `value`"):
        await p.run("tell", board)


async def test_an_outer_field_of_the_wrong_type_is_refused_at_run_time() -> None:
    with pytest.raises(ContractError, match="returned int for 'said'"):
        await Pipeline(TurnBoard, [take], {}, OUTSIDE).run("take", TurnBoard(turn=TURN), {"said": 7})


def test_outer_fields_are_checked_at_binding() -> None:
    with pytest.raises(ContractError, match="named like board sections"):
        Pipeline(TurnBoard, [take], {}, {**OUTSIDE, "action": str})
    with pytest.raises(ContractError, match="reads the outer field 'said'"):
        Pipeline(TurnBoard, [take], {}, {**OUTSIDE, "said": str})

    @node("tell_again", writes="note")
    async def tell_again(turn: TurnInput) -> str:
        return ""

    with pytest.raises(ContractError, match="already written by 'tell'"):
        Pipeline(TurnBoard, [tell, tell_again], {}, OUTSIDE)

    @node("echo", writes="note")
    async def echo(note: str) -> str:
        return note

    with pytest.raises(ContractError, match="never in place"):
        Pipeline(TurnBoard, [echo], {}, OUTSIDE)
    with pytest.raises(ContractError, match="neither a board section"):
        Pipeline(TurnBoard, [take], {})  # without `outside` a seam is an ordinary node with an unknown parameter


class Go(StrEnum):
    ON = "on"


def onward(board: object) -> Go:
    return Go.ON


def seam(name: str, at: str) -> Fragment[object, Go]:
    route = Route(onward, Go, leave={Go.ON: Go.ON})
    return Fragment(name=name, exits=Go, nodes={at: NodeKind.STEP}, entries={"in": at}, routes={at: route})


IN, OUT = seam("seam_in", "take"), seam("seam_out", "tell")
LEGACY = Opaque(name="legacy", exits=Go, entries={"turn": "hear"})
LINKS = {("legacy", Go.ON): ("seam_in", "in"), ("seam_in", Go.ON): ("seam_out", "in"), ("seam_out", Go.ON): None}


class OuterState(TypedDict, total=False):
    board: Annotated[TurnBoard, merge_board]
    said: str | None
    note: str


def test_an_outer_field_is_no_section_of_a_pass_and_the_board_check_sees_the_seams_sections() -> None:
    p = Pipeline(TurnBoard, [take, tell], {}, OUTSIDE)
    a = assemble([LEGACY, IN, OUT], LINKS, ("legacy", "turn"), p, ["turn"])
    assert a.passes == {"take": frozenset({"action"}), "tell": frozenset()}
    only_tell = Pipeline(TurnBoard, [tell], {}, OUTSIDE)
    links = {("legacy", Go.ON): ("seam_out", "in"), ("seam_out", Go.ON): None}
    with pytest.raises(ContractError, match="reads \\['action'\\]"):
        assemble([LEGACY, OUT], links, ("legacy", "turn"), only_tell, ["turn"])


async def test_seams_on_langgraph_read_the_state_and_write_into_it() -> None:
    p = Pipeline(TurnBoard, [take, tell], {}, OUTSIDE)
    a = assemble([LEGACY, IN, OUT], LINKS, ("legacy", "turn"), p, ["turn"])
    g = StateGraph(OuterState)
    add_assembly(g, a, p, TurnBoard, channel="board")

    async def hear(state: OuterState) -> OuterState:
        return {"said": "sportage"}

    g.add_node("hear", hear)
    g.add_edge("hear", a.opaque_exits["legacy"][Go.ON] or END)
    done = await g.compile().ainvoke({"board": TurnBoard(turn=TURN)})
    assert done["board"].action == ConfirmVersions(cars=(CarKey("sportage"),))
    assert done["note"] == "sportage"


def test_a_seam_needs_the_board_as_a_channel() -> None:
    p = Pipeline(TurnBoard, [take, tell], {}, OUTSIDE)
    a = assemble([LEGACY, IN, OUT], LINKS, ("legacy", "turn"), p, ["turn"])
    with pytest.raises(ContractError, match="must be a channel"):
        add_assembly(StateGraph(TurnBoard), a, p, TurnBoard)
