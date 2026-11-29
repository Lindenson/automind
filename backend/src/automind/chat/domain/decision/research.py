"""Where the research of a turn stands (spec 015 PL5 T240, absorbed by spec 018 T303): one status instead of the
two flags `cost_approved` and `research_declined` (which also meant "done this turn")."""

from __future__ import annotations

from enum import StrEnum


class ResearchStatus(StrEnum):
    """NOT_NEEDED: the plan has no jobs. PENDING: jobs wait for research (and for a yes at or above the threshold).
    APPROVED: the person's yes covers this plan and its cost. DECLINED: the person said no to this plan. DONE: the
    research ran this turn."""

    NOT_NEEDED = "NOT_NEEDED"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    DECLINED = "DECLINED"
    DONE = "DONE"


def research_status(*, done: bool, declined: bool, approved: bool, planned: bool) -> ResearchStatus:
    """The status from the facts, by precedence DONE > DECLINED > NOT_NEEDED > APPROVED > PENDING: research done
    this turn is never offered again, a no outweighs an earlier yes, and a yes only matters while jobs wait."""
    if done:
        return ResearchStatus.DONE
    if declined:
        return ResearchStatus.DECLINED
    if not planned:
        return ResearchStatus.NOT_NEEDED
    return ResearchStatus.APPROVED if approved else ResearchStatus.PENDING
