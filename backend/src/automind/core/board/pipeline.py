"""`Pipeline`: nodes bound to one board class and one dependency container, with every contract checked.

**Seams** (spec 019 §3.3): while legacy nodes share the turn's state, the composition root may give the pipeline
`outside`, the fields of that outer state (name → type) that nodes may read or write besides the board. A node whose
parameter is named like such a field reads it; a node whose `writes` names one writes it instead of a section. Only
the legacy seams do that; which nodes and which fields is pinned by `tests/core/architecture/test_seams.py`. The
connectivity check does not see the outer state: a seam that reads it is as blind as the legacy graph."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, get_args

from pydantic import TypeAdapter, ValidationError

from automind.core.board.base import BoardBase
from automind.core.board.node import Node
from automind.core.kernel import ContractError


@dataclass(frozen=True)
class Bound:
    """A node after binding: which sections it reads, which dependencies it gets, which section it writes; for a
    seam, which fields of the outer state it reads (`outside`) and whether `writes` names such a field."""

    node: Node
    reads: tuple[str, ...]
    deps: dict[str, object]
    writes: str
    outside: tuple[str, ...] = ()
    writes_outside: bool = False

    @property
    def seam(self) -> bool:
        return bool(self.outside) or self.writes_outside


class Pipeline:
    """Binds nodes to `board` and `container` (dependency type → instance). A node may read one member of a union
    section (`action: ConfirmVersions` of `action: Action`); the member is checked on every run. Raises ContractError
    at construction for
    any broken contract: an unknown or mistyped section, a missing dependency, a return type that is not the type of the
    section it writes, or a section written by two nodes (one writer per section, spec B3). `outside`: the fields of
    the outer state seams may use (module docstring); one writer per field too, and no field is named like a section."""

    def __init__(
        self,
        board: type[BoardBase],
        nodes: Iterable[Node],
        container: Mapping[type, object],
        outside: Mapping[str, Any] | None = None,
    ) -> None:
        self.board = board
        self.outside: Mapping[str, Any] = dict(outside or {})
        sections = board.sections()
        clash = set(self.outside) & set(sections)
        if clash:
            raise ContractError("pipeline", f"outer fields {sorted(clash)} are named like board sections")
        self._bound: dict[str, Bound] = {}
        writers: dict[str, str] = {}
        for n in nodes:
            bound = _bind(n, sections, container, self.outside)
            if bound.writes in writers:
                raise ContractError(n.name, f"writes {bound.writes!r}, already written by {writers[bound.writes]!r}")
            writers[bound.writes] = n.name
            self._bound[n.name] = bound
        self.writers = writers

    def bound(self, name: str) -> Bound:
        return self._bound[name]

    async def run(self, name: str, board: BoardBase, outside: Mapping[str, object] | None = None) -> BoardBase:
        """Run node `name` on `board` (and, for a seam, the outer fields it reads); the next board. Raises
        ContractError when a section it reads is not on the board, or when what it returns does not fit the section
        it writes; for a seam that writes an outer field, use `value`."""
        b = self._bound[name]
        if b.writes_outside:
            raise ContractError(name, f"writes the outer field {b.writes!r}, not a section: run it with `value`")
        return board.written(b.writes, await self.value(name, board, outside))

    async def value(self, name: str, board: BoardBase, outside: Mapping[str, object] | None = None) -> object:
        """Run node `name`; what it writes (a section, or an outer field for a seam), checked against its type.
        An outer field it reads is checked against its declared type (a field missing from `outside` is None)."""
        b = self._bound[name]
        args: dict[str, object] = dict(b.deps)
        for section in b.reads:
            value = getattr(board, section)
            if value is None:
                raise ContractError(name, f"reads {section!r}, which is not on the board yet")
            args[section] = _checked(name, section, b.node.params[section], value)
        for f in b.outside:
            args[f] = _checked(name, f, self.outside[f], (outside or {}).get(f))
        result = await b.node.body(**args)
        written = self.outside[b.writes] if b.writes_outside else self.board.sections()[b.writes]
        return _checked(name, b.writes, written, result)


def _bind(n: Node, sections: dict[str, Any], container: Mapping[type, object], outside: Mapping[str, Any]) -> Bound:
    reads, deps, outer = [], {}, []
    for param, tp in n.params.items():
        if param in sections:
            if tp != sections[param] and tp not in get_args(sections[param]):
                raise ContractError(n.name, f"reads {param!r} as {tp}, the board holds {sections[param]}")
            reads.append(param)
        elif param in outside:
            if tp != outside[param]:
                raise ContractError(n.name, f"reads the outer field {param!r} as {tp}, it holds {outside[param]}")
            outer.append(param)
        elif tp in container:
            deps[param] = container[tp]
        else:
            raise ContractError(n.name, f"{param!r} is neither a board section nor a known dependency ({tp})")
    writes_outside = n.writes in outside
    target = outside if writes_outside else sections
    if n.writes not in target:
        raise ContractError(n.name, f"writes {n.writes!r}, which is not a section of the board")
    if n.returns != target[n.writes]:
        raise ContractError(n.name, f"returns {n.returns}, the section {n.writes!r} holds {target[n.writes]}")
    if n.writes in reads or n.writes in outer:
        raise ContractError(n.name, f"reads and writes {n.writes!r}: a node refines into a new section, never in place")
    return Bound(
        node=n, reads=tuple(reads), deps=deps, writes=n.writes, outside=tuple(outer), writes_outside=writes_outside
    )


def _checked(name: str, section: str, tp: Any, value: object) -> object:
    try:
        return TypeAdapter(tp).validate_python(value, strict=True)
    except ValidationError as e:
        raise ContractError(name, f"returned {type(value).__name__} for {section!r}: {e}") from e
