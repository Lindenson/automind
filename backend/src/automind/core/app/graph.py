"""The turn graph of the reference slice. Nodes outside the slice (assess, reread) are the legacy graph's: until the
migration they are the graph's exits here."""

from __future__ import annotations

from collections.abc import Hashable
from typing import Any

from langgraph.graph import END, START, StateGraph

from automind.core.adapters.langgraph import graph_node
from automind.core.app.board import TurnBoard
from automind.core.board import Pipeline
from automind.core.features.version_confirmation import routes
from automind.core.features.version_confirmation.routes import Next

EXITS: dict[Hashable, str] = {Next.ASSESS: END, Next.REREAD: END, Next.END: END}


def build_graph(pipeline: Pipeline, checkpointer: Any = None) -> Any:
    g = StateGraph(TurnBoard)
    for name in ("prepare_variants", "wait_versions", "apply_variants"):
        g.add_node(name, graph_node(pipeline, name, TurnBoard))
    g.add_edge(START, "prepare_variants")
    g.add_conditional_edges("prepare_variants", routes.after_prepare, {**EXITS, Next.WAIT: "wait_versions"})
    g.add_edge("wait_versions", "apply_variants")
    g.add_conditional_edges("apply_variants", routes.after_apply, dict(EXITS))
    return g.compile(checkpointer=checkpointer)
