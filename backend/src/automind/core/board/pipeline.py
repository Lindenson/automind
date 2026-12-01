"""`Pipeline`: nodes bound to one board class and one dependency container, with every contract checked."""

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
    """A node after binding: which sections it reads, which dependencies it gets, which section it writes."""

    node: Node
    reads: tuple[str, ...]
    deps: dict[str, object]
    writes: str


class Pipeline:
    """Binds nodes to `board` and `container` (dependency type → instance). A node may read one member of a union
    section (`action: ConfirmVersions` of `action: Action`); the member is checked on every run. Raises ContractError
    at construction for
    any broken contract: an unknown or mistyped section, a missing dependency, a return type that is not the type of the
    section it writes, or a section written by two nodes (one writer per section, spec B3)."""

    def __init__(self, board: type[BoardBase], nodes: Iterable[Node], container: Mapping[type, object]) -> None:
        self.board = board
        sections = board.sections()
        self._bound: dict[str, Bound] = {}
        writers: dict[str, str] = {}
        for n in nodes:
            bound = _bind(n, sections, container)
            if bound.writes in writers:
                raise ContractError(n.name, f"writes {bound.writes!r}, already written by {writers[bound.writes]!r}")
            writers[bound.writes] = n.name
            self._bound[n.name] = bound
        self.writers = writers

    def bound(self, name: str) -> Bound:
        return self._bound[name]

    async def run(self, name: str, board: BoardBase) -> BoardBase:
        """Run node `name` on `board`; the next board. Raises ContractError when a section it reads is not on the
        board, or when what it returns does not fit the section it writes."""
        b = self._bound[name]
        args: dict[str, object] = dict(b.deps)
        for section in b.reads:
            value = getattr(board, section)
            if value is None:
                raise ContractError(name, f"reads {section!r}, which is not on the board yet")
            args[section] = _checked(name, section, b.node.params[section], value)
        result = await b.node.body(**args)
        return board.written(b.writes, _checked(name, b.writes, self.board.sections()[b.writes], result))


def _bind(n: Node, sections: dict[str, Any], container: Mapping[type, object]) -> Bound:
    reads, deps = [], {}
    for param, tp in n.params.items():
        if param in sections:
            if tp != sections[param] and tp not in get_args(sections[param]):
                raise ContractError(n.name, f"reads {param!r} as {tp}, the board holds {sections[param]}")
            reads.append(param)
        elif tp in container:
            deps[param] = container[tp]
        else:
            raise ContractError(n.name, f"{param!r} is neither a board section nor a known dependency ({tp})")
    if n.writes not in sections:
        raise ContractError(n.name, f"writes {n.writes!r}, which is not a section of the board")
    if n.returns != sections[n.writes]:
        raise ContractError(n.name, f"returns {n.returns}, the section {n.writes!r} holds {sections[n.writes]}")
    if n.writes in reads:
        raise ContractError(n.name, f"reads and writes {n.writes!r}: a node refines into a new section, never in place")
    return Bound(node=n, reads=tuple(reads), deps=deps, writes=n.writes)


def _checked(name: str, section: str, tp: Any, value: object) -> object:
    try:
        return TypeAdapter(tp).validate_python(value, strict=True)
    except ValidationError as e:
        raise ContractError(name, f"returned {type(value).__name__} for {section!r}: {e}") from e
