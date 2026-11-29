"""Spec 018 T303 (bug B2): a yes to the research cost is bound to the plan and the sum it was given for, not to the
turn. Approve → the research pauses at a limit → a typed message there makes the plan dearer than the yes → the cost
is confirmed again, never researched on the earlier yes."""

from dataclasses import dataclass

import pytest

from automind.chat.dialog.graph import build_graph
from automind.chat.dialog.runner import ChatRunner
from automind.chat.infrastructure.persistence.repositories import MessageRepo
from tests.fakes.fixture_search import FixtureSearch

from .conftest import budget_factory, make_ports
from .test_research_flow import INTERPRET, llm_for_research
from .test_research_flow import fresh_variant as fresh_variant  # noqa: F401  (fixture)

pytestmark = pytest.mark.usefixtures("fresh_variant")


@dataclass
class Priced:
    """An estimate the test sets: the whole plan at `eur`."""

    eur: float

    async def estimate(self, jobs: list[tuple[str, str]], rounds: int) -> float:
        return self.eur if jobs else 0.0


async def test_a_dearer_plan_after_the_yes_is_confirmed_again(saver, chat_id):
    llm = llm_for_research().queue("interpreter", INTERPRET).queue("reporter", "Report.")
    ports = make_ports(llm=llm, search=FixtureSearch("racer"))
    ports.estimator = price = Priced(0.40)
    rn = ChatRunner(build_graph(saver, tools=[]), ports, budget_factory(max_llm_calls=4), messages=MessageRepo())
    w = await rn.run_turn(chat_id, "FixtureMake Racer for a race enthusiast")
    assert w.confirm["kind"] == "intake" and w.confirm["estimate"]["eur"] == 0.40, w.reply_text
    w = await rn.resume(chat_id, {"choice": "yes"})  # the yes: this plan, €0.40
    assert w.status == "WAITING_CONFIRMATION" and w.confirm["kind"] == "limit", (w.status, w.reply_text)
    before = len(await ports.jobs.for_turn(w.turn_id))
    price.eur = 0.90  # the plan left now costs more than the yes covered
    llm.queue("interpreter", {"request": "compare", "language": "en", "delta": {"set_depth": "DEEP"}})
    r = await rn.resume(chat_id, {"choice": "text", "text": "research it deeper"})
    assert r.status == "WAITING_CONFIRMATION" and r.confirm["kind"] == "cost", (r.status, r.action, r.reply_text)
    assert r.confirm["estimate"]["eur"] == 0.90
    assert len(await ports.jobs.for_turn(r.turn_id)) == before  # nothing more researched without the new yes
    llm.queue("reporter", "Report.")
    done = await rn.resume(chat_id, {"choice": "run"})  # the new yes covers the dearer plan
    assert len(await ports.jobs.for_turn(done.turn_id)) > before, (done.status, done.action)
