"""The legacy part of the turn graph: the dialog state machine of one chat turn (plan.md "Turn graph"; research R2,
R5), as tables. The one turn graph is assembled by the composition root (`automind.core.app.graph`, spec 019 §3.1):
this module installs the legacy nodes and edges into it as an opaque fragment entered at `load_case`.

    START → load_case → interpret (LLM) → apply_delta (code) → identify (spec 005) → assess (catalog) → policy
    policy decides the action (chat.dialog.policy) and the graph routes on it (policy.ROUTES):
      answer      general | answer | report                                       → END
      ask         ask                                                             → END (the next message continues)
      confirm     prepare_<kind> → wait_<kind> (interrupt) → apply_<kind> → assess | interpret | …  (CONFIRMATIONS)
      versions    the core's versions fragment (exit `versions`; a typed answer to its card: exit `typed` after
                  identify; the intake card's yes: exit `confirm`), back at assess, interpret or variants_skipped
      research    plan_research → research_job × N (parallel) → collect_round ↺ next_round → after_research → assess
      candidates  select_candidates → identify | general

Every node declares its id, what it reads, what it writes and its retry with `@node` (chat.dialog.contract; the
table: specs/014-node-contracts/contract.md). One persistent thread per chat (thread_id = chat_id) on the Postgres
checkpointer. Node ids are part of the stored state (a pending interrupt resumes by node id): they never change
(tests/graph/test_graph_shape.py).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from langgraph.graph import END

from automind.chat.dialog.confirmation import AnyNode, Confirmation, Route, add_confirmation
from automind.chat.dialog.nodes import confirm, feasibility, identify, policy, report, research, talk, understand
from automind.chat.dialog.policy import policy_targets, route_of
from automind.chat.dialog.state import TurnState

# --- where the legacy graph hands the turn to the core (spec 019 §3.3): an exit's name → the node it leads to, given
# by the assembly. Each name is a target of a legacy route below.
VERSIONS = "versions"  # the policy chose CONFIRM_VARIANTS (policy.ROUTES)
TYPED = "typed"  # the person typed a yes, a "choose for me" or a no to the open versions card (after identify)
CONFIRM = "confirm"  # the intake card's yes: the core confirms the versions (after apply_intake)
EXITS = (VERSIONS, TYPED, CONFIRM)

# --- nodes outside the confirmations (each declares its id, contract and retry with @node, chat.dialog.contract) ---
NODES: tuple[AnyNode, ...] = (
    understand.load_case_node,
    understand.interpret_node,
    understand.apply_delta_node,
    identify.identify_node,
    understand.assess_node,
    policy.policy_node,
    report.general_node,
    confirm.ask_node,
    confirm.select_candidates,
    research.plan_research,
    research.research_job,
    research.collect_round,
    research.next_round,
    research.after_research,
    feasibility.alternatives,
    report.answer_node,
    report.report_node,
    talk.answer_and_reask_node,
    talk.stop_node,
    confirm.variants_skipped,
)

# --- the confirmations (chat.dialog.confirmation) ----------------------------------------------------------------
CONFIRMATIONS: tuple[Confirmation, ...] = (
    # spec 005: the cars, the person and the cost on one card
    Confirmation("intake", confirm.prepare_intake, confirm.apply_intake,
                 Route(confirm.route_after_apply, {"assess": "assess", "interpret": "interpret",
                                                   "identify": "identify", CONFIRM: CONFIRM})),
    Confirmation("cost", confirm.prepare_cost, confirm.apply_cost,
                 Route(confirm.route_after_apply, {"assess": "assess", "interpret": "interpret"})),
    Confirmation("feasibility", feasibility.prepare_feasibility, feasibility.apply_feasibility,
                 Route(feasibility.route_after_apply,
                       {"assess": "assess", "interpret": "interpret", "alternatives": "alternatives"})),
    Confirmation("limit", research.prepare_limit, research.apply_limit,  # research paused at a limit: go on or stop
                 Route(research.route_after_limit, ["next_round", "after_research", "interpret", "wait_limit"])),
)  # fmt: skip

TERMINALS = ("general", "ask", "answer", "report", "alternatives", "answer_and_reask", "stop", "variants_skipped")


def contracted_nodes() -> tuple[AnyNode, ...]:
    """Every node of the graph with its contract: NODES, then each confirmation's prepare, wait and apply."""
    return NODES + tuple(n for c in CONFIRMATIONS for n in c.nodes(confirm.wait_node))


def install(g: Any, exits: Mapping[str, str]) -> None:
    """Add the legacy nodes and edges to the turn graph `g` (a `StateGraph` over `TurnState` with the `TurnContext`
    context). The edge from the start of the turn to `load_case` is the assembly's. Every node records itself in the
    turn's path and checks its contract (`@node`); a node with `Retry.PROVIDER` retries a transient provider failure
    once. `exits`: the node each of `EXITS` leads to (a node of the core the assembly added to `g`)."""
    if set(exits) != set(EXITS):
        raise ValueError(f"the legacy exits are {sorted(EXITS)}, given {sorted(exits)}")
    for n in NODES:
        g.add_node(n.name, n.for_graph(), retry_policy=n.retry.policy())
    for c in CONFIRMATIONS:
        add_confirmation(g, c, confirm.wait_node, exits)

    # understand → decide
    g.add_edge("load_case", "interpret")
    g.add_conditional_edges("interpret", understand.route_after_interpret, {"end": END, "apply_delta": "apply_delta"})
    g.add_conditional_edges("apply_delta", understand.route_after_apply, {"end": END, "assess": "identify"})
    g.add_conditional_edges("identify", understand.route_after_identify, {"assess": "assess", TYPED: exits[TYPED]})
    g.add_edge("assess", "policy")
    g.add_conditional_edges("policy", _policy_route, {n: exits.get(n, n) for n in policy_targets()})
    # spec 007 US7: candidates become the case's cars and go through identification and the card
    g.add_conditional_edges("select_candidates", confirm.route_after_candidates,
                            {"identify": "identify", "general": "general"})  # fmt: skip
    # research: parallel jobs per car × area, gap rounds bounded by depth, a pause at a limit
    g.add_conditional_edges("plan_research", research.fan_out, ["research_job", "after_research"])
    g.add_edge("research_job", "collect_round")
    g.add_conditional_edges("collect_round", research.route_round, ["next_round", "after_research", "prepare_limit"])
    g.add_conditional_edges("next_round", research.fan_out, ["research_job", "after_research"])
    g.add_edge("after_research", "assess")
    for terminal in TERMINALS:
        g.add_edge(terminal, END)


def _policy_route(state: TurnState) -> str:
    """The node the policy's action leads to (spec 015 `ROUTES`)."""
    return route_of(state["decision"]["kind"])
