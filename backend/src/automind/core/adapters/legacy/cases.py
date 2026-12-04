"""`CaseRepository` over the legacy case file (spec 018 §G5, T402): the core's `Case` of a flagged chat is stored whole
in `CaseFile.case_v2`, in the same record and under the same optimistic lock as the rest of the file.

On load the cars are synced from the legacy reading (`Case.sync_cars`; who a car is stays legacy's until S3); a car
whose named version changed keeps its version when the catalogue finds it fits the new words (`Agreeing`, 3f). The
projection for legacy code (the cars' version fields, a `CONFIRM_VARIANTS` pending) is only written, never read back
into the case; on load it is compared with `case_v2` for the cars whose identity did not change, and a difference is
counted (`automind_core_projection_differs_total`). In `LIVE` mode the core owns the versions: the projection is
written on save and a difference is a `ContractError` (a legacy writer the flag missed). In `SHADOW` mode (S0 until
S1) legacy still writes the versions: only `case_v2` is written, a difference is only counted.

A chat without `case_v2` starts an empty case: a `Case` is never built from the legacy version fields."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from enum import StrEnum
from typing import Protocol

from prometheus_client import Counter

from automind.chat.application.ports import VersionConflict as FileConflict
from automind.chat.domain.case import CaseFile, core_projection
from automind.core.adapters.legacy.agreeing import Agreeing
from automind.core.adapters.legacy.identities import identities
from automind.core.domain.case import CarIdentity, Case, DomainEvent
from automind.core.kernel import CaseId, ContractError
from automind.core.ports.cases import VersionConflict

log = logging.getLogger(__name__)

DIFFERS = Counter(
    "automind_core_projection_differs_total",
    "Loads of a core case whose legacy projection differs from it (a legacy writer of the versions), by mode",
    ["mode"],
)


class Mode(StrEnum):
    LIVE = "live"  # the core owns the versions: the projection is written; a differing one is a ContractError
    SHADOW = "shadow"  # legacy still writes the versions: only case_v2 is written; a difference is counted


class CaseFiles(Protocol):
    """The chat's legacy case file as a turn reads and saves it (`TurnContext`: one cache, one version)."""

    async def case(self) -> CaseFile: ...

    async def save_case(self, case: CaseFile, changes: list[str], *, publish: bool = True) -> int: ...


Publish = Callable[[DomainEvent], Awaitable[None]]


class LegacyCases:
    """The case of one chat (`chat`), over its case file. `publish` receives the events of every save; `agreeing`
    judges which renamed cars keep their version."""

    def __init__(self, chat: CaseId, files: CaseFiles, mode: Mode, publish: Publish, agreeing: Agreeing) -> None:
        self._chat, self._files, self._mode, self._publish, self._agreeing = chat, files, mode, publish, agreeing

    async def load(self, case_id: CaseId) -> Case:
        self._own(case_id)
        file = await self._files.case()
        stored = file.case_v2 or Case.start(case_id)
        found = identities(file)
        self._check(file, stored, found)
        case, _ = stored.sync_cars(found, await self._agreeing(file, stored, found))
        return case

    async def save(self, case: Case) -> Case:
        self._own(case.id)
        file = await self._files.case()
        stored = file.case_v2.revision if file.case_v2 else 0
        if stored != case.revision:
            raise VersionConflict(case.id, case.revision, stored)
        saved, events = case.committed()
        write = core_projection.project if self._mode is Mode.LIVE else core_projection.keep
        write(file, saved)
        changes = [f"core: {e.kind}" for e in events] or ["core: case"]
        try:
            await self._files.save_case(file, changes)
        except FileConflict as e:
            raise VersionConflict(case.id, case.revision, e.current) from e
        for event in events:
            await self._publish(event)
        return saved

    def _own(self, case_id: CaseId) -> None:
        if case_id != self._chat:
            raise KeyError(case_id)

    def _check(self, file: CaseFile, stored: Case, found: tuple[CarIdentity, ...]) -> None:
        cars = {c.key: c for c in stored.cars}
        same = frozenset(i.key for i in found if i.key in cars and not (i.resets(c := cars[i.key]) or i.renames(c)))
        differs = core_projection.differences(file, stored, same)
        if not differs:
            return
        DIFFERS.labels(mode=self._mode.value).inc()
        log.warning("case %s: the legacy projection differs from case_v2: %s", stored.id, "; ".join(differs))
        if self._mode is Mode.LIVE:
            raise ContractError("legacy_cases", f"the projection differs from case_v2: {'; '.join(differs)}")
