"""Spec 012 S9 (T074): characterisation of the CONFIRM_VARIANTS and CONFIRM_COST confirmations (prepare → apply),
which no graph scenario reaches since the intake card (spec 005 R7) comes first. Pinned before the dialog's logic
moves into services. Nodes run with an in-memory case store, event log and messages; the catalogue is the test
database (test-only makes "S9…", removed before each test)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast

import pytest
from sqlalchemy import delete

from automind.chat.application.ports import VersionConflict
from automind.chat.application.services.identification.contracts import VariantIdentity
from automind.chat.dialog.nodes import confirm
from automind.chat.dialog.prompts import load_all
from automind.chat.dialog.turn.context import TurnContext
from automind.chat.domain.case import Approval, CaseCar, CaseFile, Pending
from automind.delivery.bootstrap import reference
from automind.shared.infrastructure import db
from tests.unit.chat.dialog.policy.builder import config

MAKE = "S9Confirm"


@dataclass
class Store:
    """Cases, events and messages of one chat, in memory."""

    case: dict[str, Any] | None = None
    versions: list[list[str]] = field(default_factory=list)
    events: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    messages: list[tuple[str, str, Any]] = field(default_factory=list)

    async def latest(self, chat_id: str) -> tuple[int, dict[str, Any] | None, str | None]:
        return len(self.versions), self.case, None

    async def save_version(self, chat_id: str, data: dict[str, Any], changed_by: str, change_log: list[str], *,
                           expected: int) -> int:  # fmt: skip
        if expected != len(self.versions):
            raise VersionConflict(len(self.versions))
        self.case = data
        self.versions.append(change_log)
        return len(self.versions)

    async def publish(self, chat_id: str, turn_id: str | None, type_: str, payload: dict[str, Any]) -> int:
        self.events.append((type_, payload))
        return len(self.events)

    async def save(self, chat_id: str, role: str, text: str, blocks: Any, turn_id: str | None = None) -> Any:
        self.messages.append((role, text, blocks))
        return SimpleNamespace(id=f"m{len(self.messages)}", created_at=datetime(2026, 11, 1, tzinfo=UTC))


class LLM:
    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)

    async def structured(self, name: str, schema: Any, prompt: str, user: str) -> Any:
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


def _runtime(store: Store, case: CaseFile, llm: LLM | None = None) -> SimpleNamespace:
    store.case = case.model_dump(mode="json")
    clock = SimpleNamespace(now=lambda: datetime(2026, 11, 1, tzinfo=UTC))
    ports = SimpleNamespace(ref=reference(load_all()), cases=store, events=store, messages=store, llm=llm or LLM(),
                            acquisition=None, clock=clock, policy=config())  # fmt: skip
    return SimpleNamespace(context=TurnContext(ports=ports, chat_id="chat-s9", turn_id="turn-s9", budget=None))  # type: ignore[arg-type]


def _case(store: Store) -> CaseFile:
    return CaseFile.model_validate(store.case)


def _ident(**kw: Any) -> VariantIdentity:
    base: dict[str, Any] = dict(make=MAKE, model="Cx", generation="G1", generation_years_from=2019,
                                generation_years_to=None, variant_name="2.0 diesel 150 CV", powertrain="ICE",
                                certainty="exact", engine_cc=1998, power_kw=110, fuel="diesel")  # fmt: skip
    return VariantIdentity(**{**base, **kw})


def _car(**kw: Any) -> CaseCar:
    base: dict[str, Any] = dict(key="car#1", request_text=f"{MAKE} Cx", make=MAKE, model="Cx", condition="USED",
                                year=2021)  # fmt: skip
    return CaseCar(**{**base, **kw})


@pytest.fixture(autouse=True)
async def _db() -> None:
    await db.init_db()
    async with db.sessionmaker()() as s:
        await s.execute(delete(db.Variant).where(db.Variant.make.like("S9%")))
        await s.commit()


# --- CONFIRM_VARIANTS ------------------------------------------------------------------------------------------


async def test_prepare_cost_states_the_estimate_and_the_cap() -> None:
    store = Store()
    car = _car(variant_id="x", label="S9Confirm Cx 2.0")
    state = {"decision": {"cars": ["car#1"], "over_cap": True}, "cost_estimate": 1.234, "language": "en",
             "research_plan": {"jobs": [["car#1", "x", "price"], ["car#1", "x", "specs"]]}}  # fmt: skip
    out = await confirm.prepare_cost(state, _runtime(store, CaseFile(cars=[car])))  # type: ignore[arg-type]
    p = out["confirm_payload"]
    assert (p["kind"], p["action"]) == ("cost", "CONFIRM_COST")
    assert p["estimate"] == {"eur": 1.234, "cars": 1, "areas": ["price", "specs"], "depth": "STANDARD"}
    assert "1.23" in p["text"] and "S9Confirm Cx 2.0" in p["text"]
    assert _case(store).pending is not None and _case(store).pending.kind == "CONFIRM_COST"
    assert store.events[-1] == ("status", {"stage": "estimating", "text": "Estimated research cost €1.23"})


async def test_apply_cost_approves_or_remembers_the_refusal() -> None:
    store = Store()
    pending = CaseFile(cars=[_car()], pending=Pending(kind="CONFIRM_COST", items=[]))
    out = await confirm.apply_cost({"resume": {"choice": "run"}, "research_plan": {"key": "plan-1"},
                                    "cost_estimate": 0.456}, _runtime(store, pending))  # type: ignore[arg-type]  # fmt: skip
    assert out["route"] == "assess" and _case(store).pending is None and _case(store).declined_plan is None
    assert _case(store).approval == Approval(plan_key="plan-1", max_eur=Decimal("0.46"))  # spec 018 T303: plan + sum
    out = await confirm.apply_cost({"resume": {"choice": "stop"}, "research_plan": {"key": "plan-1"}},
                                   _runtime(store, pending))  # type: ignore[arg-type]  # fmt: skip
    assert out["route"] == "assess" and _case(store).approval is None
    assert _case(store).declined_plan == "plan-1" and store.versions[-1] == ["research declined"]
    out = await confirm.apply_cost({"resume": {"choice": "text", "text": "only specs"}}, _runtime(store, pending))  # type: ignore[arg-type]
    assert (out["route"], out["user_text"]) == ("interpret", "only specs")


TYPED_COST_ANSWERS = [("да", True), ("Sí, por favor", True), ("no problem, go on", True),
                      ("давайте остановимся", False), ("ok but stop", False), ("no", False)]  # fmt: skip


@pytest.mark.parametrize(("text", "approved"), TYPED_COST_ANSWERS)
async def test_apply_cost_a_typed_whole_yes_or_no_answers_like_a_button(text: str, approved: bool) -> None:
    """Spec 018 T302 (B1): a typed whole yes / no phrase is the button; a refusal is remembered for the plan."""
    store = Store()
    pending = CaseFile(cars=[_car()], pending=Pending(kind="CONFIRM_COST", items=[]))
    out = await confirm.apply_cost({"resume": {"choice": "text", "text": text}, "research_plan": {"key": "plan-1"}},
                                   _runtime(store, pending))  # type: ignore[arg-type]  # fmt: skip
    assert out["route"] == "assess" and (_case(store).approval is not None) is approved
    assert _case(store).declined_plan == (None if approved else "plan-1")


@pytest.mark.parametrize("text", ["данные устарели", "да нет", "yes but cheaper", "si, pero para", "да, но дешевле"])
async def test_apply_cost_other_typed_words_never_approve(text: str) -> None:
    """Spec 018 T302 (B1): anything but a whole yes / no phrase goes to the interpreter — never a silent yes."""
    store = Store()
    pending = CaseFile(cars=[_car()], pending=Pending(kind="CONFIRM_COST", items=[]))
    out = await confirm.apply_cost({"resume": {"choice": "text", "text": text}}, _runtime(store, pending))  # type: ignore[arg-type]
    assert (out["route"], out["user_text"]) == ("interpret", text) and _case(store).approval is None


async def test_a_skipped_versions_card_ends_the_turn_asking_which_versions() -> None:
    out = await confirm.variants_skipped(cast(Any, {"language": "en"}), cast(Any, _runtime(Store(), CaseFile())))
    assert out["action"] == "CONFIRM_VARIANTS" and out["reply_text"].startswith("OK — tell me which exact variants")


def test_routes_after_apply() -> None:
    assert confirm.route_after_apply({"route": "end"}) == "end"  # type: ignore[typeddict-item]
    assert confirm.route_after_apply({}) == "assess"  # type: ignore[typeddict-item]
