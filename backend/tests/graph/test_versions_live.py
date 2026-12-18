"""Spec 019 plan-1b §5: the versions fragment live, end to end on LangGraph with the Postgres checkpointer.

The core owns the versions (`case_v2`); legacy code reads their projection (`cars[i].resolution`). While legacy's
intake card is open (every new or changed car opens it) a proposed version is shown and confirmed on that card, not
on a card of its own (one card, as before the cut-over). The scenarios of the versions card alone — "skip", a loop
in one turn, a ladder find for an old car — are pinned below the graph (`tests/core/domain/test_case_sync.py`,
`tests/unit/chat/dialog/policy/test_versions_done.py`, `tests/core/adapters/test_legacy_catalogue.py`)."""

import uuid
from pathlib import Path

from automind.chat.dialog.runner import ChatRunner
from automind.chat.infrastructure.persistence.repositories import MessageRepo
from automind.core.app.graph import build_graph
from automind.shared.infrastructure import db
from tests.fakes.fake_llm import FakeLLM, FixedEstimator
from tests.fakes.fixture_search import FixtureSearch
from tests.golden.runner import load, seed

from .conftest import budget_factory, forget_make, make_ports
from .test_corrections import _seed_ateca

GOLDEN = Path(__file__).resolve().parents[1] / "golden"
ATECA = {"request_text": "SEAT Ateca 1.0", "make": "SEAT", "model": "Ateca", "condition": "NEW"}
LEAF = {"request_text": "Nissan Leaf 2019", "make": "Nissan", "model": "Leaf", "condition": "USED", "year": 2019}

LEAF_ZE0 = {"make": "Nissan", "model": "Leaf", "generation": "ZE0", "generation_years_from": 2010,
            "generation_years_to": 2017, "variant_name": "24 kWh", "powertrain": "BEV", "body_class": "HATCHBACK",
            "engine_cc": None, "power_kw": 80, "fuel": "bev", "certainty": "exact"}  # fmt: skip

ATECA_MANUAL = {"make": "SEAT", "model": "Ateca", "generation": "KH7", "generation_years_from": 2016,
                "generation_years_to": None, "variant_name": "1.5 TSI 150 CV manual", "powertrain": "ICE",
                "body_class": "SUV", "engine_cc": 1498, "power_kw": 110, "fuel": "petrol",
                "certainty": "exact"}  # fmt: skip


def _llm() -> FakeLLM:
    llm = FakeLLM()
    llm.responders["asker"] = lambda s, u: "Понял."
    llm.responders["reporter"] = lambda s, u: "Отчёт."
    llm.responders["extractor"] = lambda s, u: {"claims": [], "is_about_variant": True}
    llm.responders["answerer"] = lambda s, u: "Ответ."
    llm.responders["resolver"] = lambda s, u: LEAF_ZE0
    return llm


def _said(llm: FakeLLM, request: str, **delta: object) -> None:
    llm.queue("interpreter", {"request": request, "language": "ru", "delta": delta})


def _runner(saver, llm: FakeLLM) -> ChatRunner:  # noqa: ANN001
    ports = make_ports(llm=llm, search=FixtureSearch("empty"))
    ports.estimator = FixedEstimator(eur_per_job=0.2)
    return ChatRunner(build_graph(saver), ports, budget_factory(), messages=MessageRepo())


async def _cars(rn: ChatRunner, chat: str) -> list[tuple[str, str | None]]:
    """Each car's version as the core holds it and as legacy reads it: (core kind, legacy resolution)."""
    _, data, _ = await rn.ports.cases.latest(chat)
    core = {c["key"]: (c["version"] or {}).get("kind", "unresolved") for c in data["case_v2"]["cars"]}
    return [(core[c["key"]], c["resolution"]) for c in data["cars"]]


async def _leaf() -> None:
    await seed(load(GOLDEN / "g12_used_leaf.yaml"))


