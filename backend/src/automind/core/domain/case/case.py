"""The Case aggregate: the one root of the dialog's domain. Everything the case becomes goes through its methods; each
method returns the next case (the case is immutable) and the outcome of the change, and records domain events.

The case never calls a port: it receives what the outside found (`Lookup`s) and what the rule tables decided
(`VersionVerdict`s) as arguments, and hands back the facts the tables decide on (`version_facts`). Loading, saving and
publishing its events is the repository's job, called by a use case (spec G1, G4)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from automind.core.domain.case.answers import ConfirmAll, FreeText, PickVariant, RemoveCar, Skip, VersionsAnswer
from automind.core.domain.case.car import Car, CarIdentity
from automind.core.domain.case.decisions import AlternativesByCar, Verdicts, VersionFacts
from automind.core.domain.case.events import (
    CarRemoved,
    DomainEvent,
    QuestionClosed,
    QuestionOpened,
    VersionAccepted,
    VersionDropped,
)
from automind.core.domain.case.outcomes import (
    AnswerIgnored,
    AnswerOutcome,
    CarDropped,
    CarsSynced,
    NeedsReading,
    ProposeOutcome,
    SyncOutcome,
    TooManyCars,
    VersionsConfirmed,
    VersionsProposed,
    VersionsSkipped,
)
from automind.core.domain.case.question import OpenQuestion, VersionsQuestion
from automind.core.domain.case.syncing import Keys, confirmable, confirmed_car, sync_events, synced
from automind.core.domain.case.variant import Lookup
from automind.core.domain.case.version import confirm, decline, pick
from automind.core.domain.case.versioning import Sorted, apply_verdict, facts, offered, same_cars, variant_of
from automind.core.kernel import CarKey, CaseId, InvariantViolated, QuestionId

MAX_CARS = 3


class Case(BaseModel):
    """The person's case: the cars, how exactly each is known, and the question the case waits on."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: CaseId
    revision: int = Field(default=0, ge=0)  # the stored revision this case was loaded at (optimistic locking)
    cars: tuple[Car, ...] = ()
    question: OpenQuestion | None = None
    cars_card_open: bool = False  # legacy's intake card waits for a yes (until S2): it shows the proposed versions
    events: tuple[DomainEvent, ...] = ()  # recorded since load; the repository publishes and clears them

    # --- invariants: checked on every new case ----------------------------------------------------------------
    @model_validator(mode="after")
    def _invariants(self) -> Self:
        keys = [c.key for c in self.cars]
        if len(keys) != len(set(keys)):
            raise InvariantViolated(f"car keys repeat: {keys}")
        if len(keys) > MAX_CARS:
            raise InvariantViolated(f"at most {MAX_CARS} cars, got {len(keys)}")
        if self.question is not None:
            self.question.check_offers(lambda key: self.car(key).version)
        return self

    # --- creation and reading ---------------------------------------------------------------------------------
    @classmethod
    def start(cls, case_id: CaseId, cars: tuple[Car, ...] = ()) -> Case:
        return cls(id=case_id, cars=cars)

    def car(self, key: CarKey) -> Car:
        """The car `key`. Raises InvariantViolated for a key the case does not have."""
        for c in self.cars:
            if c.key == key:
                return c
        raise InvariantViolated(f"no car {key} in case {self.id}")

    def committed(self) -> tuple[Case, tuple[DomainEvent, ...]]:
        """The case as stored (next revision, no events) and the events to publish, after the repository's check."""
        return self._next(revision=self.revision + 1, events=()), self.events

    # --- cars from the reading (legacy until S3); the intake card's yes (legacy until S2, through app) --------
    def sync_cars(self, identities: tuple[CarIdentity, ...], agrees: Keys = frozenset()) -> tuple[Case, SyncOutcome]:
        """The cars as the reading has them (`syncing.synced`: a renamed car keeps a version in `agrees`, the cars the
        catalogue found to fit what is named now). The open question closes when it offers a car that left or was
        reidentified. More than MAX_CARS: TooManyCars, nothing changed."""
        if len(identities) > MAX_CARS:
            return self, TooManyCars(count=len(identities), limit=MAX_CARS)
        cars, change = synced(self.cars, identities, agrees)
        if cars == self.cars:
            return self, CarsSynced()
        q = self.question
        closed = q.id if q and {*change.removed, *change.reidentified}.intersection(q.cars()) else None
        events = [*sync_events(change), *([QuestionClosed(question=closed)] if closed else [])]
        nxt = self._next(cars=cars, question=None if closed else q, events=(*self.events, *events))
        return nxt, change.model_copy(update={"closed": closed})

    def await_cars_card(self, open_: bool) -> Case:
        """The case with the cars card open (`open_`: the person has not said yes to the cars yet) or not."""
        return self if self.cars_card_open == open_ else self._next(cars_card_open=open_)

    def confirm_cars(self) -> tuple[Case, VersionsConfirmed]:
        """Every Proposed and AutoMatched version confirmed (basis kept), no other; an open question closes."""
        done = {c.key: confirmed_car(c) for c in self.cars if confirmable(c)}
        if not done:
            return self, VersionsConfirmed(cars=())
        cars = tuple(done[c.key][0] if c.key in done else c for c in self.cars)
        closed = [QuestionClosed(question=self.question.id)] if self.question else []
        events = (*self.events, *(event for _, event in done.values()), *closed)
        return self._next(cars=cars, question=None, events=events), VersionsConfirmed(cars=tuple(done))

    def version_facts(self, lookups: Mapping[CarKey, Lookup]) -> tuple[VersionFacts, ...]:
        """The facts of the version table, one per looked-up car."""
        return tuple(facts(self.car(key), lookup) for key, lookup in lookups.items())

    # --- versions: the table's facts, propose ---------------------------------------------------------------
    def propose_versions(
        self, lookups: Mapping[CarKey, Lookup], verdicts: Verdicts, alternatives: AlternativesByCar
    ) -> tuple[Case, ProposeOutcome]:
        """Apply the tables' verdicts; a proposed car opens a versions question, unless the open cars card shows it."""
        same_cars(lookups, verdicts, alternatives)
        cars = {c.key: c for c in self.cars}
        events: list[DomainEvent] = [QuestionClosed(question=self.question.id)] if self.question else []
        sorted_out = Sorted()
        for key, verdict in verdicts.items():
            cars[key], changed = apply_verdict(cars[key], lookups[key], verdict, alternatives[key], sorted_out)
            events.extend(changed)
        nxt = self._next(cars=tuple(cars.values()), question=None, events=(*self.events, *events))
        if not sorted_out.choices or self.cars_card_open:
            on_card = tuple(c.car for c in sorted_out.choices)
            return nxt, sorted_out.nothing().model_copy(update={"on_cars_card": on_card})
        question = VersionsQuestion(id=self._question_id("versions"), choices=tuple(sorted_out.choices))
        opened = nxt._next(question=question, events=(*nxt.events, QuestionOpened(question=question.id)))
        return opened, VersionsProposed(
            question=question.id, choices=question.choices, accepted=tuple(sorted_out.accepted)
        )

    # --- versions: the person's answer ------------------------------------------------------------------------
    def answer_versions(self, question: QuestionId, answer: VersionsAnswer) -> tuple[Case, AnswerOutcome]:
        """The person's answer to the open versions question. A stale question id changes nothing."""
        q = self.question
        if q is None or q.id != question:
            return self, AnswerIgnored(reason=f"{question} is not the open question")
        match answer:
            case FreeText(text=text):
                return self, NeedsReading(text=text, question=q.id)
            case Skip():
                return self._drop_proposals(q), VersionsSkipped()
            case RemoveCar(car=key):
                return self._remove(q, key), CarDropped(car=key)
            case PickVariant() if not offered(q, answer):
                return self, AnswerIgnored(reason=f"{answer.variant} was not offered for {answer.car}")
            case PickVariant() | ConfirmAll():
                return self._confirm(q, answer)

    def _confirm(self, q: VersionsQuestion, answer: PickVariant | ConfirmAll) -> tuple[Case, VersionsConfirmed]:
        chosen_for_me = isinstance(answer, ConfirmAll) and answer.chosen_for_me
        cars = {c.key: c for c in self.cars}
        events: list[DomainEvent] = []
        for choice in q.choices:
            state = cars[choice.car].version
            if isinstance(answer, PickVariant) and answer.car == choice.car:
                new = pick(state, variant_of(choice, answer))
            else:
                new = confirm(state, chosen_for_me=chosen_for_me)
            cars[choice.car] = cars[choice.car].model_copy(update={"version": new})
            events.append(VersionAccepted(car=choice.car, variant=new.variant.id, confirmed=True, basis=new.basis))
        closed = self._next(
            cars=tuple(cars.values()), question=None, events=(*self.events, *events, QuestionClosed(question=q.id))
        )
        return closed, VersionsConfirmed(cars=q.cars())

    def _drop_proposals(self, q: VersionsQuestion) -> Case:
        asked = q.cars()
        cars = tuple(c.model_copy(update={"version": decline(c.version)}) if c.key in asked else c for c in self.cars)
        dropped = tuple(VersionDropped(car=k) for k in q.cars())
        return self._next(cars=cars, question=None, events=(*self.events, *dropped, QuestionClosed(question=q.id)))

    def _remove(self, q: VersionsQuestion, key: CarKey) -> Case:
        self.car(key)  # raises for an unknown car
        rest = tuple(c for c in self.cars if c.key != key)
        events = (*self.events, CarRemoved(car=key), QuestionClosed(question=q.id))
        closed = self._next(cars=self.cars, question=None)  # close first: the question may offer the removed car
        return closed._next(cars=rest, events=events)

    # --- plumbing ---------------------------------------------------------------------------------------------
    def _next(self, **update: Any) -> Case:
        """The next case with `update` applied, validated (invariants run; `model_copy` would skip them)."""
        return Case(**{**dict(self), **update})

    def _question_id(self, kind: str) -> QuestionId:
        """Deterministic: the same case at the same revision opens the same question id (replay gives equal ids)."""
        return QuestionId(f"{self.id}/r{self.revision}/{kind}/{len(self.events)}")
