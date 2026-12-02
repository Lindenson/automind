"""The projection of the core's case for legacy code (spec 018 §G5): in a chat flagged for slice S0 the core owns the
versions, and legacy code reads them from the fields it always read — a car's `resolution`, `variant_id`, `label`,
`alternatives`, `chosen_for_me`, and a `CONFIRM_VARIANTS` pending. Only the bridge (`core.adapters.legacy`) writes
them, through `project`; `differences` tells the bridge, on the next load, whether a legacy writer changed them."""

from __future__ import annotations

from typing import Final

from automind.chat.domain.case.casefile import CaseFile, Pending
from automind.chat.domain.case.enums import Resolution
from automind.core.domain.case import (
    AutoMatched,
    Basis,
    Case,
    Confirmed,
    Proposed,
    UnknownModel,
    VersionChoice,
    VersionsQuestion,
    VersionState,
)
from automind.core.kernel import CarKey

PENDING_KIND: Final = "CONFIRM_VARIANTS"


def project(file: CaseFile, case: Case) -> None:
    """Write `case` into `file`: the version fields of every car of both, and the open versions question as the
    pending (a pending of another kind is left alone). `case` is stored whole as `case_v2`."""
    for legacy in file.cars:
        if any(c.key == legacy.key for c in case.cars):
            state = case.car(CarKey(legacy.key)).version
            legacy.resolution, legacy.variant_id = resolution(state), variant_id(state)
            legacy.label = state.variant.label if isinstance(state, Proposed | AutoMatched | Confirmed) else None
            legacy.alternatives = [{"model": m} for m in state.closest] if isinstance(state, UnknownModel) else []
            legacy.chosen_for_me = legacy.chosen_for_me or _assumed(state)
    if case.question is not None:
        file.pending = Pending(kind=PENDING_KIND, items=pending_items(case.question))
    elif file.pending is not None and file.pending.kind == PENDING_KIND:
        file.pending = None
    keep(file, case)


def differences(file: CaseFile, case: Case, keys: frozenset[str]) -> list[str]:
    """Where `file` differs from the projection of `case`, for the cars `keys` (the cars whose identity did not
    change since `case` was stored) and the pending (unless the question offers another car): one line per
    difference, empty when they agree."""
    found = []
    for legacy in file.cars:
        if legacy.key in keys:
            state = case.car(CarKey(legacy.key)).version
            want = (resolution(state), variant_id(state))
            if (legacy.resolution, legacy.variant_id) != want:
                found.append(f"{legacy.key}: {legacy.resolution} {legacy.variant_id} ≠ {want[0]} {want[1]}")
    q = case.question
    if q is not None and not keys.issuperset(q.cars()):
        return found  # the question offers a changed car: the sync closes it, legacy may have dropped it already
    asked = file.pending is not None and file.pending.kind == PENDING_KIND
    if asked != (q is not None):
        found.append(f"pending {PENDING_KIND}: {asked} ≠ {q is not None}")
    return found


def keep(file: CaseFile, case: Case) -> None:
    """Store `case` as `case_v2` only, the version fields untouched (shadow mode: legacy still writes them)."""
    file.case_v2 = case


def resolution(state: VersionState) -> Resolution:
    """The legacy resolution of a version state."""
    match state:
        case Proposed():
            return "PROPOSED"
        case AutoMatched():
            return "AUTO_OK"
        case Confirmed():
            return "CONFIRMED"
        case UnknownModel():
            return "UNKNOWN_MODEL"
        case _:
            return "UNRESOLVED"


def variant_id(state: VersionState) -> str | None:
    """The version id a state holds, None when it holds none."""
    return state.variant.id if isinstance(state, Proposed | AutoMatched | Confirmed) else None


def pending_items(q: VersionsQuestion) -> list[dict[str, object]]:
    """The question as the legacy pending keeps it: per car, the proposed version first, then the alternatives,
    with the button ids of the versions card (`option:<car>:<version>`)."""
    return [{"car": c.car, "question": q.id, "options": _options(c)} for c in q.choices]


def _options(c: VersionChoice) -> list[dict[str, str]]:
    return [{"id": f"option:{c.car}:{v.id}", "label": v.label, "car": c.car} for v in (c.proposed, *c.alternatives)]


def _assumed(state: VersionState) -> bool:
    return isinstance(state, Confirmed) and state.basis is Basis.ASSUMED
