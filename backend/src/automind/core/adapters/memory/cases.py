"""`CaseRepository` in memory, with the same optimistic locking and event publishing as the real store."""

from __future__ import annotations

from automind.core.domain.case import Case, DomainEvent
from automind.core.kernel import CaseId
from automind.core.ports.cases import VersionConflict


class InMemoryCases:
    def __init__(self, *cases: Case) -> None:
        self._cases: dict[CaseId, Case] = {c.id: c for c in cases}
        self.published: list[DomainEvent] = []

    async def load(self, case_id: CaseId) -> Case:
        return self._cases[case_id]

    async def save(self, case: Case) -> Case:
        stored = self._cases.get(case.id)
        if stored is not None and stored.revision != case.revision:
            raise VersionConflict(case.id, case.revision, stored.revision)
        saved, events = case.committed()
        self._cases[case.id] = saved
        self.published.extend(events)
        return saved
