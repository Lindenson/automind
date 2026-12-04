"""The flow of board sections over the turn graph (spec 019 §3.1, §3.2, C9): which sections are surely written when
the turn reaches a vertex, whatever path it took."""

from __future__ import annotations

from collections.abc import Callable, Mapping


def must_be_written(
    succ: Mapping[str, set[str]],
    start: str,
    given: frozenset[str],
    writes: Callable[[str], str | None],
    passes: Mapping[str, frozenset[str]],
) -> dict[str, frozenset[str]]:
    """For each reachable vertex: the sections written on every path from `start` to it, before the vertex resets
    its pass (a must-analysis: the meet of the predecessors' sets, iterated to the fixed point)."""
    known: dict[str, frozenset[str]] = {start: given}
    todo = [start]
    while todo:
        v = todo.pop()
        written = writes(v)
        kept = known[v] - passes.get(v, frozenset())
        out = kept | {written} if written is not None else kept
        for s in succ[v] - {start}:  # a loop back to the start adds nothing: every path starts with `given`
            merged = out if s not in known else known[s] & out
            if known.get(s) != merged:
                known[s] = merged
                todo.append(s)
    return known
