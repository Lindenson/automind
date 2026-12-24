"""The core's ports for one turn of the live graph (spec 019 plan-1b §4, "per-turn dependencies").

The pipeline is bound once, at start-up, while the legacy ports are per chat and per run: the case file, its cache and
its lock live in the run's `TurnContext`. The dependencies below are bound once and resolve the run's context on
every call from LangGraph's runtime, so a use case built with them serves whichever turn calls it:

- `TurnCases` — `LegacyCases` over the run's case file (the core owns the versions);
- `TurnCatalogue` — `legacy_catalogue` over the run's case file, at its comparison level;
- `TurnWait` — the versions card as a LangGraph interrupt; the client's reply (`choice` / `text`) is read by
  `replies.reply`;
- `OpenQuestion` — the versions question open in the run's case file.

Outside a graph run (no runtime) they raise ContractError."""

from __future__ import annotations

import logging

from langgraph.runtime import get_runtime
from langgraph.types import interrupt

from automind.chat.application.services.identification import catalogue
from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.dialog.context import current_year
from automind.chat.dialog.turn.context import TurnContext
from automind.chat.domain.case import core_projection
from automind.core.adapters.legacy.agreeing import Agreeing
from automind.core.adapters.legacy.cases import LegacyCases
from automind.core.adapters.legacy.catalogue import legacy_catalogue
from automind.core.adapters.legacy.replies import LeaveCard, reply
from automind.core.board import Card, UserAnswer
from automind.core.domain.case import Car, Case, DomainEvent, Lookup
from automind.core.kernel import CaseId, ContractError, QuestionId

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


class OpenQuestion:
    """The versions question open in the run's case file (the projection's pending): the question a typed answer to
    the card answers (plan-1b 3a). Legacy leaves that pending to the projection, so it is the one the interpreter saw.
    Raises ContractError when none is open."""

    async def __call__(self) -> QuestionId:
        pending = (await _context().case()).pending
        if pending is None or pending.kind != core_projection.PENDING_KIND or not pending.items:
            raise ContractError("typed_answer", "a typed answer to the versions card, but no versions question is open")
        return QuestionId(str(pending.items[0]["question"]))


async def sync_cars(context: TurnContext) -> None:
    """The core case synced with the legacy reading of the cars and saved when that changed it: a car the person
    changed loses its version (`Case.sync_cars`, 3f) and the projection shows it to legacy at once. Legacy runs this
    before it identifies the cars, in place of the resets it wrote itself before 1b."""
    cases = _cases(context)
    case = await cases.load(CaseId(context.chat_id))
    if case.events:
        await cases.save(case)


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
    return LegacyCases(CaseId(c.chat_id), c, _published, Agreeing(_variant_by_id))


async def _variant_by_id(variant_id: str) -> VariantRow | None:
    row = await catalogue.get_variant(variant_id)
    return catalogue.variant_dict(row) if row is not None else None


async def _published(event: DomainEvent) -> None:
    """The case's events: nothing subscribes yet, they are logged."""
    log.info("core event %s", event.kind)
