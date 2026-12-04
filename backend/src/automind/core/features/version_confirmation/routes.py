"""Where the turn goes after the feature's nodes, and the feature's fragment of the one turn graph (spec 019 §3.1):
data the composition root connects; no LangGraph here (K2)."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from automind.core.board import Card, Fragment, NoCard, NodeKind, Route
from automind.core.domain.case import AnswerIgnored, NeedsReading
from automind.core.features.version_confirmation.dto import VersionsAnswered


class Exit(StrEnum):
    """Where the turn leaves the feature; `app/graph.py` connects each exit."""

    ASSESS = "assess"  # assess the cars again, then the policy decides
    REREAD = "reread"  # read the typed words as a new message, the question still open
    END = "end"  # a stale button: nothing changed, the turn ends


class AfterPrepare(StrEnum):
    WAIT = "wait"
    ASSESS = "assess"


class AfterApply(StrEnum):
    REREAD = "reread"
    END = "end"
    ASSESS = "assess"


class VersionsBoard(Protocol):
    @property
    def versions_card(self) -> Card | NoCard | None: ...
    @property
    def versions_answered(self) -> VersionsAnswered | None: ...


def after_prepare(board: VersionsBoard) -> AfterPrepare:
    return AfterPrepare.WAIT if isinstance(board.versions_card, Card) else AfterPrepare.ASSESS


def after_apply(board: VersionsBoard) -> AfterApply:
    match board.versions_answered.outcome if board.versions_answered else None:
        case NeedsReading():
            return AfterApply.REREAD
        case AnswerIgnored():
            return AfterApply.END
        case None:
            raise AssertionError("after_apply runs after apply_variants, which always writes versions_answered")
        case _:
            return AfterApply.ASSESS


FRAGMENT: Fragment[VersionsBoard, Exit] = Fragment(
    name="versions",
    exits=Exit,
    nodes={"prepare_variants": NodeKind.STEP, "wait_versions": NodeKind.WAIT, "apply_variants": NodeKind.STEP},
    entries={"start": "prepare_variants"},
    routes={
        "prepare_variants": Route(
            after_prepare,
            AfterPrepare,
            goto={AfterPrepare.WAIT: "wait_versions"},
            leave={AfterPrepare.ASSESS: Exit.ASSESS},
        ),
        "apply_variants": Route(
            after_apply,
            AfterApply,
            leave={AfterApply.REREAD: Exit.REREAD, AfterApply.END: Exit.END, AfterApply.ASSESS: Exit.ASSESS},
        ),
    },
    then={"wait_versions": "apply_variants"},
)
