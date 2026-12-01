"""Where cases live. The only way a use case loads or stores a `Case`."""

from __future__ import annotations

from typing import Protocol

from automind.core.domain.case import Case
from automind.core.kernel import CaseId


class VersionConflict(Exception):
    """The case was saved by someone else since it was loaded: load it again and redo the change."""

    def __init__(self, case: CaseId, loaded: int, stored: int) -> None:
        super().__init__(f"case {case}: loaded at revision {loaded}, stored is {stored}")
        self.case, self.loaded, self.stored = case, loaded, stored


class CaseRepository(Protocol):
    async def load(self, case_id: CaseId) -> Case:
        """The stored case. Raises KeyError for an unknown id."""
        ...

    async def save(self, case: Case) -> Case:
        """Store `case` if the stored revision is still `case.revision`; publish its events. Returns the stored case
        (revision + 1, no events). Raises VersionConflict otherwise; nothing is stored then."""
        ...
