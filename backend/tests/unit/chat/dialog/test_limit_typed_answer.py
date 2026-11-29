"""The research limit answered by typed words (spec 018 T302, bug B1): only a whole yes phrase continues the paid
research; a reply with a yes/no word that is not one is asked about once with buttons, then read as a stop."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from automind.chat.dialog.nodes import research
from automind.chat.dialog.turn.context import TurnContext
from automind.shared.metering.usage import TurnBudget

JOB: dict[str, Any] = {"car_key": "car#1", "variant_id": "v1", "area": "price", "round": 1}
HIT: dict[str, Any] = {"reasons": ["cost"], "jobs": [JOB]}


class Events:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    async def publish(self, chat_id: str, turn_id: str | None, type_: str, payload: dict[str, Any]) -> int:
        self.events.append((type_, payload))
        return len(self.events)


class Jobs:
    """The research service: records the jobs it was asked to run again."""

    def __init__(self) -> None:
        self.created: list[Any] = []

    async def create(self, case: Any, jobs: Any) -> list[Any]:
        self.created.append(jobs)
        return [{"job": j} for j in jobs]


@pytest.fixture
def jobs(monkeypatch: pytest.MonkeyPatch) -> Jobs:
    j = Jobs()
    monkeypatch.setattr(research, "_service", lambda c: j)
    return j


def _runtime() -> SimpleNamespace:
    ports = SimpleNamespace(events=Events())
    budget = TurnBudget(chat_id="chat-l", turn_id="turn-l", prices=None)  # type: ignore[arg-type]
    ctx = TurnContext(ports=ports, chat_id="chat-l", turn_id="turn-l", budget=budget)  # type: ignore[arg-type]

    async def case() -> Any:
        return SimpleNamespace(cars=[])

    ctx.case = case  # type: ignore[method-assign]
    return SimpleNamespace(context=ctx)


async def _apply(text: str, payload: dict[str, Any] | None = None) -> Any:
    state = {"resume": {"choice": "text", "text": text}, "limit_hit": HIT, "confirm_payload": payload,
             "language": "ru"}  # fmt: skip
    return await research.apply_limit(state, _runtime())  # type: ignore[arg-type]


@pytest.mark.parametrize("text", ["да", "продолжай", "нет проблем, продолжай", "no problem, go on", "sigue"])
async def test_a_whole_yes_continues(text: str, jobs: Jobs) -> None:
    out = await _apply(text)
    assert out["route"] is None and out["limit_extensions"] == 1
    assert [(j.car_key, j.area) for j in jobs.created[0]] == [("car#1", "price")]


@pytest.mark.parametrize("text", ["давайте остановимся", "ok but stop", "нет", "хватит", "no, para"])
async def test_a_whole_no_stops(text: str, jobs: Jobs) -> None:
    out = await _apply(text)
    assert (out["jobs"], out["route"], jobs.created) == ([], None, [])


@pytest.mark.parametrize("text", ["данные устарели", "добавь X5"])
async def test_words_without_a_yes_or_no_are_a_new_message(text: str, jobs: Jobs) -> None:
    out = await _apply(text)
    assert (out["jobs"], out["route"], out["user_text"], jobs.created) == ([], "interpret", text, [])


@pytest.mark.parametrize("text", ["да нет", "yes but cheaper", "si, pero para", "давай, но не больше евро"])
async def test_an_unclear_reply_is_asked_once_with_buttons_then_a_stop(text: str, jobs: Jobs) -> None:
    out = await _apply(text)
    payload = out["confirm_payload"]
    assert (out["route"], out["jobs"], out["limit_hit"]) == ("clarify", [], HIT)
    assert payload["clarify"] is True and payload["action"] == "CONFIRM_LIMIT"
    assert [o["id"] for o in payload["options"]] == ["continue", "stop"]
    assert payload["text"].startswith("Не понял ответ «")
    assert research.route_after_limit(out) == "wait_limit"
    again = await _apply(text, payload)
    assert (again["jobs"], again["route"], jobs.created) == ([], None, [])
