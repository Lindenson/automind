"""The legacy graph as an opaque fragment of the one turn graph (spec 019 §3.3): the assembly sees its entry and its
exits, never its inside. It writes no board section; what it hands the board goes through declared seams
(`seams.py`, from step 1b on). Deleted piece by piece as the slices take its nodes."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Protocol

from automind.chat.dialog import graph as legacy
from automind.chat.dialog.state import PER_TURN_RESET, TurnState
from automind.chat.dialog.turn.context import TurnContext
from automind.core.board import Opaque
from automind.core.kernel import ContractError

DEFAULT_LANGUAGE: str = PER_TURN_RESET["language"]  # the legacy turn's language until `interpret` reads it


class LegacyExit(StrEnum):
    """Where the legacy graph hands the turn to a core fragment. None yet: it ends every turn itself (1b adds the
    policy's way into the versions fragment)."""


LEGACY = Opaque(name="legacy", exits=LegacyExit, entries={"turn": "load_case"})


class StateGraphLike(Protocol):
    def add_node(self, *args: object, **kwargs: object) -> object: ...
    def add_edge(self, start_key: str, end_key: str) -> object: ...
    def add_conditional_edges(self, *args: object, **kwargs: object) -> object: ...


def install_legacy(graph: StateGraphLike, exits: Mapping[StrEnum, str | None]) -> None:
    """Add the legacy nodes and edges to `graph`. `exits`: where the assembly sends each exit; none is wired yet."""
    if exits:
        raise ContractError(LEGACY.name, f"exits {sorted(exits)} are not wired into the legacy graph yet")
    legacy.install(graph)


__all__ = ["DEFAULT_LANGUAGE", "LEGACY", "LegacyExit", "TurnContext", "TurnState", "install_legacy"]
