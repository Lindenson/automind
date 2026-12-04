"""Case.sync_cars: the cars as the legacy reading has them (it owns who a car is until slice S3), and
Case.confirm_cars: the intake card's yes (legacy until S2)."""

from __future__ import annotations

import pytest

from automind.core.domain.case import (
    Aspect,
    AutoMatched,
    Basis,
    CarIdentity,
    CarsSynced,
    Case,
    Condition,
    ConfirmAll,
    Confirmed,
    Declined,
    NamedVersion,
    NotFound,
    PickVariant,
    Proposed,
    Rejected,
    Skip,
    TooManyCars,
    UnknownModel,
    Unresolved,
    VersionsConfirmed,
    VersionsProposed,
    VersionVerdict,
)
from automind.core.kernel import CarKey, VariantId
from tests.core.conftest import SPORTAGE, TUCSON, found, propose, two_cars

P = VersionVerdict.PROPOSE
RIO = CarKey("car3")


def ident(key: CarKey, make: str, model: str, condition: Condition = Condition.UNKNOWN) -> CarIdentity:
    return CarIdentity(key=key, make=make, model=model, condition=condition)


def sportage(named: NamedVersion | None = None, *rejected: Rejected) -> CarIdentity:
    """The new Sportage of `two_cars()`, with what was named about its version and what was rejected."""
    return CarIdentity(
        key=SPORTAGE,
        make="Kia",
        model="Sportage",
        condition=Condition.NEW,
        named=named or NamedVersion(),
        rejected=rejected,
    )


# the cars of `two_cars()`: Tucson of unknown condition, a new Sportage
TUCSON_ID, SPORTAGE_ID = ident(TUCSON, "Hyundai", "Tucson"), ident(SPORTAGE, "Kia", "Sportage", Condition.NEW)


def proposed() -> Case:
    case, outcome = propose(two_cars(), {TUCSON: found("t1"), SPORTAGE: found("s1")}, {TUCSON: P, SPORTAGE: P})
    assert isinstance(outcome, VersionsProposed)
    return case


def test_the_same_cars_change_nothing() -> None:
    case = proposed()
    same, outcome = case.sync_cars((TUCSON_ID, SPORTAGE_ID))
    assert same is case and outcome == CarsSynced()


def test_a_new_car_joins_unresolved_and_the_question_stays() -> None:
    case = proposed()
    done, outcome = case.sync_cars((TUCSON_ID, SPORTAGE_ID, ident(RIO, "Kia", "Rio")))
    assert outcome == CarsSynced(added=(RIO,))
    assert done.car(RIO).version == Unresolved() and done.question == case.question
    assert [e.kind for e in done.events][-1] == "car_added"


def test_a_car_no_longer_named_leaves_and_closes_the_question_offering_it() -> None:
    case = proposed()
    assert case.question is not None
    done, outcome = case.sync_cars((SPORTAGE_ID,))
    assert outcome == CarsSynced(removed=(TUCSON,), closed=case.question.id)
    assert [c.key for c in done.cars] == [SPORTAGE] and done.question is None
    assert isinstance(done.car(SPORTAGE).version, Proposed)  # asked again by the table (row asked-again)
    assert [e.kind for e in done.events][-2:] == ["car_removed", "question_closed"]


@pytest.mark.parametrize(
    "changed",
    [
        ident(SPORTAGE, "Kia", "Sorento", Condition.NEW),
        ident(SPORTAGE, "Hyundai", "Sportage", Condition.NEW),
        ident(SPORTAGE, "Kia", "Sportage", Condition.USED),
        sportage(NamedVersion(engine="1.6 T-GDi")),
        sportage(None, Rejected(aspect=Aspect.VERSION, value="S1")),
    ],
    ids=["model", "make", "new-to-used", "named-engine", "rejected-version"],
)
def test_a_changed_car_is_reidentified(changed: CarIdentity) -> None:
    case = proposed()
    done, outcome = case.sync_cars((TUCSON_ID, changed))
    assert isinstance(outcome, CarsSynced) and outcome.reidentified == (SPORTAGE,) and outcome.closed is not None
    assert done.car(SPORTAGE).version == Unresolved()
    assert (done.car(SPORTAGE).make, done.car(SPORTAGE).model) == (changed.make, changed.model)
    assert done.car(SPORTAGE).rejected == changed.rejected and done.question is None


