"""Whether the message answered the pending question (spec 004 FR-031): car questions left unanswered are asked
again; a yes (or "choose for me") to proposed versions confirms them, a no drops them."""

from __future__ import annotations

from automind.chat.domain.case import CaseFile, core_projection
from automind.chat.domain.identification import identification


def not_understood(before: CaseFile, after: CaseFile, request: str) -> list[str]:
    """Car keys whose pending question or version proposal the message did not answer (none for a cost question)."""
    p = before.pending
    if p is None or p.kind == "CONFIRM_COST":
        return []
    keys: list[str] = []
    for item in p.items:
        key = str(item.get("car") or "")
        kind = "CONFIRM_VARIANTS" if p.kind == "CONFIRM_VARIANTS" else str(item.get("kind") or "")
        if not key or kind not in (*identification.CAR_QUESTIONS, "CONFIRM_VARIANTS"):
            continue
        b = next((x for x in before.cars if x.key == key), None)
        a = next((x for x in after.cars if x.key == key), None)
        if not identification.answer_settles(kind, b, a, request) and key not in keys:
            keys.append(key)
    return keys


def pending_answered(case: CaseFile, request: str) -> tuple[CaseFile, list[str]]:
    """(a copy of the case with the pending question cleared, the change log). The versions question is the core's
    (its projection's pending, spec 019 3a): it stays, the core takes a typed answer to it after identify."""
    if case.pending is None or case.pending.kind == core_projection.PENDING_KIND:
        return case, []
    c = case.model_copy(deep=True)
    c.pending = None
    return c, []
