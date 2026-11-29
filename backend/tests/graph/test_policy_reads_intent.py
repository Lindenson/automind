"""Spec 013 T041: the policy reads the understanding's intent. While a question about the cars is open, a general
question is answered and the question asked again (ANSWER_AND_REASK, no attempt counted); "отменяй поиск" stops —
the open question closes, the case stays, nothing is asked (STOP, bug 10)."""

from __future__ import annotations

import dataclasses
import uuid

from automind.chat.dialog.graph import build_graph
from automind.chat.dialog.runner import ChatRunner
from automind.chat.infrastructure.persistence.repositories import MessageRepo
from tests.fakes.fake_llm import FakeLLM
from tests.fakes.fixture_search import FixtureSearch

from .conftest import budget_factory, make_ports

FIRST = {"language": "ru", "goals": [{"kind": "compare"}],
         "case_changes": {"add_cars": [{"request_text": "та китайская", "condition": "NEW"}]}}  # fmt: skip
GENERAL = {"language": "ru", "goals": [{"kind": "ask_general", "question": "что такое DSG?"}]}
STOP = {"language": "ru", "goals": [{"kind": "stop"}], "reaction": "complaint"}


def _runner(saver, llm: FakeLLM) -> ChatRunner:  # noqa: ANN001
    ports = dataclasses.replace(make_ports(llm=llm, search=FixtureSearch("empty")), understanding_shadow=True,
                                understanding_decides=True)  # fmt: skip
    return ChatRunner(build_graph(saver, tools=[]), ports, budget_factory(), messages=MessageRepo())


def _llm() -> FakeLLM:
    llm = FakeLLM()
    llm.responders["asker"] = lambda s, u: "Понял."
    llm.responders["general"] = lambda s, u: "DSG — это роботизированная коробка с двумя сцеплениями."
    return llm


async def _asked(llm: FakeLLM, saver, then: dict) -> tuple[ChatRunner, str, dict]:  # noqa: ANN001
    """A chat whose first turn asked about the car; the understanding reads the next message as `then`."""
    rn = _runner(saver, llm.queue("understander", FIRST).queue("understander", then))
    chat = str(uuid.uuid4())
    first = await rn.run_turn(chat, "сравни ту китайскую")
    assert first.action == "ASK", first.reply_text
    _, data, _ = await rn.ports.cases.latest(chat)
    assert data["pending"] is not None
    return rn, chat, data


async def test_a_general_question_while_a_question_is_open_is_answered_and_asked_again(saver) -> None:  # noqa: ANN001
    llm = _llm()
    rn, chat, before = await _asked(llm, saver, GENERAL)
    r = await rn.run_turn(chat, "а что такое DSG?")
    assert r.action == "ANSWER_AND_REASK", r.reply_text
    assert "general" in llm.roles_called() and "DSG" in r.reply_text
    assert "вернёмся к сравнению" in r.reply_text and "та китайская" in r.reply_text
    _, after, _ = await rn.ports.cases.latest(chat)
    assert after["pending"] is not None  # the question is open again
    assert after["intake"]["attempts"] == before["intake"]["attempts"]  # shown again, not asked anew


async def test_stop_closes_the_open_question_and_keeps_the_case(saver) -> None:  # noqa: ANN001
    llm = _llm()
    rn, chat, before = await _asked(llm, saver, STOP)
    r = await rn.run_turn(chat, "отменяй поиск. пошел в жопу")
    assert r.action == "STOP", r.reply_text
    assert "остановился" in r.reply_text and "?" not in r.reply_text
    _, after, _ = await rn.ports.cases.latest(chat)
    assert after["pending"] is None
    assert after["cars"] == before["cars"]
