"""The person's yes to a research cost, kept on the case (spec 018 T303, B2): bound to the plan it was given for and
the sum shown, never to the turn. A later plan is covered only when it researches nothing the approved plan did not
and costs no more; anything else is asked again."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, Field

CENT = Decimal("0.01")
PLAN_JOB_SEPARATOR = "|"  # `shared.research_order.plan_key` joins the sorted "variant:area" jobs with it


class Approval(BaseModel):
    """A yes to research plan `plan_key` for at most `max_eur` (euros, to the cent)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    plan_key: str
    max_eur: Decimal = Field(ge=0)

    @classmethod
    def of(cls, plan_key: str, estimate_eur: float | None) -> Approval:
        """A yes to `plan_key` at the estimate shown (rounded half-up to the cent, as the policy compares it)."""
        return cls(plan_key=plan_key, max_eur=Decimal(str(estimate_eur or 0)).quantize(CENT, ROUND_HALF_UP))

    def covers(self, plan_key: str, estimate_eur: Decimal) -> bool:
        """Whether this yes covers plan `plan_key` at `estimate_eur`: its jobs are among the approved ones (a plan
        left after a round, or after a car was removed) and it costs no more than the sum approved."""
        return plan_jobs(plan_key) <= plan_jobs(self.plan_key) and estimate_eur <= self.max_eur


def plan_jobs(plan_key: str) -> frozenset[str]:
    """The "variant:area" jobs of a plan key (an empty key: no jobs)."""
    return frozenset(j for j in plan_key.split(PLAN_JOB_SEPARATOR) if j)
