"""Spec 019 plan-1b 3d: the versions fragment runs once per identification key and turn. The key changes when the
person says something new about the car or the ladder finds a version later in the same turn."""

from __future__ import annotations

from automind.chat.dialog.policy.rules.confirm import Versions, versions_done
from automind.chat.domain.case import CaseFile, LadderFound, LadderMemo
from automind.chat.domain.decision import Action
from automind.core.adapters.legacy.identities import identification_key

from .builder import config, situation
from .test_policy import NEW_GOLF, USED_PRADO, case, ready


def check(c: CaseFile, done: frozenset[str] = frozenset()):  # type: ignore[no-untyped-def]
    s = situation(c).model_copy(update={"versions_done": done})
    return Versions().check(s, config())


def test_unsettled_and_proposed_versions_go_to_the_fragment_settled_ones_do_not() -> None:
    c = case(NEW_GOLF, USED_PRADO)
    golf, prado = c.cars
    prado.resolution = "PROPOSED"
    out = check(c)
    assert out.fired and out.action is not None and out.action.cars == [golf.key, prado.key]
    ready(c)
    assert not check(c).fired and "settled" in check(c).why


def test_a_car_the_fragment_ran_for_is_not_sent_again_in_the_same_turn() -> None:
    c = case(NEW_GOLF, USED_PRADO)
    golf, prado = c.cars
    out = check(c, frozenset({identification_key(golf)}))
    assert out.action is not None and out.action.cars == [prado.key]
    both = check(c, frozenset(identification_key(x) for x in c.cars))
    assert not both.fired and "ran for these cars" in both.why


def test_the_key_changes_with_new_words_or_a_later_find_of_the_ladder() -> None:
    c = case(USED_PRADO)
    car = c.cars[0]
    before = identification_key(car)
    assert identification_key(car.model_copy(deep=True)) == before  # same facts, same key
    car.year, car.year_assumed = 2019, False
    named = identification_key(car)
    assert named != before
    car.ladder = LadderMemo(found=LadderFound(key="k", variant_id="v1", sure=False))
    assert identification_key(car) not in (before, named)


def test_the_policy_records_the_cars_versions_sends_once_and_nothing_for_other_rules() -> None:
    c = case(NEW_GOLF, USED_PRADO)
    keys = [identification_key(x) for x in c.cars]
    sent = Action.confirm_variants([x.key for x in c.cars], "test")
    assert versions_done([], Versions.name, sent, c) == keys
    assert versions_done(keys[:1], Versions.name, sent, c) == keys
    assert versions_done(keys[:1], "variants", sent, c) == keys[:1]  # the legacy rule records nothing
