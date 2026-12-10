"""The one turn graph (spec 019 §3.1, §3.2): the features' fragments and the legacy graph, connected by data.

`build_graph` names no feature: `FRAGMENTS`, `CONNECTIONS` and the turn's start below are the only place that knows
which exit leads where, and `assemble` checks them at start-up. The board is a channel of the legacy `TurnState`
(`board`, merged section by section) while the legacy nodes stay; `TurnGraph` is the turn entry: a new turn starts
from a fresh board holding only the turn entry's sections, a resume leaves the board as the pause left it.

Step 1b: the versions fragment runs live (slice S0). The legacy graph enters it through the seams
(`adapters/legacy/seams.py`): the policy's CONFIRM_VARIANTS, a typed answer to its card, the intake card's yes; it
comes back at legacy `assess`, `interpret` (typed words read again) or `variants_skipped`. The dependencies are bound
once and resolve the running turn (`adapters/legacy/turn.py`)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Annotated, Any

from langgraph.graph import StateGraph

from automind.core.adapters.langgraph import add_assembly, merge_board
from automind.core.adapters.legacy.graph import (
    DEFAULT_LANGUAGE,
    LEGACY,
    LegacyExit,
    TurnContext,
    TurnState,
    install_legacy,
)
from automind.core.adapters.legacy.seams import FRAGMENTS as SEAMS
from automind.core.adapters.legacy.seams import NODES as SEAM_NODES
from automind.core.adapters.legacy.seams import OUTSIDE, POLICY, REREAD, TYPED_ANSWER, Go
from automind.core.adapters.legacy.turn import OpenQuestion, TurnCases, TurnCatalogue, TurnWait
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.app.board import TurnBoard
from automind.core.app.wiring import container
from automind.core.board import Fragment, Node, Opaque, Pipeline, Place, TurnInput, assemble
from automind.core.features.version_confirmation import routes as versions
from automind.core.features.version_confirmation.nodes import NODES as VERSION_NODES
from automind.core.kernel import CaseId

BOARD = "board"  # the state key of the board channel


class TurnGraphState(TurnState, total=False):
    board: Annotated[TurnBoard, merge_board]


NODES: tuple[Node, ...] = (*VERSION_NODES, *SEAM_NODES)  # the core nodes of the live graph
FRAGMENTS: tuple[Fragment[TurnBoard, StrEnum] | Opaque[StrEnum], ...] = (LEGACY, versions.FRAGMENT, *SEAMS)
V = versions.FRAGMENT.name
CONNECTIONS: Mapping[tuple[str, StrEnum], Place | None] = {
    (LEGACY.name, LegacyExit.VERSIONS): (POLICY.name, "start"),
    (POLICY.name, Go.ON): (V, "start"),
    (LEGACY.name, LegacyExit.TYPED): (TYPED_ANSWER.name, "start"),
    (TYPED_ANSWER.name, Go.ON): (V, "typed"),
    (LEGACY.name, LegacyExit.CONFIRM): (V, "confirm"),
    (V, versions.Exit.ASSESS): (LEGACY.name, "assess"),
    (V, versions.Exit.REREAD): (REREAD.name, "start"),
    (REREAD.name, Go.ON): (LEGACY.name, "interpret"),
    (V, versions.Exit.END): None,
    (V, versions.Exit.SKIPPED): (LEGACY.name, "skipped"),
}
TURN_START: Place = (LEGACY.name, "turn")
TURN_ENTRY_WRITES = ("turn",)  # written by `TurnGraph` before the graph runs (step 2 adds `guarded_input`)


def turn_pipeline() -> Pipeline:
    """Every core node of the live graph bound to the board, the legacy seams to the `TurnState` fields they use."""
    deps = container(TurnCases(), TurnCatalogue(), ZenDecisionEngine(), TurnWait())
    return Pipeline(TurnBoard, NODES, {**deps, OpenQuestion: OpenQuestion()}, OUTSIDE)


def build_graph(checkpointer: Any = None) -> TurnGraph:
    """The turn graph on `checkpointer` (None: in memory); raises ContractError at start-up for a broken assembly."""
    pipeline = turn_pipeline()
    assembly = assemble(FRAGMENTS, CONNECTIONS, TURN_START, pipeline, TURN_ENTRY_WRITES)
    g: Any = StateGraph(TurnGraphState, context_schema=TurnContext)  # the legacy nodes are typed over TurnState
    add_assembly(g, assembly, pipeline, TurnBoard, channel=BOARD)
    install_legacy(g, assembly.opaque_exits[LEGACY.name])
    return TurnGraph(g.compile(checkpointer=checkpointer))


class TurnGraph:
    """The compiled graph behind the turn entry. A new turn (a dict of inputs) gets a fresh board with the turn entry's
    sections; anything else (a resume `Command`, `None` for a restart) passes through untouched."""

    def __init__(self, graph: Any) -> None:
        self.graph = graph

    async def ainvoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        if isinstance(input, Mapping):
            input = {**input, BOARD: TurnBoard(turn=await self._turn(input, config))}
        return await self.graph.ainvoke(input, config, **kwargs)

    async def aget_state(self, config: Any, **kwargs: Any) -> Any:
        return await self.graph.aget_state(config, **kwargs)

    def get_graph(self, **kwargs: Any) -> Any:
        return self.graph.get_graph(**kwargs)

    async def _turn(self, inputs: Mapping[str, Any], config: Any) -> TurnInput:
        """The turn's input. Its language: the preset's, else the one the last turn read, else the legacy default
        (until step 2 reads it from the message itself)."""
        preset = inputs.get("preset") or {}
        before: Mapping[str, Any] = {}
        if self.graph.checkpointer is not None and config is not None:
            before = (await self.graph.aget_state(config)).values
        language = preset.get("language") or before.get("language") or DEFAULT_LANGUAGE
        chat = inputs["chat_id"]
        return TurnInput(chat_id=chat, turn_id=inputs["turn_id"], case_id=CaseId(chat), language=language)
