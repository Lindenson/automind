"""The feature's use cases on the in-memory adapters and the real ZEN engine."""

from __future__ import annotations

import pytest

from automind.core.adapters.memory import InMemoryCases, StaticCatalogue
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import (
    AutoMatched,
    ConfirmAll,
    Confirmed,
    Found,
    FreeText,
    Lead,
    NeedsReading,
    NothingToPropose,
    Proposed,
    VersionsConfirmed,
    VersionsProposed,
)
from automind.core.features.version_confirmation.dto import AnswerVersionsCmd, ConfirmCarsCmd, ProposeVersionsCmd
from automind.core.features.version_confirmation.usecases import AnswerVersions, ConfirmCars, ProposeVersions
from automind.core.ports import VersionConflict
from tests.core.conftest import CASE, SPORTAGE, TUCSON, found, two_cars, world

CATALOGUE = {("Hyundai", "Tucson"): found("t1", "t2"), ("Kia", "Sportage"): found("s1")}


async def test_propose_asks_for_the_ambiguous_car_and_takes_the_only_fit() -> None:
    cases, catalogue = world(two_cars(), CATALOGUE)
    proposal = await ProposeVersions(cases, catalogue, ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(TUCSON, SPORTAGE))
    )
    assert isinstance(proposal.outcome, VersionsProposed)
    assert [c.car for c in proposal.outcome.choices] == [TUCSON] and proposal.outcome.accepted == (SPORTAGE,)
    assert [t.rule for t in proposal.decided_by] == ["ambiguous", "only-fit", "new-open", "new-auto"]
    stored = await cases.load(CASE)
    assert isinstance(stored.car(TUCSON).version, Proposed) and isinstance(stored.car(SPORTAGE).version, AutoMatched)
    assert stored.revision == 1 and [e.kind for e in cases.published][-1] == "question_opened"


async def test_used_car_is_always_proposed() -> None:
    cases, catalogue = world(two_cars(used=True), CATALOGUE)
    proposal = await ProposeVersions(cases, catalogue, ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(SPORTAGE,))
    )
    assert isinstance(proposal.outcome, VersionsProposed) and proposal.decided_by[0].rule == "used-car"


async def test_a_used_car_with_a_clear_winner_gets_alternatives() -> None:
    """D17: the clear winner of a used car is proposed with the other candidates (before 019 it came alone)."""
    clear = Found(variants=found("s1", "s2", "s3").variants, lead=Lead.CLEAR)
    cases, catalogue = world(two_cars(used=True), {("Kia", "Sportage"): clear})
    proposal = await ProposeVersions(cases, catalogue, ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(SPORTAGE,))
    )
    assert isinstance(proposal.outcome, VersionsProposed)
    (choice,) = proposal.outcome.choices
    assert [t.rule for t in proposal.decided_by] == ["used-car", "used-list"]
    assert (choice.proposed.id, [v.id for v in choice.alternatives]) == ("s1", ["s2", "s3"])


async def test_unknown_model_gives_no_card() -> None:
    cases, catalogue = world(two_cars(), {})
    proposal = await ProposeVersions(cases, catalogue, ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(TUCSON,))
    )
    assert proposal.outcome == NothingToPropose(unknown=(TUCSON,))


async def test_answer_confirms_and_saves_but_typed_words_save_nothing() -> None:
    cases, catalogue = world(two_cars(), CATALOGUE)
    proposal = await ProposeVersions(cases, catalogue, ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(TUCSON,))
    )
    question = proposal.outcome.question  # type: ignore[union-attr]
    answer = AnswerVersions(cases)
    typed = await answer(AnswerVersionsCmd(case=CASE, question=question, answer=FreeText(text="а дизель?")))
    assert isinstance(typed.outcome, NeedsReading) and (await cases.load(CASE)).revision == 1
    done = await answer(AnswerVersionsCmd(case=CASE, question=question, answer=ConfirmAll()))
    assert done.outcome == VersionsConfirmed(cars=(TUCSON,)) and (await cases.load(CASE)).revision == 2


async def test_the_intake_cards_yes_confirms_what_was_proposed_or_taken_and_saves_only_then() -> None:
    cases, catalogue = world(two_cars(), CATALOGUE)
    confirm = ConfirmCars(cases)
    nothing = await confirm(ConfirmCarsCmd(case=CASE))
    assert nothing.outcome == VersionsConfirmed(cars=()) and (await cases.load(CASE)).revision == 0
    await ProposeVersions(cases, catalogue, ZenDecisionEngine())(ProposeVersionsCmd(case=CASE, cars=(TUCSON, SPORTAGE)))
    done = await confirm(ConfirmCarsCmd(case=CASE))
    stored = await cases.load(CASE)
    assert done.outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE)) and stored.revision == 2
    assert all(isinstance(c.version, Confirmed) for c in stored.cars) and stored.question is None


class FlakyCases(InMemoryCases):
    """Someone else saves the case once, between our load and our save."""

    def __init__(self, *args: object) -> None:
        super().__init__(*args)  # type: ignore[arg-type]
        self.raced = False

    async def save(self, case):  # type: ignore[no-untyped-def]
        if not self.raced:
            self.raced = True
            await super().save(await self.load(case.id))
        return await super().save(case)


async def test_a_conflict_is_retried_once_from_a_fresh_load() -> None:
    cases = FlakyCases(two_cars())
    proposal = await ProposeVersions(cases, StaticCatalogue(CATALOGUE), ZenDecisionEngine())(
        ProposeVersionsCmd(case=CASE, cars=(TUCSON,))
    )
    assert isinstance(proposal.outcome, VersionsProposed) and (await cases.load(CASE)).revision == 2


async def test_a_second_conflict_propagates() -> None:
    class AlwaysRaced(InMemoryCases):
        async def save(self, case):  # type: ignore[no-untyped-def]
            raise VersionConflict(case.id, case.revision, case.revision + 1)

    with pytest.raises(VersionConflict):
        await ProposeVersions(AlwaysRaced(two_cars()), StaticCatalogue(CATALOGUE), ZenDecisionEngine())(
            ProposeVersionsCmd(case=CASE, cars=(TUCSON,))
        )
