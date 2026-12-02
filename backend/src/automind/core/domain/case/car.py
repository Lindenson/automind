"""A car of the case: what the person named and how exactly its version is known."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from automind.core.domain.case.version import Unresolved, VersionState
from automind.core.kernel import CarKey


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
    """What the person named about the version (each None: not named). Compared without case."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    generation: str | None = None
    engine: str | None = None
    trim: str | None = None
    gearbox: str | None = None
    drive: str | None = None
    version: str | None = None

    @property
    def stated(self) -> bool:
        """An engine, a trim, a gearbox or a version was named (the proposal's basis is then STATED)."""
        return any((self.engine, self.trim, self.gearbox, self.version))

    def fingerprint(self) -> tuple[str, ...]:
        """Every named value, without case: two names of the same version give the same fingerprint."""
        return tuple((x or "").casefold() for x in dict(self).values())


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

    def resets(self, car: Car) -> bool:
        """Is this another car than `car`, so its version must be found again? Yes when the make or the model
        changed (without case), new ↔ used flipped (unknown → new or used only makes it precise), or the
        fingerprint of the version changed: what was named, or what was rejected."""
        return (
            (self.make.casefold(), self.model.casefold()) != (car.make.casefold(), car.model.casefold())
            or {self.condition, car.condition} == {Condition.NEW, Condition.USED}
            or self.named.fingerprint() != car.named.fingerprint()
            or frozenset((r.aspect, r.value.casefold()) for r in self.rejected)
            != frozenset((r.aspect, r.value.casefold()) for r in car.rejected)
        )
