"""The seams between the legacy graph and the board (spec 019 §3.3): STEP nodes of ordinary fragments that read the
legacy `TurnState` fields listed in `OUTSIDE` and write a board section (legacy → board), or read board sections and
write one of those fields (board → legacy). The enumerated exception to "no dictionaries in core nodes" (C9):
`tests/core/architecture/test_seams.py` pins the fields and that only this module's nodes touch them. A seam is
deleted with the legacy node it serves.

    seam              reads                      writes            between
    versions_action   decision (the policy's)    action            legacy policy → versions.start
    typed_answer      request_kind + the open    versions_typed    legacy identify → versions.typed (plan-1b 3a)
                      question of the case file
    reread_answer     versions_answered          user_text         versions REREAD → legacy interpret

Each seam is a fragment of one node that leaves by its only exit, `Go.ON`; `app/graph.py` connects it."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

from automind.chat.dialog.state import DecisionState
from automind.chat.domain.decision import RequestKind
from automind.core.adapters.legacy.turn import OpenQuestion
from automind.core.board import Fragment, NodeKind, Route, node
from automind.core.domain.case import NeedsReading
from automind.core.features.version_confirmation.dto import ConfirmVersions, VersionsAnswered, VersionsTyped
from automind.core.kernel import CarKey, ContractError

OUTSIDE: Mapping[str, object] = {
    "decision": DecisionState,  # read: the legacy policy's action, → board `action`
    "request_kind": RequestKind | None,  # read: the interpreter's name of a typed answer, → board `versions_typed`
    "user_text": str,  # written: typed words on the versions card, read again by the legacy `interpret`
}

TYPED: Mapping[RequestKind, str] = {"confirm_yes": "yes", "choose_for_me": "choose_for_me", "confirm_no": "no"}


class Go(StrEnum):
    """A seam's only way out."""

    ON = "on"


def onward(board: object) -> Go:
    return Go.ON


@node("versions_action", writes="action")
async def versions_action(decision: DecisionState) -> ConfirmVersions:
    """The policy chose CONFIRM_VARIANTS for these cars: the versions fragment's action."""
    return ConfirmVersions(cars=tuple(CarKey(k) for k in decision.get("cars", [])))


@node("typed_answer", writes="versions_typed")
async def typed_answer(request_kind: RequestKind | None, open_question: OpenQuestion) -> VersionsTyped:
    """The interpreter named the typed words a yes, a "choose for me" or a no to the open versions card."""
    if request_kind is None or request_kind not in TYPED:
        raise ContractError("typed_answer", f"{request_kind!r} is not a typed answer to the versions card")
    return VersionsTyped.model_validate({"question": await open_question(), "answer": TYPED[request_kind]})


@node("reread_answer", writes="user_text")
async def reread_answer(versions_answered: VersionsAnswered) -> str:
    """Typed words on the card: the legacy interpreter reads them as the person's message."""
    outcome = versions_answered.outcome
    if not isinstance(outcome, NeedsReading):
        raise ContractError("reread_answer", f"the card's answer came to {outcome.kind}, not words to read")
    return outcome.text


def _seam(name: str, at: str) -> Fragment[object, Go]:
    return Fragment(
        name=name,
        exits=Go,
        nodes={at: NodeKind.STEP},
        entries={"start": at},
        routes={at: Route(onward, Go, leave={Go.ON: Go.ON})},
    )


POLICY = _seam("versions_from_policy", "versions_action")
TYPED_ANSWER = _seam("versions_typed_answer", "typed_answer")
REREAD = _seam("versions_reread", "reread_answer")

FRAGMENTS = (POLICY, TYPED_ANSWER, REREAD)
NODES = (versions_action, typed_answer, reread_answer)
