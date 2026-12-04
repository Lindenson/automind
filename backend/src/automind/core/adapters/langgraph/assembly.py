"""A checked `Assembly` as LangGraph nodes and edges (spec 019 §3.1, §3.2).

Two shapes of state:
- **the board is the state** (`channel=None`): the core's own graph; each node returns the one section it wrote;
- **the board is a channel** of a larger state (`channel="board"`): the live graph while the legacy nodes stay
  (`TurnState` with a `board` key annotated with `merge_board`). Each node reads the board from the channel and
  returns `{channel: {section: value}}`; `merge_board` writes it into the board. The turn entry resets the channel
  by writing a whole board.

A WAIT node pauses through its `AnswerWait` dependency (`LangGraphWait`: an interrupt). LangGraph runs the paused
node again from its start on resume, so a WAIT only hands the ready card out (spec 019 §3.1)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Hashable, Mapping
from enum import StrEnum
from typing import Protocol

from langgraph.graph import END, START

from automind.core.adapters.langgraph.graph import graph_node
from automind.core.board import Assembly, BoardBase, Pipeline
from automind.core.kernel import ContractError

ChannelNode = Callable[[Mapping[str, object]], Awaitable[dict[str, object]]]


class Builder(Protocol):
    """The part of `langgraph.graph.StateGraph` the assembly uses."""

    def add_node(self, node: str, action: Callable[..., Awaitable[dict[str, object]]]) -> object: ...
    def add_edge(self, start_key: str, end_key: str) -> object: ...
    def add_conditional_edges(
        self, source: str, path: Callable[..., StrEnum], path_map: dict[Hashable, str]
    ) -> object: ...


def add_assembly[B: BoardBase](
    graph: Builder, assembly: Assembly[B], pipeline: Pipeline, board: type[B], channel: str | None = None
) -> None:
    """Add the core nodes of `assembly`, the start edge, the fixed edges and the branches to `graph`. The nodes of
    opaque fragments are the caller's: it adds them and wires `assembly.opaque_exits` (`None`: `END`)."""
    for name in assembly.nodes:
        run = graph_node(pipeline, name, board) if channel is None else channel_node(pipeline, name, board, channel)
        graph.add_node(name, run)
    graph.add_edge(START, assembly.start)
    for at, nxt in assembly.then.items():
        graph.add_edge(at, nxt)
    for at, branch in assembly.branches.items():
        path_map: dict[Hashable, str] = {o: END if t is None else t for o, t in branch.to.items()}
        graph.add_conditional_edges(at, _path(at, branch.decide, board, channel), path_map)


def channel_node[B: BoardBase](pipeline: Pipeline, name: str, board: type[B], channel: str) -> ChannelNode:
    """Node `name` over the board held in `state[channel]`; returns the section it wrote under the channel."""
    if pipeline.board is not board:
        raise TypeError(f"the pipeline is bound to {pipeline.board.__name__}, the channel holds {board.__name__}")
    section = pipeline.bound(name).writes

    async def run(state: Mapping[str, object]) -> dict[str, object]:
        nxt = await pipeline.run(name, _board_of(state, board, channel, name))
        return {channel: {section: getattr(nxt, section)}}

    return run


def merge_board[B: BoardBase](current: B | None, update: B | Mapping[str, object]) -> B:
    """The channel's reducer. A whole board replaces the current one (the turn entry resets it); sections are
    written into the current board, validated (its invariants run; one writer per section is the pipeline's)."""
    if isinstance(update, BoardBase):
        return update
    if current is None:
        raise ContractError("board", f"sections {sorted(update)} written before the turn entry wrote the board")
    return type(current).model_validate({**dict(current), **update})


def _path[B: BoardBase](
    at: str, decide: Callable[[B], StrEnum], board: type[B], channel: str | None
) -> Callable[[Mapping[str, object]], StrEnum] | Callable[[B], StrEnum]:
    if channel is None:
        return decide

    def path(state: Mapping[str, object]) -> StrEnum:
        return decide(_board_of(state, board, channel, f"route after {at}"))

    return path


def _board_of[B: BoardBase](state: Mapping[str, object], board: type[B], channel: str, who: str) -> B:
    value = state.get(channel)
    if not isinstance(value, board):
        raise ContractError(who, f"state[{channel!r}] holds {type(value).__name__}, not {board.__name__}")
    return value
