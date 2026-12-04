"""A fragment of the one turn graph (spec 019 §3.1): data a feature declares in its `routes.py`, never LangGraph.

A fragment names its nodes (bound in the `Pipeline` by the same names) and their kind, its named entries, and what
follows each node: one fixed next node (`then`) or a route. A route is a function of the board returning a member of
its own outcome enum; every member either stays inside the fragment (`goto`, a node of it) or leaves it (`leave`, a
member of the fragment's exit enum). The composition root connects exits to entries of other fragments
(`automind.core.board.assembly`); a feature never names another feature.

    FRAGMENT = Fragment(
        name="versions",
        exits=Exit,
        nodes={"prepare_variants": NodeKind.STEP, "wait_versions": NodeKind.WAIT, "apply_variants": NodeKind.STEP},
        entries={"start": "prepare_variants"},
        routes={"prepare_variants": Route(after_prepare, AfterPrepare, goto={...}, leave={...}), ...},
        then={"wait_versions": "apply_variants"},
    )

Every rule that a fragment can break on its own is checked when it is built (ContractError)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import get_type_hints

from automind.core.kernel import ContractError


class NodeKind(StrEnum):
    STEP = "step"  # an ordinary @node: sections → use case → its own section
    WAIT = "wait"  # pauses the turn over AnswerWait (the adapter's interrupt); only hands the ready card out


@dataclass(frozen=True)
class Route[B, E: StrEnum]:
    """After a node: `decide` reads the board and returns a member of `outcomes`. Each member has exactly one
    target: a node of the same fragment (`goto`) or an exit of the fragment (`leave`)."""

    decide: Callable[[B], StrEnum]
    outcomes: type[StrEnum]
    goto: Mapping[StrEnum, str] = field(default_factory=dict)
    leave: Mapping[StrEnum, E] = field(default_factory=dict)

    def __post_init__(self) -> None:
        where = f"route to {self.outcomes.__name__}"
        returns = get_type_hints(self.decide).get("return")
        if returns is not self.outcomes:
            raise ContractError(where, f"returns {returns}, the route declares {self.outcomes.__name__}")
        both = set(self.goto) & set(self.leave)
        if both:
            raise ContractError(where, f"{sorted(both)} both stay in the fragment and leave it")
        missing = set(self.outcomes) - set(self.goto) - set(self.leave)
        if missing:
            raise ContractError(where, f"no target for {sorted(missing)} (every member of the enum needs one)")
        foreign = (set(self.goto) | set(self.leave)) - set(self.outcomes)
        if foreign:
            raise ContractError(where, f"targets for {sorted(foreign)}, not members of {self.outcomes.__name__}")


@dataclass(frozen=True)
class Fragment[B, E: StrEnum]:
    """One feature's part of the turn graph. `B`: the board protocol its routes read; `E`: its exit enum."""

    name: str
    exits: type[E]
    nodes: Mapping[str, NodeKind]
    entries: Mapping[str, str]
    routes: Mapping[str, Route[B, E]] = field(default_factory=dict)
    then: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.nodes or not self.entries:
            raise ContractError(self.name, "a fragment has at least one node and one entry")
        for entry, target in self.entries.items():
            self._own(f"entry {entry!r}", target)
        for at, nxt in self.then.items():
            self._own(f"then of {at!r}", at)
            self._own(f"then of {at!r}", nxt)
        for at, route in self.routes.items():
            self._own(f"route of {at!r}", at)
            for target in route.goto.values():
                self._own(f"route of {at!r}", target)
            stranger = set(route.leave.values()) - set(self.exits)
            if stranger:
                raise ContractError(self.name, f"route of {at!r} leaves by {sorted(stranger)}, not exits")
        for n, kind in self.nodes.items():
            if (n in self.then) == (n in self.routes):
                raise ContractError(n, "a node has exactly one of `then` (one next node) or a route")
            if kind is NodeKind.WAIT and (n not in self.then or self.nodes[self.then[n]] is not NodeKind.STEP):
                raise ContractError(n, "a WAIT is followed by exactly one STEP (`then`), never by a route")

    def _own(self, what: str, node: str) -> None:
        if node not in self.nodes:
            raise ContractError(self.name, f"{what}: {node!r} is not a node of the fragment")


@dataclass(frozen=True)
class Opaque[E: StrEnum]:
    """A fragment whose inside the assembly does not see: the legacy graph while the slices move (spec 019 §3.3).
    It declares its entries (entry → the id of its node) and its exits. It writes no board section: what it hands
    the board goes through declared seams, which are ordinary fragments, so the connectivity check sees them."""

    name: str
    exits: type[E]
    entries: Mapping[str, str]

    def __post_init__(self) -> None:
        if not self.entries:
            raise ContractError(self.name, "an opaque fragment has at least one entry")
