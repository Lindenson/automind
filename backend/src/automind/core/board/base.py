"""The base of every board: frozen, no unknown fields, every section optional except the turn's input."""

from __future__ import annotations

import types
from typing import Any, Union, get_args, get_origin, get_type_hints

from pydantic import BaseModel, ConfigDict


class BoardBase(BaseModel):
    """Subclass it once in the composition root (`automind.core.app`), one field per section, and add the process
    invariants as model validators there."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    @classmethod
    def sections(cls) -> dict[str, Any]:
        """Section name → its type, without the `| None` of an optional section."""
        hints = get_type_hints(cls)
        return {name: without_none(hints[name]) for name in cls.model_fields}

    def written(self, section: str, value: object) -> BoardBase:
        """The next board with `section` set to `value`, validated (the board's invariants run)."""
        return type(self).model_validate({**dict(self), section: value})


def without_none(tp: Any) -> Any:
    """`X | None` → `X`; `A | B | None` → `A | B`; anything else unchanged."""
    if get_origin(tp) not in (Union, types.UnionType):
        return tp
    args = tuple(a for a in get_args(tp) if a is not type(None))
    if len(args) == 1:
        return args[0]
    union: Any = args[0]
    for a in args[1:]:
        union = union | a
    return union
