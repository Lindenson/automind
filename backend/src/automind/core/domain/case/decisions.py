"""The contract between the case and its business-rule tables: the facts the case hands over (input) and the verdicts
it accepts back (output). The tables themselves live with their feature (`features/*/rules/*.json`); the case never
evaluates them, it only builds the facts and applies the verdict (spec R2)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from automind.core.kernel import CarKey

FROZEN = ConfigDict(frozen=True, extra="forbid")


class VersionFacts(BaseModel):
    """What the version table decides on, for one car. Plain values only: the table sees no domain objects."""

    model_config = FROZEN

    car: CarKey
    state: str  # the car's version state kind: unresolved, proposed, auto_matched, confirmed, unknown_model
    lookup: str  # found, not_found, wrong_generation, all_rejected
    candidates: int  # versions that fit (0 unless found)
    used: bool
    in_catalog: bool  # the versions come from the curated catalogue (not a resolver)


class VersionVerdict(StrEnum):
    KEEP = "keep"  # nothing to do for this car
    PROPOSE = "propose"  # offer the best version, ask the person
    AUTO_ACCEPT = "auto_accept"  # take the only fitting version without asking
    ASK_MODEL = "ask_model"  # no such model: ask which one
    ASK_GENERATION = "ask_generation"  # the model exists, the generation does not fit: ask the year


class VersionDecision(BaseModel):
    """The version table's output for one car."""

    model_config = FROZEN

    verdict: VersionVerdict
