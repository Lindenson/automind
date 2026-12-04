"""The version state machine, as a table: every (state, transition) is allowed or refused, nothing in between."""

from __future__ import annotations

import pytest

from automind.core.domain.case import AutoMatched, Basis, Confirmed, Declined, Proposed, UnknownModel, Unresolved
from automind.core.domain.case import version as v
from automind.core.kernel import InvalidTransition
from tests.core.conftest import variant

A, B = variant("a"), variant("b")
STATES = {
    "unresolved": Unresolved(),
    "declined": Declined(),
    "proposed": Proposed(variant=A, alternatives=(B,), basis=Basis.LOOKED_UP),
    "auto_matched": AutoMatched(variant=A),
    "confirmed": Confirmed(variant=A, basis=Basis.STATED),
    "unknown_model": UnknownModel(),
}
TRANSITIONS = {
    "propose": lambda s: v.propose(s, A, (B,), Basis.LOOKED_UP),
    "auto_match": lambda s: v.auto_match(s, A),
    "confirm": lambda s: v.confirm(s),
    "pick_b": lambda s: v.pick(s, B),
    "decline": lambda s: v.decline(s),
    "accept_b": lambda s: v.accept(s, B, Basis.STATED),
    "mark_unknown": lambda s: v.mark_unknown(s, ()),
    "reopen": lambda s: v.reopen(s),
    "reidentify": lambda s: v.reidentify(s),
}
#            state            propose auto   confirm pick_b decline accept unknown reopen reidentify
ALLOWED = {
    "unresolved": (True, True, False, False, False, True, True, False, True),
    "declined": (False, False, False, False, False, False, False, False, True),
    "proposed": (True, False, True, True, True, False, True, False, True),
    "auto_matched": (True, False, True, False, False, False, False, False, True),
    "confirmed": (False, False, False, False, False, False, False, False, True),
    "unknown_model": (False, False, False, False, False, False, False, True, True),
}


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("transition", TRANSITIONS)
def test_transition_table(state: str, transition: str) -> None:
    allowed = ALLOWED[state][list(TRANSITIONS).index(transition)]
    if allowed:
        TRANSITIONS[transition](STATES[state])
    else:
        with pytest.raises(InvalidTransition):
            TRANSITIONS[transition](STATES[state])


def test_confirm_keeps_basis_unless_chosen_for_me() -> None:
    assert v.confirm(STATES["proposed"]).basis is Basis.LOOKED_UP
    assert v.confirm(STATES["proposed"], chosen_for_me=True).basis is Basis.ASSUMED
    assert v.confirm(STATES["auto_matched"]).basis is Basis.LOOKED_UP


def test_pick_is_stated_and_only_among_offered() -> None:
    assert v.pick(STATES["proposed"], B) == Confirmed(variant=B, basis=Basis.STATED)
    with pytest.raises(InvalidTransition):
        v.pick(STATES["proposed"], variant("never-offered"))


def test_accept_is_the_persons_choice_never_a_lookup() -> None:
    assert v.accept(Unresolved(), B, Basis.ASSUMED) == Confirmed(variant=B, basis=Basis.ASSUMED)
    with pytest.raises(InvalidTransition):
        v.accept(Unresolved(), B, Basis.LOOKED_UP)


@pytest.mark.parametrize("state", STATES)
def test_reidentify_forgets_everything_about_the_version(state: str) -> None:
    assert v.reidentify(STATES[state]) == Unresolved()
