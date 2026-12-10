"""The core's ports for one turn of the live graph (spec 019 plan-1b §4, "per-turn dependencies").

The pipeline is bound once, at start-up, while the legacy ports are per chat and per run: the case file, its cache and
its lock live in the run's `TurnContext`. The dependencies below are bound once and resolve the run's context on
every call from LangGraph's runtime, so a use case built with them serves whichever turn calls it:

- `TurnCases` — `LegacyCases` over the run's case file (`LIVE`: the core owns the versions);
- `TurnCatalogue` — `legacy_catalogue` over the run's case file, at its comparison level;
- `TurnWait` — the versions card as a LangGraph interrupt; the client's reply (`choice` / `text`) is read by
  `replies.reply`.

Outside a graph run (no runtime) they raise ContractError."""

from __future__ import annotations

import logging

from langgraph.runtime import get_runtime
from langgraph.types import interrupt

from automind.chat.application.services.identification import catalogue
from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.dialog.context import current_year
from automind.chat.dialog.turn.context import TurnContext
from automind.core.adapters.legacy.agreeing import Agreeing
from automind.core.adapters.legacy.cases import LegacyCases, Mode
from automind.core.adapters.legacy.catalogue import legacy_catalogue
from automind.core.adapters.legacy.replies import LeaveCard, reply
from automind.core.board import Card, UserAnswer
from automind.core.domain.case import Car, Case, DomainEvent, Lookup
from automind.core.kernel import CaseId, ContractError

log = logging.getLogger(__name__)


class TurnCases:
    """`CaseRepository` of the running turn's chat."""

    async def load(self, case_id: CaseId) -> Case:
        return await _cases(_context()).load(case_id)

    async def save(self, case: Case) -> Case:
        return await _cases(_context()).save(case)


class TurnCatalogue:
    """`VersionCatalogue` over the running turn's case file."""

    async def lookup(self, car: Car) -> Lookup:
        c = _context()
        return await legacy_catalogue(c.ports, await c.case(), current_year(c)).lookup(car)


class TurnWait:
    """`AnswerWait` of the live graph: pauses the turn on the card (the interrupt's value is the card; the turn's
    reply renders it for the client) and reads the reply the client resumes with."""

    def ask(self, card: Card) -> UserAnswer:
        return answer_of(interrupt(card.model_dump(mode="json")), card)


def answer_of(resumed: object, card: Card) -> UserAnswer:
    """The person's answer to `card` in the resume value: the client's dict, or typed words as they are. A chip edit
    (`LeaveCard`, the versions card shows none) is read as the words it carries."""
    got = reply(resumed if isinstance(resumed, dict) else {"text": str(resumed)}, card.question)
    if isinstance(got, LeaveCard):
        return UserAnswer(question=card.question, text=got.value or got.field)
    return got


def _context() -> TurnContext:
    try:
        context = get_runtime(TurnContext).context
    except RuntimeError as e:
        raise ContractError("turn", "a core port used outside a run of the turn graph") from e
    if not isinstance(context, TurnContext):
        raise ContractError("turn", f"the run's context is {type(context).__name__}, not TurnContext")
    return context


def _cases(c: TurnContext) -> LegacyCases:
    return LegacyCases(CaseId(c.chat_id), c, Mode.LIVE, _published, Agreeing(_variant_by_id))


async def _variant_by_id(variant_id: str) -> VariantRow | None:
    row = await catalogue.get_variant(variant_id)
    return catalogue.variant_dict(row) if row is not None else None


async def _published(event: DomainEvent) -> None:
    """The case's events: nothing subscribes yet, they are logged."""
    log.info("core event %s", event.kind)