@pytest.mark.parametrize("condition", [Condition.NEW, Condition.USED])
def test_a_condition_made_precise_keeps_the_version(condition: Condition) -> None:
    case = proposed()  # Tucson's condition is unknown
    done, outcome = case.sync_cars((ident(TUCSON, "Hyundai", "Tucson", condition), SPORTAGE_ID))
    assert outcome == CarsSynced()
    assert done.car(TUCSON).condition is condition and done.car(TUCSON).version == case.car(TUCSON).version
    assert done.question == case.question


def test_a_confirmed_version_is_reset_when_its_car_changes() -> None:
    case = proposed()
    assert case.question is not None
    confirmed, _ = case.answer_versions(case.question.id, ConfirmAll())
    assert isinstance(confirmed.car(TUCSON).version, Confirmed)
    done, outcome = confirmed.sync_cars((ident(TUCSON, "Hyundai", "Kona"), SPORTAGE_ID))
    assert outcome == CarsSynced(reidentified=(TUCSON,))
    assert done.car(TUCSON).version == Unresolved() and done.car(SPORTAGE).version == confirmed.car(SPORTAGE).version


def test_spelling_is_not_a_change() -> None:
    case = proposed()
    done, outcome = case.sync_cars(
        (ident(TUCSON, "HYUNDAI", "tucson"), ident(SPORTAGE, "KIA", "sportage", Condition.NEW))
    )
    assert outcome == CarsSynced() and isinstance(done.car(TUCSON).version, Proposed)
    named, _ = done.sync_cars((TUCSON_ID, sportage(NamedVersion(engine="1.6 T-GDi"))))
    _, outcome = named.sync_cars((TUCSON_ID, sportage(NamedVersion(engine="1.6 t-gdi"))))
    assert outcome == CarsSynced()


def test_a_named_version_makes_the_basis_stated() -> None:
    synced, _ = two_cars().sync_cars((TUCSON_ID, sportage(NamedVersion(trim="GT-Line"))))
    assert synced.car(SPORTAGE).stated_version  # a property of what was named
    case, _ = propose(synced, {SPORTAGE: found("s1")}, {SPORTAGE: P})
    version = case.car(SPORTAGE).version
    assert isinstance(version, Proposed) and version.basis is Basis.STATED


def test_more_than_three_cars_change_nothing() -> None:
    case = proposed()
    four = tuple(ident(CarKey(f"c{i}"), "Kia", f"M{i}") for i in range(4))
    same, outcome = case.sync_cars(four)
    assert same is case and outcome == TooManyCars(count=4, limit=3)


def test_basis_survives_a_sync() -> None:
    case = proposed()
    assert case.question is not None
    picked, _ = case.answer_versions(case.question.id, PickVariant(car=TUCSON, variant=VariantId("t1")))
    done, _ = picked.sync_cars((TUCSON_ID, SPORTAGE_ID))
    assert done.car(TUCSON).version == Confirmed(variant=found("t1").best, basis=Basis.STATED)


# --- 3f: a renamed car keeps a version the catalogue finds fits the new words ------------------------------------
AUTOMATIC = sportage(NamedVersion(gearbox="automatic"))


