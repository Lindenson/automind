"""The feature's use cases. Each is one transaction: load the case, get what the case cannot get itself (catalogue,
rule tables), let the case change itself, save. No business decision is made here (spec U1-U6)."""

from __future__ import annotations

from automind.core.domain.case import AnswerIgnored, Case, NeedsReading
from automind.core.features.common import retry_on_conflict
from automind.core.features.version_confirmation.dto import (
    AnswerVersionsCmd,
    CarsConfirmed,
    ConfirmCarsCmd,
    Proposal,
    ProposeVersionsCmd,
    VersionsAnswered,
)
from automind.core.features.version_confirmation.rules import VERSION_ALTERNATIVES, VERSION_DECISION
from automind.core.kernel import CarKey
from automind.core.ports import CaseRepository, DecisionEngine, VersionCatalogue


class ProposeVersions:
    """Look the cars' versions up, let the version and alternatives tables decide per car, and let the case
    propose or accept."""

    def __init__(self, cases: CaseRepository, catalogue: VersionCatalogue, rules: DecisionEngine) -> None:
        self.cases, self.catalogue, self.rules = cases, catalogue, rules

    async def __call__(self, cmd: ProposeVersionsCmd) -> Proposal:
        return await retry_on_conflict(lambda: self._once(cmd))

    async def _once(self, cmd: ProposeVersionsCmd) -> Proposal:
        case = await self.cases.load(cmd.case)
        lookups = {key: await self.catalogue.lookup(case.car(key)) for key in cmd.cars}
        facts = case.version_facts(lookups)
        decided = {f.car: self.rules.decide(VERSION_DECISION, f) for f in facts}
        others = {f.car: self.rules.decide(VERSION_ALTERNATIVES, f) for f in facts}
        verdicts = {key: d.value.verdict for key, d in decided.items()}
        case, outcome = case.propose_versions(lookups, verdicts, {key: d.value for key, d in others.items()})
        await self.cases.save(case)
        traces = tuple(d.trace for d in (*decided.values(), *others.values()))
        return Proposal(outcome=outcome, car_names=_names(case), decided_by=traces)


class AnswerVersions:
    """Let the case take the person's answer to its versions question; save when the case changed."""

    def __init__(self, cases: CaseRepository) -> None:
        self.cases = cases

    async def __call__(self, cmd: AnswerVersionsCmd) -> VersionsAnswered:
        return await retry_on_conflict(lambda: self._once(cmd))

    async def _once(self, cmd: AnswerVersionsCmd) -> VersionsAnswered:
        case = await self.cases.load(cmd.case)
        case, outcome = case.answer_versions(cmd.question, cmd.answer)
        if not isinstance(outcome, NeedsReading | AnswerIgnored):
            await self.cases.save(case)
        return VersionsAnswered(outcome=outcome)


class ConfirmCars:
    """The intake card's yes: let the case confirm every version it proposed or took; save when one was."""

    def __init__(self, cases: CaseRepository) -> None:
        self.cases = cases

    async def __call__(self, cmd: ConfirmCarsCmd) -> CarsConfirmed:
        return await retry_on_conflict(lambda: self._once(cmd))

    async def _once(self, cmd: ConfirmCarsCmd) -> CarsConfirmed:
        case = await self.cases.load(cmd.case)
        case, outcome = case.confirm_cars()
        if outcome.cars:
            await self.cases.save(case)
        return CarsConfirmed(outcome=outcome)


def _names(case: Case) -> dict[CarKey, str]:
    return {car.key: car.name for car in case.cars}
