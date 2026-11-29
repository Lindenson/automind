"""What the policy reads from the turn's `Intent` (spec 013 T041, understanding-spec §5.4): the goal that leads, whether
the message only wants an answer (no preconditions), and the intent of a turn the old path read (`intent_of_request`).

Goals with preconditions (compare, single, research more, critique, priorities) need the cars settled and their data;
a general question or a follow-up does not. Several goals: the first one with preconditions leads (G6 staging: the
ones without are answered on the way, `AnswerAndReask`). Pure."""

from __future__ import annotations

from types import MappingProxyType
from typing import Final

from automind.chat.domain.decision import RequestKind
from automind.chat.domain.understanding.intent import (
    AnswerKind,
    Goal,
    GoalKind,
    Intent,
    IntentSource,
    PendingAnswer,
    Reaction,
    UiActionKind,
)

WITH_PRECONDITIONS: Final = frozenset({GoalKind.COMPARE, GoalKind.SINGLE, GoalKind.RESEARCH_MORE, GoalKind.CRITIQUE,
                                       GoalKind.CHANGE_PRIORITIES})  # fmt: skip
FOLLOW_UPS: Final = frozenset({GoalKind.FOLLOW_UP, GoalKind.CHANGE_PRIORITIES})


def lead(i: Intent) -> GoalKind | None:
    """The goal the turn works for: the first with preconditions, else the first written; None without goals."""
    kinds = [g.kind for g in i.goals]
    return next((k for k in kinds if k in WITH_PRECONDITIONS), kinds[0] if kinds else None)


def wants(i: Intent, kind: GoalKind) -> bool:
    """True when one of the message's goals is `kind`."""
    return any(g.kind is kind for g in i.goals)


def only_talk(i: Intent) -> bool:
    """The message wants an answer and nothing that needs the cars: a general question, or no goal, no answer to
    the open question, no facts and no correction (thanks, a complaint, chitchat). A button or the system never
    only talks."""
    if i.source is not IntentSource.TEXT:
        return False
    if i.goals:
        return lead(i) is GoalKind.ASK_GENERAL
    return i.answer_to_pending is None and i.case_changes.is_empty() and i.reaction is not Reaction.CORRECTION


def answers_first(i: Intent) -> bool:
    """Typed words with something to answer before the cars are ready: they only talk, or ask a general question
    beside a goal with preconditions (G6: the goal without preconditions is answered first)."""
    return only_talk(i) or (i.source is IntentSource.TEXT and wants(i, GoalKind.ASK_GENERAL))


def is_correction(i: Intent) -> bool:
    """A correction and nothing else: no goal, no answer, no facts (what changed is the case's `case_changed`)."""
    return (i.reaction is Reaction.CORRECTION and not i.goals and i.answer_to_pending is None
            and i.case_changes.is_empty())  # fmt: skip


def is_panel_edit(i: Intent) -> bool:
    """An edit in the case panel (spec 007 FR-013): a button, never words."""
    return i.source is IntentSource.UI and i.ui_action is UiActionKind.PANEL_EDIT


def is_report_saved(i: Intent) -> bool:
    """The report from saved data after a turn timeout (spec 007 FR-029): the system's turn, never a person's."""
    return i.source is IntentSource.SYSTEM


_GOAL_OF: Final = MappingProxyType({
    "compare": GoalKind.COMPARE, "single": GoalKind.SINGLE, "follow_up_question": GoalKind.FOLLOW_UP,
    "weights_change": GoalKind.CHANGE_PRIORITIES, "research_more": GoalKind.RESEARCH_MORE,
    "general_question": GoalKind.ASK_GENERAL, "critique": GoalKind.CRITIQUE,
})  # fmt: skip
_ANSWER_OF: Final = MappingProxyType({"confirm_yes": AnswerKind.YES, "confirm_no": AnswerKind.NO,
                                      "choose_for_me": AnswerKind.CHOOSE_FOR_ME})  # fmt: skip


def intent_of_request(request: RequestKind, language: str = "en") -> Intent:
    """The intent of a turn the old path read (a button's preset, the old interpreter as the fallback, a report
    after a timeout): its request as the goal, answer, reaction or source it stands for. Until T043 removes the
    request, this is how the policy reads every turn the understanding did not decide."""
    if request == "report_saved":
        return Intent(source=IntentSource.SYSTEM, language=language)
    if request == "rescore":
        return Intent(source=IntentSource.UI, language=language, ui_action=UiActionKind.PANEL_EDIT)
    i = Intent(source=IntentSource.TEXT, language=language)
    if request in _GOAL_OF:
        return i.model_copy(update={"goals": [Goal(kind=_GOAL_OF[request])]})
    if request in _ANSWER_OF:
        answer = PendingAnswer(pending_id="", kind=_ANSWER_OF[request], evidence=request)
        return i.model_copy(update={"answer_to_pending": answer})
    if request == "correction":
        return i.model_copy(update={"reaction": Reaction.CORRECTION})
    return i  # chitchat: no goal, no answer
