"""The one turn graph: the features' fragments connected by data (spec 019 §3.1). `build_graph` names no feature;
the connections below are the only place that knows which exit leads where. Exits towards the legacy graph's nodes
(assess, reread) end the turn here until the legacy graph joins as an opaque fragment (step 1a)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from langgraph.graph import StateGraph

from automind.core.adapters.langgraph import add_assembly
from automind.core.app.board import TurnBoard
from automind.core.board import Fragment, Opaque, Pipeline, Place, assemble
from automind.core.features.version_confirmation import routes as versions

FRAGMENTS: tuple[Fragment[TurnBoard, StrEnum] | Opaque[StrEnum], ...] = (versions.FRAGMENT,)
CONNECTIONS: Mapping[tuple[str, StrEnum], Place | None] = {
    ("versions", versions.Exit.ASSESS): None,
    ("versions", versions.Exit.REREAD): None,
    ("versions", versions.Exit.END): None,
}
TURN_START: Place = ("versions", "start")
TURN_ENTRY_WRITES = ("turn", "action")  # the runner writes them before the graph runs


def build_graph(pipeline: Pipeline, checkpointer: Any = None) -> Any:
    """The compiled turn graph; raises ContractError at start-up for a broken assembly."""
    assembly = assemble(FRAGMENTS, CONNECTIONS, TURN_START, pipeline, TURN_ENTRY_WRITES)
    g = StateGraph(TurnBoard)
    add_assembly(g, assembly, pipeline, TurnBoard)
    return g.compile(checkpointer=checkpointer)
