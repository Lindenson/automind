"""Where the turn goes after the feature's nodes: functions of the board, used as LangGraph conditional edges."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from automind.core.board import Card, NoCard
from automind.core.domain.case import AnswerIgnored, NeedsReading
from automind.core.features.version_confirmation.dto import VersionsAnswered


class Next(StrEnum):
    WAIT = "wait_versions"
    APPLY = "apply_variants"
    ASSESS = "assess"  # outside the feature: assess the cars again, then the policy decides
    REREAD = "reread"  # outside the feature: read the typed words as a new message, the question still open
    END = "end"


class VersionsBoard(Protocol):
    @property
    def versions_card(self) -> Card | NoCard | None: ...
    @property
    def versions_answered(self) -> VersionsAnswered | None: ...


def after_prepare(board: VersionsBoard) -> Next:
    return Next.WAIT if isinstance(board.versions_card, Card) else Next.ASSESS


def after_apply(board: VersionsBoard) -> Next:
    match board.versions_answered.outcome if board.versions_answered else None:
        case NeedsReading():
            return Next.REREAD
        case AnswerIgnored():
            return Next.END
        case None:
            raise AssertionError("after_apply runs after apply_variants, which always writes versions_answered")
        case _:
            return Next.ASSESS
