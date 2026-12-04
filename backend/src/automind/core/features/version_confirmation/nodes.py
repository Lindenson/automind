"""The feature's nodes: adapters between the board and the use cases. Each reads its sections, builds a command,
calls one use case and returns the section it writes. No logic: a node that needs an `if` on the domain is a use case
or a view that is missing (spec B5)."""

from __future__ import annotations

from automind.core.board import AnswerWait, Card, NoCard, TurnInput, UserAnswer, node, open_card
from automind.core.features.version_confirmation.answers import typed_answer, versions_answer
from automind.core.features.version_confirmation.dto import (
    AnswerVersionsCmd,
    CarsConfirmed,
    ConfirmCarsCmd,
    ConfirmVersions,
    ProposeVersionsCmd,
    VersionsAnswered,
    VersionsTyped,
)
from automind.core.features.version_confirmation.usecases import AnswerVersions, ConfirmCars, ProposeVersions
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


@node("apply_typed", writes="typed_answered")
async def apply_typed(turn: TurnInput, versions_typed: VersionsTyped, answer: AnswerVersions) -> VersionsAnswered:
    """Called: the person typed a yes, a "choose for me" or a no to the card (entry `typed`). Next: assess."""
    cmd = AnswerVersionsCmd(case=turn.case_id, question=versions_typed.question, answer=typed_answer(versions_typed))
    return await answer(cmd)


@node("confirm_cars", writes="cars_confirmed")
async def confirm_cars(turn: TurnInput, confirm: ConfirmCars) -> CarsConfirmed:
    """Called: the person said yes on the intake card (entry `confirm`). Next: assess."""
    return await confirm(ConfirmCarsCmd(case=turn.case_id))


NODES = (prepare_variants, wait_versions, apply_variants, apply_typed, confirm_cars)
