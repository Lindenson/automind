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


class Car(BaseModel):
    """One car. Changed only through `Case` methods (spec G3): `Case` builds the next `Car` with `model_copy`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: CarKey
    make: str = Field(min_length=1)
    model: str = Field(min_length=1)
    condition: Condition = Condition.UNKNOWN
    stated_version: bool = False  # the person named an engine, a trim, a gearbox or a version
    version: VersionState = Field(default_factory=Unresolved, discriminator="kind")

    @property
    def name(self) -> str:
        return f"{self.make} {self.model}"
