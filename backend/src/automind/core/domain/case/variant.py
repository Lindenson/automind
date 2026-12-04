"""A catalogue version of a car, and what looking one up gives: found, not found, a generation that does not fit, or
every version rejected by the person."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from automind.core.kernel import InvariantViolated, VariantId

FROZEN = ConfigDict(frozen=True, extra="forbid")


class VariantRef(BaseModel):
    """One catalogue version: its id, its label as people read it, and the years of its generation."""

    model_config = FROZEN

    id: VariantId
    label: str = Field(min_length=1)
    years_from: int | None = None
    years_to: int | None = None


class Source(StrEnum):
    """Where a version came from: the curated catalogue, or a resolver that found it outside the catalogue."""

    CATALOGUE = "catalogue"
    RESOLVER = "resolver"


class Lead(StrEnum):
    """How clearly the best version leads the others. The catalogue's adapter measures it (it sees the similarity;
    the boundaries are a fact parameter, `config/versions.yaml`); the domain only reads the bucket (spec 019 §3.5)."""

    SINGLE = "single"  # one version fits
    CLEAR = "clear"  # several fit, the first clearly wins
    NARROW = "narrow"  # several fit, none clearly wins


class Found(BaseModel):
    """Versions that fit the car, best first; how clearly the first leads; and the other versions of the same model
    (`siblings`, not rejected, best first) to offer when the lookup itself has no list (spec 019 §3.5).

    Invariants: `lead` is SINGLE exactly when one version fits; a version from the resolver is one version. When the
    adapter does not say how clearly the first leads, several versions are NARROW: the person chooses."""

    model_config = FROZEN

    kind: Literal["found"] = "found"
    variants: tuple[VariantRef, ...] = Field(min_length=1)
    source: Source = Source.CATALOGUE
    lead: Lead
    siblings: tuple[VariantRef, ...] = ()

    @model_validator(mode="before")
    @classmethod
    def _unranked_is_narrow(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("lead") is None and isinstance(data.get("variants"), tuple | list):
            return {**data, "lead": Lead.SINGLE if len(data["variants"]) == 1 else Lead.NARROW}
        return data

    @model_validator(mode="after")
    def _lead_fits_the_count(self) -> Self:
        single = len(self.variants) == 1
        if (self.lead is Lead.SINGLE) != single:
            raise InvariantViolated(f"lead {self.lead} with {len(self.variants)} versions")
        if self.source is Source.RESOLVER and not single:
            raise InvariantViolated("the resolver hands over one version")
        return self

    @property
    def best(self) -> VariantRef:
        return self.variants[0]

    def variant(self, variant_id: VariantId) -> VariantRef:
        """The version `variant_id` among these. Raises InvariantViolated when it is not one of them."""
        for v in self.variants:
            if v.id == variant_id:
                return v
        raise InvariantViolated(f"variant {variant_id} was not offered")


class NotFound(BaseModel):
    """No model of that name: the closest model names, to ask about."""

    model_config = FROZEN

    kind: Literal["not_found"] = "not_found"
    closest: tuple[str, ...] = ()


class WrongGeneration(BaseModel):
    """The model exists, but no generation fits the stated year or generation."""

    model_config = FROZEN

    kind: Literal["wrong_generation"] = "wrong_generation"
    detail: str


class AllRejected(BaseModel):
    """The model has versions, but the person rejected every one of them: nothing is left to offer (B23: a
    clarifying question belongs to S1)."""

    model_config = FROZEN

    kind: Literal["all_rejected"] = "all_rejected"


Lookup = Found | NotFound | WrongGeneration | AllRejected
