"""The one turn graph assembled from fragments and checked before it runs (spec 019 §3.1, C3, C8, C9).

The composition root holds the connections as data — `{(fragment, exit): (fragment, entry) | None}`, `None` ending
the turn — and calls `assemble`. It knows no feature by itself: it resolves every route and exit to a node id and
raises ContractError at start-up when the assembly is broken:

- node ids are unique; every core node of a fragment is bound in the pipeline and every bound node is placed;
- a WAIT node takes `AnswerWait`, a STEP does not;
- every exit of every fragment has a connection, every connection names an exit and a declared entry;
- every node and every opaque fragment is reachable from the start of the turn;
- **connectivity of the board**: every section a node reads is written on every path from the start of the turn to
  it (`given`: the sections the turn entry writes). A pause is not a break: what was written before a WAIT lives in
  the checkpoint until the resume. An opaque fragment writes nothing.

**A fragment's sections live one pass of it** (spec 019 §3.2). A turn may enter a fragment more than once (a typed
correction on its card is read again, the policy sends the turn back in): an entry node starts a new pass however
it is reached, and the sections the fragment's nodes write are reset to `None` before it runs (`Assembly.passes`; the
adapter does it). So nothing of an earlier pass is seen by the next, and the connectivity check counts those sections as
unwritten at every entry. Hence two more rules: every section a fragment writes is optional on the board (its pass
resets it), and the turn entry writes no section a node writes (one writer).

The result is plain data an adapter turns into a runtime graph (`automind.core.adapters.langgraph`)."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

from automind.core.board.fragment import Fragment, NodeKind, Opaque
from automind.core.board.pipeline import Pipeline
from automind.core.board.wait import AnswerWait
from automind.core.kernel import ContractError

Place = tuple[str, str]  # (fragment, entry)
Exit = tuple[str, StrEnum]  # (fragment, member of its exit enum)


@dataclass(frozen=True)
class Branch[B]:
    """A route resolved: the board decides, each outcome goes to a node id or ends the turn (`None`)."""

    decide: Callable[[B], StrEnum]
    to: Mapping[StrEnum, str | None]


@dataclass(frozen=True)
class Assembly[B]:
    """The checked graph: where the turn starts, the core nodes, fixed edges, branches, where each exit of an
    opaque fragment goes (its adapter wires those), and the passes: entry node → the sections its fragment writes,
    reset before that node runs."""

    start: str
    nodes: Mapping[str, NodeKind]
    then: Mapping[str, str]
    branches: Mapping[str, Branch[B]]
    opaque_exits: Mapping[str, Mapping[StrEnum, str | None]]
    passes: Mapping[str, frozenset[str]]


def assemble[B](
    fragments: Iterable[Fragment[B, StrEnum] | Opaque[StrEnum]],
    connections: Mapping[Exit, Place | None],
    start: Place,
    pipeline: Pipeline,
    given: Iterable[str],
) -> Assembly[B]:
    """Resolve and check the assembly (module docstring). Raises ContractError for the first broken rule."""
    parts = _by_name(fragments)
    _check_nodes(parts, pipeline)
    target = _resolver(parts, connections)
    branches: dict[str, Branch[B]] = {}
    then: dict[str, str] = {}
    nodes: dict[str, NodeKind] = {}
    opaque: dict[str, Mapping[StrEnum, str | None]] = {}
    passes: dict[str, frozenset[str]] = {}
    for f in parts.values():
        if isinstance(f, Opaque):
            opaque[f.name] = {e: target(f.name, e) for e in f.exits}
            continue
        nodes.update(f.nodes)
        written = frozenset(pipeline.bound(n).writes for n in f.nodes)
        passes.update(dict.fromkeys(f.entries.values(), written))
        then.update(f.then)
        for at, r in f.routes.items():
            to = {o: n for o, n in r.goto.items()} | {o: target(f.name, e) for o, e in r.leave.items()}
            branches[at] = Branch(decide=r.decide, to=to)
    first = _entry(parts, start)
    if first is None:
        raise ContractError("assembly", f"the turn starts at {start}, which is not a declared entry")
    assembly = Assembly(start=first, nodes=nodes, then=then, branches=branches, opaque_exits=opaque, passes=passes)
    _check_board(assembly, parts, pipeline, frozenset(given))
    return assembly


def _by_name[B](
    fragments: Iterable[Fragment[B, StrEnum] | Opaque[StrEnum]],
) -> dict[str, Fragment[B, StrEnum] | Opaque[StrEnum]]:
    parts: dict[str, Fragment[B, StrEnum] | Opaque[StrEnum]] = {}
    ids: dict[str, str] = {}
    for f in fragments:
        if f.name in parts:
            raise ContractError("assembly", f"two fragments named {f.name!r}")
        parts[f.name] = f
        for n in f.entries.values() if isinstance(f, Opaque) else f.nodes:
            if ids.setdefault(n, f.name) != f.name:
                raise ContractError("assembly", f"node {n!r} of {f.name!r} is already a node of {ids[n]!r}")
    return parts


def _check_nodes[B](parts: Mapping[str, Fragment[B, StrEnum] | Opaque[StrEnum]], pipeline: Pipeline) -> None:
    placed = {n: k for f in parts.values() if isinstance(f, Fragment) for n, k in f.nodes.items()}
    unplaced = set(pipeline.writers.values()) - set(placed)
    if unplaced:
        raise ContractError("assembly", f"nodes {sorted(unplaced)} are bound but in no fragment")
    for n, kind in placed.items():
        if n not in pipeline.writers.values():
            raise ContractError(n, "is a node of a fragment but not bound in the pipeline")
        waits = AnswerWait in pipeline.bound(n).node.params.values()
        if waits != (kind is NodeKind.WAIT):
            raise ContractError(n, f"a {kind} node {'must not take' if waits else 'must take'} AnswerWait")


def _resolver[B](
    parts: Mapping[str, Fragment[B, StrEnum] | Opaque[StrEnum]], connections: Mapping[Exit, Place | None]
) -> Callable[[str, StrEnum], str | None]:
    exits = {(f.name, e) for f in parts.values() for e in f.exits}
    unknown = set(connections) - exits
    if unknown:
        raise ContractError("assembly", f"connections from {sorted(unknown)}, which are not exits of fragments")
    unconnected = exits - set(connections)
    if unconnected:
        raise ContractError("assembly", f"exits {sorted(unconnected)} have no connection (or None: end of turn)")
    for at, place in connections.items():
        if place is not None and _entry(parts, place) is None:
            raise ContractError("assembly", f"{at} goes to {place}, which is not a declared entry")

    def target(fragment: str, exit_: StrEnum) -> str | None:
        place = connections[(fragment, exit_)]
        return None if place is None else _entry(parts, place)

    return target


def _entry[B](parts: Mapping[str, Fragment[B, StrEnum] | Opaque[StrEnum]], place: Place) -> str | None:
    f = parts.get(place[0])
    return None if f is None else f.entries.get(place[1])


def _check_board[B](
    a: Assembly[B],
    parts: Mapping[str, Fragment[B, StrEnum] | Opaque[StrEnum]],
    pipeline: Pipeline,
    given: frozenset[str],
) -> None:
    _check_writers(a.nodes, pipeline, given)
    vertex = {n: f.name for f in parts.values() if isinstance(f, Opaque) for n in f.entries.values()}
    vertex |= {n: n for n in a.nodes}
    succ: dict[str, set[str]] = {v: set() for v in vertex.values()}
    for n, nxt in a.then.items():
        succ[n].add(vertex[nxt])
    for n, b in a.branches.items():
        succ[n] |= {vertex[t] for t in b.to.values() if t is not None}
    for name, exits in a.opaque_exits.items():
        succ[name] |= {vertex[t] for t in exits.values() if t is not None}
    start = vertex[a.start]
    known = _must_be_written(
        succ,
        start,
        given,
        lambda v: pipeline.bound(v).writes if v in a.nodes else None,
        lambda v: a.passes.get(v, frozenset()),
    )
    unreachable = set(succ) - set(known)
    if unreachable:
        raise ContractError("assembly", f"{sorted(unreachable)} cannot be reached from the start of the turn")
    for n in a.nodes:
        missing = set(pipeline.bound(n).reads) - (known[n] - a.passes.get(n, frozenset()))
        if missing:
            raise ContractError(n, f"reads {sorted(missing)}, not written on every path to it from the turn's start")


def _check_writers(nodes: Iterable[str], pipeline: Pipeline, given: frozenset[str]) -> None:
    unknown = given - set(pipeline.board.sections())
    if unknown:
        raise ContractError("assembly", f"the turn entry writes {sorted(unknown)}, which are not board sections")
    for n in nodes:
        section = pipeline.bound(n).writes
        if section in given:
            raise ContractError(n, f"writes {section!r}, which the turn entry writes (one writer per section)")
        field = pipeline.board.model_fields[section]
        if field.is_required() or field.default is not None:
            raise ContractError(n, f"writes {section!r}, which is not optional on the board (its pass resets it)")


def _must_be_written(
    succ: Mapping[str, set[str]],
    start: str,
    given: frozenset[str],
    writes: Callable[[str], str | None],
    resets: Callable[[str], frozenset[str]],
) -> dict[str, frozenset[str]]:
    """For each reachable vertex: the sections written on every path from `start` to it, before the vertex resets
    its pass (a must-analysis: the meet of the predecessors' sets, iterated to the fixed point)."""
    known: dict[str, frozenset[str]] = {start: given}
    todo = [start]
    while todo:
        v = todo.pop()
        written = writes(v)
        kept = known[v] - resets(v)
        out = kept | {written} if written is not None else kept
        for s in succ[v] - {start}:  # a loop back to the start adds nothing: every path starts with `given`
            merged = out if s not in known else known[s] & out
            if known.get(s) != merged:
                known[s] = merged
                todo.append(s)
    return known
