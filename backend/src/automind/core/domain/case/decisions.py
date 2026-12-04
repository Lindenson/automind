"""The contract between the case and its business-rule tables: the facts the case hands over (input) and the verdicts
it accepts back (output). The tables themselves live with their feature (`features/*/rules/*.json`); the case never
evaluates them, it only builds the facts and applies the verdict (spec R2)."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from automind.core.domain.case.version import Proposed
from automind.core.kernel import CarKey

FROZEN = ConfigDict(frozen=True, extra="forbid")
PROPOSED: str = Proposed.model_fields["kind"].default  # the state's kind, read from its type (spec G2)
LEADS = {0: ("none",), 1: ("single",)}  # the possible leads by the number of candidates; more: clear or narrow


StatedFact = Literal["none", "version", "picked", "delegated"]


class VersionFacts(BaseModel):
    """What the version tables decide on, for one car. Plain values only: the tables see no domain objects.

    The facts model: the points it refuses are not facts any lookup can give, and are not part of a table's grid
    (spec 019 C4): `lookup = found ⇔ candidates ≥ 1`; `lead = none ⇔ candidates = 0`, `single ⇔ 1`,
    `clear | narrow ⇔ ≥ 2`; `in_catalog ⇒ found`; not `in_catalog` and found ⇒ `single` (the resolver);
    `stated` is not `none` only for found versions, and `version | picked` only for the one version named;
    `picked | delegated` never for a proposed car (saying so changes the car's fingerprint: it is unresolved again)."""

    model_config = FROZEN

    car: CarKey
    state: str  # the car's version state kind: unresolved, declined, proposed, auto_matched, confirmed, unknown_model
    lookup: str  # found, not_found, wrong_generation, all_rejected
    candidates: int = Field(ge=0)  # every version that fits and is not rejected (0 unless found)
    lead: Literal["none", "single", "clear", "narrow"]  # how clearly the best leads (`Lead`; none: nothing found)
    used: bool
    in_catalog: bool  # the versions come from the curated catalogue (not a resolver)
    # what the person said exactly (`Said`), when the lookup found it: none, version, picked, delegated
    stated: StatedFact = "none"

    @model_validator(mode="after")
    def _possible(self) -> Self:
        found = self.lookup == "found"
        if found != (self.candidates > 0):
            raise ValueError("versions fit exactly when the lookup found them")
        if self.lead not in LEADS.get(self.candidates, ("clear", "narrow")):
            raise ValueError(f"lead {self.lead} with {self.candidates} candidates")
        if self.in_catalog and not found:
            raise ValueError("only found versions come from the catalogue")
        if found and not self.in_catalog and self.lead != "single":
            raise ValueError("the resolver hands over one version")
        if self.stated != "none" and not found:
            raise ValueError(f"stated {self.stated} without a found version")
        if self.stated in ("version", "picked") and self.lead != "single":
            raise ValueError(f"stated {self.stated}: the lookup hands over the one version named")
        if self.stated in ("picked", "delegated") and self.state == PROPOSED:
            raise ValueError(f"stated {self.stated} reidentifies the car: it is not proposed")
        return self


class VersionVerdict(StrEnum):
    KEEP = "keep"  # nothing to do for this car
    PROPOSE = "propose"  # offer the best version, ask the person
    AUTO_ACCEPT = "auto_accept"  # take the only fitting version without asking
    CONFIRM = "confirm"  # the person picked it or let us choose: confirmed without a question
    ASK_MODEL = "ask_model"  # no such model: ask which one
    ASK_GENERATION = "ask_generation"  # the model exists, the generation does not fit: ask the year


class VersionDecision(BaseModel):
    """The version table's output for one car."""

    model_config = FROZEN

    verdict: VersionVerdict


Verdicts = Mapping[CarKey, VersionVerdict]  # the version table's verdict per car


class Pool(StrEnum):
    """Where alternatives come from (spec 019 §3.5)."""

    CANDIDATES = "candidates"  # the other versions this lookup found, best first
    SIBLINGS = "siblings"  # other versions of the same model from the catalogue (`Found.siblings`)
    NONE = "none"


class Circle(StrEnum):
    """How far from the proposal an alternative may be."""

    SAME_GENERATION = "same_generation"  # the years of the proposed version's generation
    SAME_MODEL = "same_model"  # any version of the model
    NONE = "none"


class AlternativesDecision(BaseModel):
    """The alternatives table's output for one car: at most how many, from where, how far. None of them, or all."""

    model_config = FROZEN

    alternatives: int = Field(ge=0)
    pool: Pool
    circle: Circle

    @model_validator(mode="after")
    def _none_or_all(self) -> Self:
        if len({self.alternatives == 0, self.pool is Pool.NONE, self.circle is Circle.NONE}) != 1:
            raise ValueError(f"0 alternatives ⇔ pool none ⇔ circle none: {self}")
        return self


AlternativesByCar = Mapping[CarKey, AlternativesDecision]  # the alternatives table's decision per car