async def test_a_yes_on_the_intake_card_confirms_in_the_core_and_its_projection(saver) -> None:
    """§5.8: an unambiguous new car is taken without a question; "yes" on the intake card confirms it in `Case`."""
    await _seed_ateca()
    llm = _llm()
    _said(llm, "compare", add_cars=[ATECA])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    w = await rn.run_turn(chat, "SEAT Ateca 1.0 новый")
    assert w.confirm is not None and w.confirm["kind"] == "intake", (w.status, w.reply_text)
    assert await _cars(rn, chat) == [("auto_matched", "AUTO_OK")]
    done = await rn.resume(chat, {"choice": "yes"})
    assert done.status == "DONE" and done.action == "REPORT", (done.status, done.reply_text)
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]


async def test_a_used_car_is_proposed_on_the_intake_card_and_a_new_one_taken(saver) -> None:
    """§5.7: a car added later reopens the intake card; a used car's version is proposed on it (no card of its own),
    the confirmed new car stays confirmed; one yes confirms the used one."""
    await _seed_ateca()
    await _leaf()
    llm = _llm()
    _said(llm, "compare", add_cars=[ATECA])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "SEAT Ateca 1.0 новый")
    await rn.resume(chat, {"choice": "yes"})
    _said(llm, "compare", add_cars=[LEAF])
    w = await rn.run_turn(chat, "и ещё б/у Nissan Leaf 2019")
    assert w.confirm is not None and w.confirm["kind"] == "intake", (w.status, w.reply_text)
    assert [c["key"] for c in w.confirm["card"]["cars"]] == ["car#1", "car#2"]
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED"), ("proposed", "PROPOSED")]
    await rn.resume(chat, {"choice": "yes"})
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED"), ("confirmed", "CONFIRMED")]


async def test_typed_words_on_the_card_never_confirm_and_a_second_card_follows(saver) -> None:
    """§5.1 and §5.6: "yes, but a diesel" typed on the card is a correction, not a yes: the proposal stays open, the
    card comes again with the change; its button confirms."""
    await _leaf()
    llm = _llm()
    _said(llm, "compare", add_cars=[LEAF])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    w = await rn.run_turn(chat, "б/у Nissan Leaf 2019")
    assert w.confirm is not None and w.confirm["kind"] == "intake", (w.status, w.reply_text)
    assert await _cars(rn, chat) == [("proposed", "PROPOSED")]
    _said(llm, "correction", set_car_context=[{"target_key": "car#1", "year": 2020}])
    w2 = await rn.resume(chat, {"choice": "text", "text": "да, но 2020 года"})
    assert w2.confirm is not None and w2.confirm["kind"] == "intake", (w2.status, w2.reply_text)
    assert await _cars(rn, chat) == [("proposed", "PROPOSED")]
    _, data, _ = await rn.ports.cases.latest(chat)
    assert data["cars"][0]["year"] == 2020  # the core takes it on its next load (no core use case ran this turn)
    await rn.resume(chat, {"choice": "yes"})
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]


async def test_a_yes_without_a_card_confirms_nothing(saver) -> None:
    """§5.6: a typed "yes" with no card open is no answer to a card."""
    await _leaf()
    llm = _llm()
    _said(llm, "compare", add_cars=[LEAF])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "б/у Nissan Leaf 2019")
    await rn.resume(chat, {"choice": "yes"})
    before = await _cars(rn, chat)
    _said(llm, "confirm_yes")
    await rn.run_turn(chat, "да")
    assert await _cars(rn, chat) == before == [("confirmed", "CONFIRMED")]


async def _automatic_ateca() -> None:
    """One SEAT Ateca in the catalogue, an automatic: a new one is taken without a question."""
    await forget_make("SEAT")
    async with db.sessionmaker()() as s:
        s.add(db.Variant(canonical_key=f"seat|ateca|kh7|dsg|{uuid.uuid4().hex[:6]}", make="SEAT", model="Ateca",
                         generation="KH7", variant_name="1.5 TSI 150 CV DSG FR", powertrain="ICE", body_class="SUV",
                         generation_years_from=2016, generation_years_to=None, vehicle_class="compact",
                         engine_cc=1498, power_kw=110, fuel="petrol", transmission="automatic"))  # fmt: skip
        await s.commit()


