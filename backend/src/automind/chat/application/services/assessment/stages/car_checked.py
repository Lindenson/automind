"""One car checked against the catalogue before the policy decides: the car looked up; a version set earlier that
legacy would have dropped is counted (the core keeps it, spec 019 1b). The version itself is the core's: the policy
sends an unsettled car to the versions fragment."""

from __future__ import annotations

from automind.chat.application.services.identification import assessment, revalidation
from automind.chat.application.services.identification.contracts import Assessment
from automind.chat.domain.case import CaseCar
from automind.shared.contracts.config import Reference


async def car_checked(car: CaseCar, ref: Reference, year: int, level: str) -> tuple[Assessment, list[str]]:
    """The car's assessment and what changed on it (nothing now: the core owns the version)."""
    await revalidation.count_kept(car, ref, year, level)
    return await assessment.assess_car(car, ref, year, level), []
