"""Fragments and their assembly (spec 019 §3.1, C8, C9): every broken rule is a ContractError at start-up."""

from __future__ import annotations

from enum import StrEnum

import pytest
from pydantic import BaseModel, ConfigDict

from automind.core.board import (
    AnswerWait,
    BoardBase,
    Card,
    Fragment,
    NodeKind,
    Opaque,
    Pipeline,
    Route,
    TurnInput,
    UserAnswer,
    assemble,
    node,
)
from automind.core.kernel import ContractError

STEP, WAIT = NodeKind.STEP, NodeKind.WAIT


class V(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    n: int


class Board(BoardBase):
    turn: TurnInput
    a: V | None = None
    b: V | None = None
    c: V | None = None
    reply: UserAnswer | None = None


class Out(StrEnum):
    DONE = "done"
    AGAIN = "again"


class Fork(StrEnum):
    LEFT = "left"
    RIGHT = "right"


class Leg(StrEnum):
    BACK = "back"


def fork(board: Board) -> Fork:
    return Fork.LEFT if board.a and board.a.n else Fork.RIGHT


def unannotated(board: Board):  # type: ignore[no-untyped-def]
    return Fork.LEFT


@node("na", writes="a")
async def na(turn: TurnInput) -> V:
    return V(n=1)


@node("nb", writes="b")
async def nb(turn: TurnInput) -> V:
    return V(n=2)


@node("nc", writes="c")
async def nc(a: V, b: V) -> V:
    return V(n=a.n + b.n)


@node("nw", writes="reply")
async def nw(turn: TurnInput, wait: AnswerWait) -> UserAnswer:
    raise AssertionError


class Wait:
    def ask(self, card: Card) -> UserAnswer:
        raise AssertionError


def pipe(*nodes):  # type: ignore[no-untyped-def]
    return Pipeline(Board, nodes, {AnswerWait: Wait()})


def chain(**kw):  # type: ignore[no-untyped-def]
    """na → nb → nc, leaves by DONE."""
    spec = {
        "name": "f",
        "exits": Out,
        "nodes": {"na": STEP, "nb": STEP, "nc": STEP},
        "entries": {"in": "na"},
        "then": {"na": "nb", "nb": "nc"},
        "routes": {"nc": Route(fork, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.AGAIN})},
    }
    return Fragment(**{**spec, **kw})


ENDS = {("f", Out.DONE): None, ("f", Out.AGAIN): None}


def test_a_valid_chain_resolves_every_route_to_a_node_or_the_turn_end() -> None:
    a = assemble([chain()], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])
    assert a.start == "na" and a.then == {"na": "nb", "nb": "nc"}
    assert a.branches["nc"].to == {Fork.LEFT: None, Fork.RIGHT: None}


def test_an_exit_can_lead_to_an_entry_of_another_fragment() -> None:
    a = assemble(
        [chain()], {("f", Out.DONE): None, ("f", Out.AGAIN): ("f", "in")}, ("f", "in"), pipe(na, nb, nc), ["turn"]
    )
    assert a.branches["nc"].to == {Fork.LEFT: None, Fork.RIGHT: "na"}


def test_a_route_needs_a_target_for_every_member() -> None:
    with pytest.raises(ContractError, match="no target for"):
        Route(fork, Fork, leave={Fork.LEFT: Out.DONE})


def test_a_member_stays_or_leaves_never_both() -> None:
    with pytest.raises(ContractError, match="both stay"):
        Route(fork, Fork, goto={Fork.LEFT: "x"}, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.DONE})


def test_a_route_returns_its_declared_enum() -> None:
    with pytest.raises(ContractError, match="the route declares"):
        Route(fork, Out, leave={Out.DONE: Out.DONE, Out.AGAIN: Out.AGAIN})
    with pytest.raises(ContractError, match="the route declares"):
        Route(unannotated, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.DONE})


def test_targets_are_nodes_of_the_fragment() -> None:
    with pytest.raises(ContractError, match="not a node of the fragment"):
        chain(entries={"in": "elsewhere"})
    with pytest.raises(ContractError, match="not a node of the fragment"):
        chain(then={"na": "nb", "nb": "nx"})


