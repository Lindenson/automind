"""`@node`: a graph node whose contract is its signature. Parameters named like board sections are the sections it
reads; other parameters are dependencies, injected by type; the return value is the one section it writes. The
contract is checked when a `Pipeline` binds the node to a board.

    @node("prepare_variants", writes="versions_card")
    async def prepare_variants(turn: TurnInput, action: ConfirmVersions, propose: ProposeVersions) -> Card | NoCard:
        ...

`turn`, `action` are board sections (by name, type checked); `propose` is a dependency (by type); the return type
must be the type of the `versions_card` section."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, get_type_hints

from automind.core.kernel import ContractError

NodeBody = Callable[..., Awaitable[Any]]


@dataclass(frozen=True)
class Node:
    """A declared node: its id (stable: checkpoints resume by it), its parameters and its return type."""

    name: str
    writes: str
    body: NodeBody
    params: dict[str, Any]
    returns: Any


def node(name: str, *, writes: str) -> Callable[[NodeBody], Node]:
    """Declare node `name` writing section `writes`. The body must be `async`, fully annotated, no *args / **kwargs."""

    def declare(body: NodeBody) -> Node:
        if not inspect.iscoroutinefunction(body):
            raise ContractError(name, "a node body must be async")
        hints = get_type_hints(body)
        signature = inspect.signature(body)
        params: dict[str, Any] = {}
        for p in signature.parameters.values():
            if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) or p.name not in hints:
                raise ContractError(name, f"parameter {p.name!r} must be named and annotated")
            params[p.name] = hints[p.name]
        if "return" not in hints:
            raise ContractError(name, "the return type (the section it writes) must be annotated")
        return Node(name=name, writes=writes, body=body, params=params, returns=hints["return"])

    return declare
