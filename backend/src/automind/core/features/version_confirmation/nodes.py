"""The feature's nodes: adapters between the board and the use cases. Each reads its sections, builds a command,
calls one use case and returns the section it writes. No logic: a node that needs an `if` on the domain is a use case
or a view that is missing (spec B5)."""

from __future__ import annotations

from automind.core.board import AnswerWait, Card, NoCard, TurnInput, UserAnswer, node, open_card
from automind.core.features.version_confirmation.answers import versions_answer
from automind.core.features.version_confirmation.dto import (
    AnswerVersionsCmd,
    ConfirmVersions,
    ProposeVersionsCmd,
    VersionsAnswered,
)
from automind.core.features.version_confirmation.usecases import AnswerVersions, ProposeVersions
from automind.core.features.version_confirmation.view import card_of


@node("prepare_variants", writes="versions_card")
async def prepare_variants(turn: TurnInput, action: ConfirmVersions, propose: ProposeVersions) -> Card | NoCard:
    """Called: policy chose CONFIRM_VERSIONS. Next: wait_versions (a card) or assess (no card)."""
    return card_of(await propose(ProposeVersionsCmd(case=turn.case_id, cars=action.cars)))


@node("wait_versions", writes="versions_reply")
async def wait_versions(versions_card: Card | NoCard, wait: AnswerWait) -> UserAnswer:
    """Called: prepare_variants opened a card. Pauses the turn until the person answers. Next: apply_variants."""
    return wait.ask(open_card("wait_versions", versions_card))


@node("apply_variants", writes="versions_answered")
async def apply_variants(turn: TurnInput, versions_reply: UserAnswer, answer: AnswerVersions) -> VersionsAnswered:
    """Called: the person answered the card. Next: reread (typed words), end (stale button) or assess."""
    cmd = AnswerVersionsCmd(case=turn.case_id, question=versions_reply.question, answer=versions_answer(versions_reply))
    return await answer(cmd)


NODES = (prepare_variants, wait_versions, apply_variants)
