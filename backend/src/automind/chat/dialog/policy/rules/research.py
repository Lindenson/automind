"""Stage RESEARCH: data stale or missing for the current criteria — confirm the cost when the estimate reaches the
threshold and no yes covers this plan and sum (spec 018 T303), else research."""

from __future__ import annotations

from decimal import Decimal
from typing import ClassVar, assert_never

from automind.chat.dialog.policy.contracts import RuleOutcome, Situation, Stage, fire, skip
from automind.chat.domain.decision import Action, PolicyConfig, ResearchStatus


class StaleData:
    """Cars whose data is stale or missing: research them, after a cost confirmation at or above the threshold."""

    name: ClassVar[str] = "stale_data"
    stage: ClassVar[Stage] = Stage.RESEARCH
    requirement: ClassVar[str | None] = "research R5 rule 4; FR-041"

    def check(self, s: Situation, cfg: PolicyConfig) -> RuleOutcome:
        stale = [c.key for c in s.case.cars if not s.car(c.key).data_fresh]
        if not stale:
            return skip(self, "data fresh for every car")
        est = s.cost_estimate_eur or Decimal(0)
        match s.research:
            case ResearchStatus.DONE:
                return skip(self, "research done this turn")
            case ResearchStatus.DECLINED:
                return skip(self, "research of this plan declined")
            case ResearchStatus.PENDING | ResearchStatus.NOT_NEEDED if est >= cfg.confirm_threshold_eur:
                return fire(self, Action.confirm_cost(stale, over_cap=est > cfg.hard_cap_eur,
                                                      reason=f"estimated €{est:.2f}"))  # fmt: skip
            case ResearchStatus.APPROVED | ResearchStatus.PENDING | ResearchStatus.NOT_NEEDED:
                return fire(self, Action.research(stale, "data stale or missing for the current criteria"))
            case _:
                assert_never(s.research)
