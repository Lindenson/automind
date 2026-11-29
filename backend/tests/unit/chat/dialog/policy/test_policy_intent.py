"""Spec 013 T041: the policy decides from the turn's `Intent` — goal stop, a goal without preconditions while the
intake asks (ANSWER_AND_REASK, G6 staging), a correction before any report, a button and the system."""

from __future__ import annotations

from automind.chat.dialog.policy import decide
from automind.chat.domain.case import CaseDelta
from automind.chat.domain.decision import CarState
from automind.chat.domain.understanding.intent import Goal, GoalKind, Intent, IntentSource, Reaction

from .builder import config, situation
from .test_policy import NEW_GOLF, USED_PRADO, case, ready

AGE_OPEN = {"car#1": CarState(in_catalog=True, plausible_generations=3)}  # a used Prado: its age is asked


def said(*goals: GoalKind, reaction: Reaction | None = None, changes: CaseDelta | None = None) -> Intent:
    return Intent(source=IntentSource.TEXT, language="ru", goals=[Goal(kind=g) for g in goals], reaction=reaction,
                  case_changes=changes or CaseDelta())  # fmt: skip


def test_stop_at_the_intake_stops_and_asks_nothing():
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(GoalKind.STOP, reaction=Reaction.COMPLAINT)), config())
    assert (d.decided_by, d.action.kind, d.action.questions) == ("stop", "STOP", [])


def test_stop_beside_new_cars_to_compare_is_a_change_of_topic():
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(GoalKind.STOP, GoalKind.COMPARE)), config())
    assert d.action.kind == "ASK"


def test_a_general_question_while_the_age_is_asked_is_answered_then_asked_again():
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(GoalKind.ASK_GENERAL)), config())
    assert d.action.kind == "ANSWER_AND_REASK"
    assert (d.action.questions, d.action.cars) == (["USED_AGE", "PERSONA"], ["car#1"])
    assert "goal ask_general" in d.action.reason


def test_a_general_question_beside_a_comparison_is_answered_first():  # G6
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(GoalKind.ASK_GENERAL, GoalKind.COMPARE)), config())
    assert d.action.kind == "ANSWER_AND_REASK" and "goal compare" in d.action.reason


def test_thanks_or_a_complaint_while_a_question_is_open_is_answered_then_asked_again():
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(reaction=Reaction.COMPLAINT)), config())
    assert d.action.kind == "ANSWER_AND_REASK"


def test_an_answer_to_the_open_question_is_no_talk():
    c = case(USED_PRADO)
    d = decide(situation(c, cars=AGE_OPEN, intent=said(GoalKind.COMPARE)), config())
    assert d.action.kind == "ASK"


def test_a_general_question_with_nothing_open_is_a_general_answer():
    c = case(NEW_GOLF, persona="BUYER")
    d = decide(situation(c, cars=ready(c), intent=said(GoalKind.ASK_GENERAL)), config())
    assert d.action.kind == "ANSWER_GENERAL"


def test_a_complaint_before_any_report_is_never_nothing_new():  # live miss eb81dd90 t2
    c = case(NEW_GOLF, persona="BUYER")
    d = decide(situation(c, cars=ready(c), intent=said(reaction=Reaction.CORRECTION), case_changed=False), config())
    assert not d.action.nothing_new and d.action.kind == "REPORT"


def test_a_button_is_never_talk_and_the_panel_edit_is_its_own():
    c = case(NEW_GOLF, persona="BUYER")
    panel = situation(c, "rescore", ready(c))
    assert decide(panel, config()).decided_by == "panel_edit"
    assert panel.intent.source is IntentSource.UI
