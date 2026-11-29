"""Stage STOP (spec 013 T041, §D1): the person ends the current search or question ("отменяй поиск", "хватит") —
the turn says so and asks nothing; the case stays as it is. A stop beside a goal with preconditions (new cars to
compare) is a change of topic, not a stop: that goal leads."""

from __future__ import annotations

from typing import ClassVar

from automind.chat.dialog.policy.contracts import RuleOutcome, Situation, Stage, fire, skip
from automind.chat.dialog.policy.goals import WITH_PRECONDITIONS, lead, wants
from automind.chat.domain.decision import Action, PolicyConfig
from automind.chat.domain.understanding.intent import GoalKind


class Stop:
    """Goal stop, and no goal with preconditions beside it: stop, keep the case."""

    name: ClassVar[str] = "stop"
    stage: ClassVar[Stage] = Stage.STOP
    requirement: ClassVar[str | None] = "spec 013 §D1, T041 (bug 10)"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        if not wants(s.intent, GoalKind.STOP):
            return skip(self, "no goal stop")
        if (leading := lead(s.intent)) in WITH_PRECONDITIONS:
            return skip(self, f"goal {leading} leads: a change of topic, not a stop")
        return fire(self, Action.stop("goal stop: end the open question and the search, keep the case"))
