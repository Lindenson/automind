"""A car of the case: what the person named and how exactly its version is known."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from automind.core.domain.case.version import Unresolved, VersionState
from automind.core.kernel import CarKey, VariantId


class Condition(StrEnum):
    NEW = "new"
    USED = "used"
    UNKNOWN = "unknown"


class Aspect(StrEnum):
    """What a rejection is about: the model, or one level of its version."""

    MODEL = "model"
    GENERATION = "generation"
    VERSION = "version"
    TRIM = "trim"
    ENGINE = "engine"
    GEARBOX = "gearbox"
    DRIVE = "drive"


class NamedVersion(BaseModel):
    """What the person named about the version (each None: not named), and the year they gave (an assumed year is
    not named). Compared without case."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    generation: str | None = None
    engine: str | None = None
    trim: str | None = None
    gearbox: str | None = None
    drive: str | None = None
    version: str | None = None
    year: int | None = None

    @property
    def stated(self) -> bool:
        """An engine, a trim, a gearbox or a version was named (the proposal's basis is then STATED)."""
        return any((self.engine, self.trim, self.gearbox, self.version))

    def fingerprint(self) -> tuple[str, ...]:
        """Every named value, without case: two names of the same version give the same fingerprint."""
        return tuple(str(x or "").casefold() for x in dict(self).values())


class Said(StrEnum):
    """What the person said about the version beyond its features (spec 019 plan-1b 3b)."""

    NOTHING = "nothing"
    VERSION = "version"  # named one exact catalogue version (a version chip, a typed id): still offered to confirm
    PICKED = "picked"  # picked one of the versions offered while identifying the car: confirmed
    DELEGATED = "delegated"  # "choose for me" while identifying the car: whatever is found is confirmed


class Stated(BaseModel):
    """`said`, with the catalogue version it names (for VERSION and PICKED, and only for them)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    said: Said = Said.NOTHING
    variant: VariantId | None = None

    @model_validator(mode="after")
    def _variant_iff_named(self) -> Self:
        if (self.variant is not None) != (self.said in (Said.VERSION, Said.PICKED)):
            raise ValueError(f"{self.said} with variant {self.variant}")
        return self


class Rejected(BaseModel):
    """The person said "not this": the aspect and the value rejected. The catalogue never offers a match again."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    aspect: Aspect
    value: str = Field(min_length=1)


class Car(BaseModel):
    """One car. Changed only through `Case` methods (spec G3): `Case` builds the next `Car` with `model_copy`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: CarKey
    make: str = Field(min_length=1)
    model: str = Field(min_length=1)
    condition: Condition = Condition.UNKNOWN
    named: NamedVersion = NamedVersion()
    rejected: tuple[Rejected, ...] = ()
    stated: Stated = Stated()
    version: VersionState = Field(default_factory=Unresolved, discriminator="kind")

    @property
    def stated_version(self) -> bool:
        """The person named an engine, a trim, a gearbox or a version (a proposal's basis is then STATED)."""
        return self.named.stated

    @property
    def name(self) -> str:
        return f"{self.make} {self.model}"


class CarIdentity(BaseModel):
    """Who a car is, as the reading of the person's words has it: what `Case.sync_cars` takes. Until slice S3 the
    legacy reading owns these fields (spec 018 §G5, the ownership table); the case owns the version."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: CarKey
    make: str = Field(min_length=1)
    model: str = Field(min_length=1)
    condition: Condition = Condition.UNKNOWN
    named: NamedVersion = NamedVersion()
    rejected: tuple[Rejected, ...] = ()
    stated: Stated = Stated()

    def resets(self, car: Car) -> bool:
        """Is this another car than `car`, so its version must be found again whatever it is? Yes when the make or
        the model changed (without case), new ↔ used flipped (unknown → new or used only makes it precise), or what
        was rejected or said exactly changed. A change of what was named is `renames`."""
        return (
            (self.make.casefold(), self.model.casefold()) != (car.make.casefold(), car.model.casefold())
            or {self.condition, car.condition} == {Condition.NEW, Condition.USED}
            or self.stated != car.stated
            or frozenset((r.aspect, r.value.casefold()) for r in self.rejected)
            != frozenset((r.aspect, r.value.casefold()) for r in car.rejected)
        )

    def renames(self, car: Car) -> bool:
        """Did what was named about the version change (without case)? The version found stays when the catalogue
        finds it fits the new words (spec 019 plan-1b 3f, `Case.sync_cars`), else it is found again."""
        return self.named.fingerprint() != car.named.fingerprint()