def test_a_route_leaves_only_by_the_fragments_exits() -> None:
    with pytest.raises(ContractError, match="not exits"):
        chain(exits=Leg)


def test_every_node_has_exactly_one_way_on() -> None:
    with pytest.raises(ContractError, match="exactly one of"):
        chain(then={"na": "nb"})
    with pytest.raises(ContractError, match="exactly one of"):
        chain(then={"na": "nb", "nb": "nc", "nc": "na"})


def test_a_wait_is_followed_by_one_step() -> None:
    nodes = {"na": STEP, "nw": WAIT, "nc": STEP}
    route = {"nc": Route(fork, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.AGAIN})}
    with pytest.raises(ContractError, match="a WAIT is followed"):
        chain(
            nodes=nodes,
            then={"na": "nw"},
            routes={**route, "nw": Route(fork, Fork, goto={Fork.LEFT: "nc", Fork.RIGHT: "nc"})},
        )
    with pytest.raises(ContractError, match="a WAIT is followed"):
        chain(nodes={**nodes, "nw2": WAIT}, then={"na": "nw", "nw": "nw2", "nw2": "nc"}, routes=route)


def test_a_wait_takes_answer_wait_and_a_step_does_not() -> None:
    wrong = chain(nodes={"na": STEP, "nw": STEP, "nc": STEP}, then={"na": "nw", "nw": "nc"})
    with pytest.raises(ContractError, match="must not take AnswerWait"):
        assemble([wrong], ENDS, ("f", "in"), pipe(na, nw, nc), ["turn"])
    lying = chain(nodes={"na": STEP, "nb": WAIT, "nc": STEP})
    with pytest.raises(ContractError, match="must take AnswerWait"):
        assemble([lying], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])


def test_every_bound_node_is_placed_and_every_placed_node_is_bound() -> None:
    with pytest.raises(ContractError, match="bound but in no fragment"):
        assemble([chain()], ENDS, ("f", "in"), pipe(na, nb, nc, nw), ["turn"])
    with pytest.raises(ContractError, match="not bound in the pipeline"):
        assemble([chain()], ENDS, ("f", "in"), pipe(na, nc), ["turn"])


def test_fragment_names_and_node_ids_are_unique() -> None:
    with pytest.raises(ContractError, match="two fragments"):
        assemble([chain(), chain()], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])
    legacy = Opaque(name="legacy", exits=Leg, entries={"x": "na"})
    with pytest.raises(ContractError, match="already a node"):
        assemble([chain(), legacy], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])


def test_every_exit_is_connected_and_every_connection_is_an_exit_to_an_entry() -> None:
    with pytest.raises(ContractError, match="have no connection"):
        assemble([chain()], {("f", Out.DONE): None}, ("f", "in"), pipe(na, nb, nc), ["turn"])
    with pytest.raises(ContractError, match="not exits of fragments"):
        assemble([chain()], {**ENDS, ("f", Leg.BACK): None}, ("f", "in"), pipe(na, nb, nc), ["turn"])
    with pytest.raises(ContractError, match="not a declared entry"):
        assemble([chain()], {**ENDS, ("f", Out.AGAIN): ("f", "out")}, ("f", "in"), pipe(na, nb, nc), ["turn"])
    with pytest.raises(ContractError, match="the turn starts at"):
        assemble([chain()], ENDS, ("g", "in"), pipe(na, nb, nc), ["turn"])


def test_every_node_and_opaque_fragment_is_reachable() -> None:
    legacy = Opaque(name="legacy", exits=Leg, entries={"x": "assess"})
    with pytest.raises(ContractError, match="cannot be reached"):
        assemble([chain(), legacy], {**ENDS, ("legacy", Leg.BACK): None}, ("f", "in"), pipe(na, nb, nc), ["turn"])
    two_starts = chain(entries={"in": "na", "late": "nb"}, then={"na": "nc", "nb": "nc"})
    with pytest.raises(ContractError, match=r"\['nb'\] cannot be reached"):
        assemble([two_starts], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])