def test_a_renamed_car_keeps_a_version_that_fits_the_new_words() -> None:
    case = proposed()
    done, outcome = case.sync_cars((TUCSON_ID, AUTOMATIC), agrees=frozenset({SPORTAGE}))
    assert outcome == CarsSynced()
    assert done.car(SPORTAGE).version == case.car(SPORTAGE).version and done.question == case.question
    assert done.car(SPORTAGE).named == AUTOMATIC.named  # the words follow, the version stays


def test_a_confirmed_version_that_fits_the_new_words_stays_confirmed() -> None:
    case = proposed()
    assert case.question is not None
    confirmed, _ = case.answer_versions(case.question.id, ConfirmAll())
    done, outcome = confirmed.sync_cars((TUCSON_ID, AUTOMATIC), agrees=frozenset({SPORTAGE}))
    assert outcome == CarsSynced()
    assert isinstance(done.car(SPORTAGE).version, Confirmed)


def test_a_renamed_car_the_catalogue_did_not_agree_on_is_found_again() -> None:
    done, outcome = proposed().sync_cars((TUCSON_ID, AUTOMATIC), agrees=frozenset({TUCSON}))
    assert isinstance(outcome, CarsSynced) and outcome.reidentified == (SPORTAGE,)
    assert done.car(SPORTAGE).version == Unresolved()


def test_another_car_is_found_again_whatever_the_catalogue_says() -> None:
    sorento = ident(SPORTAGE, "Kia", "Sorento", Condition.NEW)
    done, outcome = proposed().sync_cars((TUCSON_ID, sorento), agrees=frozenset({SPORTAGE}))
    assert isinstance(outcome, CarsSynced) and outcome.reidentified == (SPORTAGE,)
    assert done.car(SPORTAGE).version == Unresolved()


def test_a_declined_car_renamed_is_looked_up_again() -> None:
    case = proposed()
    assert case.question is not None
    skipped, _ = case.answer_versions(case.question.id, Skip())
    assert isinstance(skipped.car(SPORTAGE).version, Declined)
    done, outcome = skipped.sync_cars((TUCSON_ID, AUTOMATIC), agrees=frozenset({SPORTAGE}))
    assert isinstance(outcome, CarsSynced) and SPORTAGE in outcome.reidentified
    assert done.car(SPORTAGE).version == Unresolved()


def test_the_year_named_is_part_of_what_was_named() -> None:
    year = sportage(NamedVersion(year=2019))
    assert year.renames(proposed().car(SPORTAGE)) and not year.resets(proposed().car(SPORTAGE))
    _, outcome = proposed().sync_cars((TUCSON_ID, year))
    assert isinstance(outcome, CarsSynced) and outcome.reidentified == (SPORTAGE,)


# --- Case.confirm_cars ---------------------------------------------------------------------------------------------
def test_confirm_cars_confirms_proposed_and_auto_matched_only() -> None:
    three = two_cars().sync_cars((TUCSON_ID, SPORTAGE_ID, ident(RIO, "Kia", "Rio")))[0]
    case, _ = propose(
        three,
        {TUCSON: found("t1", "t2"), SPORTAGE: found("s1"), RIO: NotFound()},
        {TUCSON: P, SPORTAGE: VersionVerdict.AUTO_ACCEPT, RIO: VersionVerdict.ASK_MODEL},
    )
    assert isinstance(case.car(SPORTAGE).version, AutoMatched) and case.question is not None
    done, outcome = case.confirm_cars()
    assert outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done.car(TUCSON).version == Confirmed(variant=found("t1").best, basis=Basis.LOOKED_UP)
    assert done.car(SPORTAGE).version == Confirmed(variant=found("s1").best, basis=Basis.LOOKED_UP)
    assert done.car(RIO).version == UnknownModel()
    assert done.question is None and [e.kind for e in done.events][-1] == "question_closed"


def test_confirm_cars_leaves_unresolved_cars_and_with_nothing_to_confirm_changes_nothing() -> None:
    case = two_cars()
    same, outcome = case.confirm_cars()
    assert same is case and outcome == VersionsConfirmed(cars=())
