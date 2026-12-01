"""Case.propose_versions and Case.answer_versions: outcomes, invariants, events."""

from __future__ import annotations

import pytest

from automind.core.domain.case import (
    AnswerIgnored,
    Basis,
    CarDropped,
    ConfirmAll,
    Confirmed,
    FreeText,
    NeedsReading,
    NotFound,
    NothingToPropose,
    PickVariant,
    Proposed,
    RemoveCar,
    Skip,
    UnknownModel,
    Unresolved,
    VersionsConfirmed,
    VersionsProposed,
    VersionsSkipped,
    VersionVerdict,
)
from automind.core.kernel import InvariantViolated, QuestionId, VariantId
from tests.core.conftest import SPORTAGE, TUCSON, found, two_cars

P = VersionVerdict.PROPOSE


def proposed_case():
    case, outcome = two_cars().propose_versions(
        {TUCSON: found("t1", "t2", "t3", "t4"), SPORTAGE: found("s1")}, {TUCSON: P, SPORTAGE: P}
    )
    assert isinstance(outcome, VersionsProposed)
    return case, outcome


def test_propose_opens_one_question_with_best_first_and_two_alternatives() -> None:
    case, outcome = proposed_case()
    assert case.question is not None and case.question.id == outcome.question
    tucson = outcome.choices[0]
    assert (tucson.proposed.id, [a.id for a in tucson.alternatives]) == ("t1", ["t2", "t3"])
    assert [e.kind for e in case.events] == ["version_proposed", "version_proposed", "question_opened"]


def test_nothing_to_propose_when_every_car_is_settled_or_unknown() -> None:
    case, outcome = two_cars().propose_versions(
        {TUCSON: found("t1"), SPORTAGE: NotFound(closest=("Sorento",))},
        {TUCSON: VersionVerdict.AUTO_ACCEPT, SPORTAGE: VersionVerdict.ASK_MODEL},
    )
    assert outcome == NothingToPropose(accepted=(TUCSON,), unknown=(SPORTAGE,))
    assert case.question is None
    assert case.car(SPORTAGE).version == UnknownModel(closest=("Sorento",))


def test_asked_again_keeps_the_earlier_proposal_first_even_if_the_lookup_lost_it() -> None:
    case, _ = proposed_case()
    again, outcome = case.propose_versions({TUCSON: found("t9"), SPORTAGE: NotFound()}, {TUCSON: P, SPORTAGE: P})
    assert isinstance(outcome, VersionsProposed)
    assert [c.proposed.id for c in outcome.choices] == ["t1", "s1"]
    assert [e.kind for e in again.events][-4:] == [
        "question_closed",
        "version_proposed",
        "version_proposed",
        "question_opened",
    ]


def test_a_verdict_that_needs_versions_without_any_is_refused() -> None:
    with pytest.raises(InvariantViolated):
        two_cars().propose_versions({TUCSON: NotFound()}, {TUCSON: P})


def test_verdicts_and_lookups_must_cover_the_same_cars() -> None:
    with pytest.raises(InvariantViolated):
        two_cars().propose_versions({TUCSON: found("t1")}, {SPORTAGE: P})


def test_confirm_all_and_choose_for_me() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, ConfirmAll(chosen_for_me=True))
    assert outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done.question is None
    assert all(isinstance(c.version, Confirmed) and c.version.basis is Basis.ASSUMED for c in done.cars)


def test_pick_an_alternative_confirms_it_and_the_rest() -> None:
    case, q = proposed_case()
    done, _ = case.answer_versions(q.question, PickVariant(car=TUCSON, variant=VariantId("t3")))
    assert done.car(TUCSON).version == Confirmed(variant=q.choices[0].alternatives[1], basis=Basis.STATED)
    assert isinstance(done.car(SPORTAGE).version, Confirmed)


def test_pick_of_a_version_never_offered_changes_nothing() -> None:
    case, q = proposed_case()
    same, outcome = case.answer_versions(q.question, PickVariant(car=TUCSON, variant=VariantId("t4")))
    assert isinstance(outcome, AnswerIgnored) and same == case


def test_skip_drops_the_proposals_and_closes_the_question() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, Skip())
    assert outcome == VersionsSkipped() and done.question is None
    assert all(c.version == Unresolved() for c in done.cars)


def test_remove_car_closes_the_question_and_keeps_the_other_proposal() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, RemoveCar(car=TUCSON))
    assert outcome == CarDropped(car=TUCSON)
    assert [c.key for c in done.cars] == [SPORTAGE] and done.question is None
    assert isinstance(done.car(SPORTAGE).version, Proposed)


def test_typed_words_keep_the_question_open() -> None:
    case, q = proposed_case()
    same, outcome = case.answer_versions(q.question, FreeText(text="да, но дизель"))
    assert outcome == NeedsReading(text="да, но дизель", question=q.question)
    assert same.question == case.question


def test_a_stale_question_changes_nothing() -> None:
    case, _ = proposed_case()
    same, outcome = case.answer_versions(QuestionId("old"), ConfirmAll())
    assert isinstance(outcome, AnswerIgnored) and same == case


def test_invariant_a_question_offers_only_proposed_cars() -> None:
    case, _ = proposed_case()
    with pytest.raises(InvariantViolated):
        case._next(cars=two_cars().cars)  # the cars lost their proposals, the question would stay open


def test_committed_moves_the_revision_and_hands_over_the_events() -> None:
    case, _ = proposed_case()
    stored, events = case.committed()
    assert (stored.revision, stored.events, len(events)) == (1, (), 3)