def test_a_section_read_must_be_written_on_every_path() -> None:
    # na forks: LEFT → nb → nc, RIGHT → nc directly; nc reads b, written on the LEFT path only
    split = chain(
        then={"nb": "nc"},
        routes={
            "na": Route(fork, Fork, goto={Fork.LEFT: "nb", Fork.RIGHT: "nc"}),
            "nc": Route(fork, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.AGAIN}),
        },
    )
    with pytest.raises(ContractError, match=r"reads \['b'\], not written on every path"):
        assemble([split], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])


@node("nr", writes="a")
async def nr(b: V) -> V:
    return b


def test_a_section_the_turn_entry_writes_counts_as_written() -> None:
    reader = Fragment(
        name="r",
        exits=Out,
        nodes={"nr": STEP},
        entries={"in": "nr"},
        routes={"nr": Route(fork, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.AGAIN})},
    )
    ends = {("r", Out.DONE): None, ("r", Out.AGAIN): None}
    with pytest.raises(ContractError, match=r"reads \['b'\]"):
        assemble([reader], ends, ("r", "in"), pipe(nr), ["turn"])
    assemble([reader], ends, ("r", "in"), pipe(nr), ["turn", "b"])


def test_the_turn_entry_and_a_node_never_write_the_same_section() -> None:
    with pytest.raises(ContractError, match="which the turn entry writes"):
        assemble([chain()], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn", "b"])


class Strict(BoardBase):
    turn: TurnInput
    a: V


def test_a_section_a_fragment_writes_is_optional_on_the_board() -> None:
    alone = Fragment(
        name="f",
        exits=Out,
        nodes={"na": STEP},
        entries={"in": "na"},
        routes={"na": Route(fork, Fork, leave={Fork.LEFT: Out.DONE, Fork.RIGHT: Out.AGAIN})},
    )
    with pytest.raises(ContractError, match="not optional on the board"):
        assemble([alone], ENDS, ("f", "in"), Pipeline(Strict, (na,), {}), ["turn"])


def test_each_entry_node_starts_a_pass_that_resets_the_fragments_sections() -> None:
    a = assemble([chain()], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])
    assert a.passes == {"na": frozenset({"a", "b", "c"})}
    # nb is an entry too: reached from na it still starts a new pass, so the a that na wrote is gone before nc
    two_entries = chain(entries={"in": "na", "late": "nb"})
    with pytest.raises(ContractError, match=r"nc.*reads \['a'\]"):
        assemble([two_entries], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn"])


def test_an_opaque_fragment_writes_nothing() -> None:
    first = Fragment(
        name="first",
        exits=Leg,
        nodes={"na": STEP},
        entries={"in": "na"},
        routes={"na": Route(fork, Fork, leave={Fork.LEFT: Leg.BACK, Fork.RIGHT: Leg.BACK})},
    )
    then_b = chain(entries={"in": "nb"}, nodes={"nb": STEP, "nc": STEP}, then={"nb": "nc"})
    legacy = Opaque(name="legacy", exits=Leg, entries={"x": "policy"})
    links = {**ENDS, ("first", Leg.BACK): ("legacy", "x"), ("legacy", Leg.BACK): ("f", "in")}
    a = assemble([first, legacy, then_b], links, ("first", "in"), pipe(na, nb, nc), ["turn"])
    assert a.opaque_exits == {"legacy": {Leg.BACK: "nb"}} and a.branches["na"].to == {
        Fork.LEFT: "policy",
        Fork.RIGHT: "policy",
    }
    # starting in the legacy graph, nothing has written a before nc
    alone = chain(entries={"in": "nb"}, nodes={"nb": STEP, "nc": STEP}, then={"nb": "nc"})
    back = {**ENDS, ("legacy", Leg.BACK): ("f", "in")}
    with pytest.raises(ContractError, match=r"reads \['a'\]"):
        assemble([legacy, alone], back, ("legacy", "x"), pipe(nb, nc), ["turn"])


def test_the_turn_entry_writes_board_sections_only() -> None:
    with pytest.raises(ContractError, match="not board sections"):
        assemble([chain()], ENDS, ("f", "in"), pipe(na, nb, nc), ["turn", "nonsense"])
