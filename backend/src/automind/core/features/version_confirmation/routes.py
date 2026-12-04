"""Where the turn goes after the feature's nodes, and the feature's fragment of the one turn graph (spec 019 §3.1):
data the composition root connects; no LangGraph here (K2)."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

from automind.core.board import Card, Fragment, NoCard, NodeKind, Route
from automind.core.domain.case import AnswerIgnored, NeedsReading, VersionsSkipped
from automind.core.features.version_confirmation.dto import VersionsAnswered


class Exit(StrEnum):
    """Where the turn leaves the feature; `app/graph.py` connects each exit."""

    ASSESS = "assess"  # assess the cars again, then the policy decides
    REREAD = "reread"  # read the typed words as a new message, the question still open
    END = "end"  # a stale button: nothing changed, the turn ends
    SKIPPED = "skipped"  # "skip" pressed: the turn ends asking which version the person means (spec 019 3d)


class AfterPrepare(StrEnum):
    WAIT = "wait"
    ASSESS = "assess"


class AfterApply(StrEnum):
    REREAD = "reread"
    END = "end"
    SKIPPED = "skipped"
    ASSESS = "assess"


class AfterTyped(StrEnum):
    SKIPPED = "skipped"
    ASSESS = "assess"


class Onward(StrEnum):
    """After a node that always leaves the same way."""

    ASSESS = "assess"


class VersionsBoard(Protocol):
    @property
    def versions_card(self) -> Card | NoCard | None: ...
    @property
    def versions_answered(self) -> VersionsAnswered | None: ...
    @property
    def typed_answered(self) -> VersionsAnswered | None: ...


def after_prepare(board: VersionsBoard) -> AfterPrepare:
    return AfterPrepare.WAIT if isinstance(board.versions_card, Card) else AfterPrepare.ASSESS


def after_apply(board: VersionsBoard) -> AfterApply:
    match board.versions_answered.outcome if board.versions_answered else None:
        case NeedsReading():
            return AfterApply.REREAD
        case AnswerIgnored():
            return AfterApply.END
        case VersionsSkipped():
            return AfterApply.SKIPPED
        case None:
            raise AssertionError("after_apply runs after apply_variants, which always writes versions_answered")
        case _:
            return AfterApply.ASSESS


def after_typed(board: VersionsBoard) -> AfterTyped:
    """A typed answer is never free text, so it is never read again: a no skips like the button (the composition
    decides whether the rest of the message goes on), anything else, a stale question too, assesses the cars."""
    answered = board.typed_answered.outcome if board.typed_answered else None
    return AfterTyped.SKIPPED if isinstance(answered, VersionsSkipped) else AfterTyped.ASSESS


def onward(board: VersionsBoard) -> Onward:
    """The intake card's yes: assess the cars again."""
    return Onward.ASSESS


FRAGMENT: Fragment[VersionsBoard, Exit] = Fragment(
    name="versions",
    exits=Exit,
    nodes={
        "prepare_variants": NodeKind.STEP,
        "wait_versions": NodeKind.WAIT,
        "apply_variants": NodeKind.STEP,
        "apply_typed": NodeKind.STEP,
        "confirm_cars": NodeKind.STEP,
    },
    entries={"start": "prepare_variants", "typed": "apply_typed", "confirm": "confirm_cars"},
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
            leave={
                AfterApply.REREAD: Exit.REREAD,
                AfterApply.END: Exit.END,
                AfterApply.SKIPPED: Exit.SKIPPED,
                AfterApply.ASSESS: Exit.ASSESS,
            },
        ),
        "apply_typed": Route(
            after_typed, AfterTyped, leave={AfterTyped.SKIPPED: Exit.SKIPPED, AfterTyped.ASSESS: Exit.ASSESS}
        ),
        "confirm_cars": Route(onward, Onward, leave={Onward.ASSESS: Exit.ASSESS}),
    },
    then={"wait_versions": "apply_variants"},
)
