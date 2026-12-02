"""A catalogue version of a car, and what looking one up gives: found, not found, a generation that does not fit, or
every version rejected by the person."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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


class Found(BaseModel):
    """Versions that fit the car, best first."""

    model_config = FROZEN

    kind: Literal["found"] = "found"
    variants: tuple[VariantRef, ...] = Field(min_length=1)
    source: Source = Source.CATALOGUE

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
