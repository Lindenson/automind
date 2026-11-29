"""Stage GENERAL: no car to compare yet — candidates when a need and a budget are known, else a general answer; a
message that only talks (a general question, thanks, a complaint) while a question about the cars is open is
answered, and the question asked again (spec 013 T041, `ANSWER_AND_REASK`, G9: always)."""

from __future__ import annotations

from typing import ClassVar

from automind.chat.dialog.policy.contracts import RuleOutcome, Situation, Stage, fire, skip
from automind.chat.dialog.policy.goals import answers_first, lead, only_talk
from automind.chat.dialog.policy.rules.intake import IntakeStep, MissingEssentials
from automind.chat.domain.case import CaseFile
from automind.chat.domain.decision import Action, PolicyConfig


class Candidates:
    """No car but a need and a budget (or a make to choose from): propose candidates, not a general text."""

    name: ClassVar[str] = "candidates"
    stage: ClassVar[Stage] = Stage.GENERAL
    requirement: ClassVar[str | None] = "spec 007 US7; 009 FR-022"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if only_talk(s.intent):
            return skip(self, "the message only talks: a general question, thanks, a complaint")
        if not wants_candidates(s.case):
            return skip(self, "a car named, or no need and budget")
        return fire(self, Action.select_candidates("no car named: a need and a budget"))


class AnswerAndReask:
    """A message that only talks (or asks a general question beside its goal, G6) while the cars still need an
    answer: the general answer, then the open questions again (the intake's, as `IntakeStep` / `MissingEssentials`
    would ask them)."""

    name: ClassVar[str] = "answer_and_reask"
    stage: ClassVar[Stage] = Stage.GENERAL
    requirement: ClassVar[str | None] = "spec 013 T041; understanding-spec §5.4.1; G9"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if not answers_first(s.intent):
            return skip(self, "nothing to answer before the cars are ready")
        if not s.case.cars:
            return skip(self, "no cars: nothing to ask about")
        ask = open_questions(s, cfg)
        if ask is None:
            return skip(self, "no question about the cars is open")
        why = f"goal {lead(s.intent) or 'none'}: answered first, then asked again: {ask.reason}"
        return fire(self, Action.answer_and_reask(list(ask.questions), list(ask.cars), why))


def open_questions(s: Situation, cfg: PolicyConfig) -> Action | None:
    """The questions the intake still has about the cars (the action `IntakeStep` or `MissingEssentials` takes),
    or None when it has none."""
    for rule in (IntakeStep(), MissingEssentials()):
        outcome = rule.check(s, cfg)
        if outcome.action is not None:
            return outcome.action
    return None


class GeneralAnswer:
    """A general question, chitchat, or a case without cars: a general answer."""

    name: ClassVar[str] = "general_answer"
    stage: ClassVar[Stage] = Stage.GENERAL
    requirement: ClassVar[str | None] = "research R5 rule 1"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if not only_talk(s.intent) and s.case.cars:
            return skip(self, "cars to compare")
        return fire(self, Action.answer_general("general question or no cars in the case"))


def wants_candidates(case: CaseFile) -> bool:
    """No car named, a budget, and a class or a need (a body, a family, passengers, a usage); or a make to choose
    from with no candidate of it proposed yet (009 FR-022: "find me a Kia to replace my Prado")."""
    if case.wanted_make:
        make = case.wanted_make.lower()
        proposed = any(str(x.get("make") or "").lower() == make for x in case.candidates)
        named = any((c.make or "").lower() == make and not c.replaced for c in case.cars)
        if not (proposed or named):
            return True
    if any(not c.replaced for c in case.cars) or not case.budget.max_eur:
        return False
    need = (case.wanted_body is not None or case.profile.family == "FAMILY" or "FAMILY" in case.usage
            or (case.needs.passengers or 0) >= 4)  # fmt: skip
    return need
