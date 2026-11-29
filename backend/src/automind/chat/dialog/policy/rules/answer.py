"""Stage ANSWER: the data is in place — answer from context, say the request does not fit, or write the report; never
the same report twice. One rule per goal (spec 013 T041, spec 015 D3: `AnswerOrReport` split); `Report` is the
last rule and always fires."""

from __future__ import annotations

from typing import ClassVar

from automind.chat.dialog.policy.contracts import RuleOutcome, Situation, Stage, fire, skip
from automind.chat.dialog.policy.goals import FOLLOW_UPS, is_correction, lead
from automind.chat.domain.decision import Action, PolicyConfig
from automind.chat.domain.fingerprint import fingerprint
from automind.chat.domain.understanding.intent import GoalKind


class ResearchMore:
    """Goal "find more": after the research, always a fresh report."""

    name: ClassVar[str] = "research_more"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "research R5 rule 5"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if lead(s.intent) is not GoalKind.RESEARCH_MORE:
            return skip(self, "no goal research_more")
        return fire(self, Action.report("the user asked to research more and update the report", profile=_profile(s)))


class Critique:
    """Goal critique: never only an apology — the gaps were researched, or the report is reworked."""

    name: ClassVar[str] = "critique"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "research R5 rule 5"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if lead(s.intent) is not GoalKind.CRITIQUE:
            return skip(self, "no goal critique")
        return fire(self, Action.report("critique: rework the report", profile=_profile(s)))


class NothingToCorrect:
    """A correction that changed nothing in a case already reported is answered ("that is what I compared"). Before
    any report there is nothing to compare it with (live miss eb81dd90 t2): the rules below decide."""

    name: ClassVar[str] = "nothing_to_correct"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "research R5 rule 5; spec 013 T041"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if not is_correction(s.intent):
            return skip(self, "not a correction alone")
        if s.case_changed:
            return skip(self, "the correction changed the case")
        if s.last_fingerprint is None:
            return skip(self, "no report yet: nothing to say is unchanged")
        return fire(self, Action.answer_from_context("correction matches the case", nothing_new=True,
                                                     profile=_profile(s)))  # fmt: skip


class Feasibility:
    """A constraint not met (or not checked) is said before any report; a priorities change is answered first."""

    name: ClassVar[str] = "feasibility"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "spec 003 FR-020"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if not s.feasibility_pending:
            return skip(self, "no feasibility finding waits")
        if lead(s.intent) is GoalKind.CHANGE_PRIORITIES:
            return skip(self, "a priorities change: answered from the data")
        return fire(self, Action.feasibility("a constraint is not met or could not be checked"))


class FollowUp:
    """A follow-up question or a priorities change is answered from the validated data."""

    name: ClassVar[str] = "follow_up"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "spec 004 FR-021"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if lead(s.intent) not in FOLLOW_UPS:
            return skip(self, "no follow-up or priorities goal")
        return fire(self, Action.answer_from_context("follow-up answered from validated data", profile=_profile(s)))


class Unchanged:
    """The case is as at the last report: say nothing new, never the same report twice."""

    name: ClassVar[str] = "unchanged"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "research R5 rule 6"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if s.last_fingerprint is None or fingerprint(s.case) != s.last_fingerprint:
            return skip(self, "no report yet, or the case changed since")
        return fire(self, Action.answer_from_context("case unchanged since last report", nothing_new=True,
                                                     profile=_profile(s)))  # fmt: skip


class Report:
    """The report of the changed case. The last rule: it always fires."""

    name: ClassVar[str] = "report"
    stage: ClassVar[Stage] = Stage.ANSWER
    requirement: ClassVar[str | None] = "research R5 rule 6"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        return fire(self, Action.report("case changed", profile=_profile(s)))


def _profile(s: Situation) -> bool:
    """A single-car profile report (spec 004 FR-012)."""
    return len(s.case.cars) == 1