async def test_words_that_fit_the_confirmed_version_keep_it_and_words_against_it_find_it_again(saver) -> None:
    """§5.3 (3f): "an automatic" about a confirmed automatic keeps it confirmed; "a manual" finds the version
    again: no row fits, nothing is offered and the confirmation is gone."""
    await _automatic_ateca()
    llm = _llm()
    llm.responders["resolver"] = lambda s, u: ATECA_MANUAL
    _said(llm, "compare", add_cars=[{**ATECA, "request_text": "SEAT Ateca"}])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "SEAT Ateca новый")
    await rn.resume(chat, {"choice": "yes"})
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]
    _said(llm, "correction", set_car_context=[{"target_key": "car#1", "constraints": {"gearbox_hint": "automatic"}}])
    await rn.run_turn(chat, "с автоматом")
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]
    _said(llm, "correction", set_car_context=[{"target_key": "car#1", "constraints": {"gearbox_hint": "manual"}}])
    await rn.run_turn(chat, "нет, с механикой")
    core, legacy = (await _cars(rn, chat))[0]
    assert core != "confirmed" and legacy != "CONFIRMED", (core, legacy)


async def test_a_year_against_the_confirmed_version_finds_it_again(saver) -> None:
    """§5.4 (3f, the year in `CarIdentity`): a confirmed 2019 Leaf said to be a 2016 one is found again."""
    await _leaf()
    llm = _llm()
    _said(llm, "compare", add_cars=[LEAF])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "б/у Nissan Leaf 2019")
    await rn.resume(chat, {"choice": "yes"})
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]
    _said(llm, "correction", set_car_context=[{"target_key": "car#1", "year": 2016}])
    await rn.run_turn(chat, "ой, он 2016 года")
    core, legacy = (await _cars(rn, chat))[0]
    assert core != "confirmed" and legacy != "CONFIRMED", (core, legacy)
    _, data, _ = await rn.ports.cases.latest(chat)
    assert data["case_v2"]["cars"][0]["named"]["year"] == 2016


async def test_a_version_chip_on_the_intake_card_is_proposed_there(saver) -> None:
    """§5.5 (3b `version`): the person taps another version on the card: it is proposed (stated), shown on the
    card again, and its yes confirms that version."""
    await _seed_ateca()
    llm = _llm()
    _said(llm, "compare", add_cars=[ATECA])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "SEAT Ateca 1.0 новый")
    w = await rn.resume(chat, {"choice": "edit_field", "car_key": "car#1", "field": "engine",
                                "value": "SEAT Ateca KH7 1.5 TSI 150 CV DSG FR"})  # fmt: skip
    assert w.confirm is not None and w.confirm["kind"] == "intake", (w.status, w.reply_text)
    _, data, _ = await rn.ports.cases.latest(chat)
    car = data["case_v2"]["cars"][0]
    assert "1.5" in car["version"]["variant"]["label"], car
    await rn.resume(chat, {"choice": "yes"})
    assert await _cars(rn, chat) == [("confirmed", "CONFIRMED")]


async def test_another_car_in_place_of_the_first_never_gets_its_version(saver) -> None:
    """§5.10 (3g): the Ateca replaced by a Leaf: the Leaf's own version is proposed, the Ateca's find never shows."""
    await _seed_ateca()
    await _leaf()
    llm = _llm()
    _said(llm, "compare", add_cars=[ATECA])
    rn = _runner(saver, llm)
    chat = str(uuid.uuid4())
    await rn.run_turn(chat, "SEAT Ateca 1.0 новый")
    await rn.resume(chat, {"choice": "yes"})
    _said(llm, "correction", replace_cars=[{**LEAF, "target_key": "car#1"}])
    await rn.run_turn(chat, "нет, давай вместо неё б/у Leaf 2019")
    _, data, _ = await rn.ports.cases.latest(chat)
    car = data["case_v2"]["cars"][0]
    assert car["make"] == "Nissan" and "Leaf" in car["version"]["variant"]["label"], car
    assert await _cars(rn, chat) == [("proposed", "PROPOSED")]
