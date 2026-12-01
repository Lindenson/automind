"""Board contracts: checked once at binding and on every run; any violation is a ContractError."""

from __future__ import annotations

from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from automind.core.app.board import TurnBoard
from automind.core.board import BoardBase, Card, NoCard, Pipeline, TurnInput, UserAnswer, node
from automind.core.features.version_confirmation.dto import ConfirmVersions
from automind.core.kernel import CarKey, CaseId, ContractError, QuestionId

TURN = TurnInput(chat_id="c", turn_id="t", case_id=CaseId("k"), language="ru")
NO = NoCard(feature="f", reason="r")


class Dep: ...


def bind(*nodes, deps=None):  # type: ignore[no-untyped-def]
    return Pipeline(TurnBoard, nodes, deps or {})


def test_unknown_section_or_dependency_is_refused() -> None:
    @node("n", writes="versions_card")
    async def n(nonsense: TurnInput) -> Card | NoCard:
        return NO

    with pytest.raises(ContractError, match="neither a board section nor a known dependency"):
        bind(n)


def test_a_section_read_with_the_wrong_type_is_refused() -> None:
    @node("n", writes="versions_card")
    async def n(turn: UserAnswer) -> Card | NoCard:
        return NO

    with pytest.raises(ContractError, match="reads 'turn'"):
        bind(n)


def test_return_type_must_be_the_written_section_type() -> None:
    @node("n", writes="versions_card")
    async def n(turn: TurnInput) -> Card:
        raise AssertionError

    with pytest.raises(ContractError, match="returns"):
        bind(n)


def test_one_writer_per_section() -> None:
    @node("a", writes="versions_card")
    async def a(turn: TurnInput) -> Card | NoCard:
        return NO

    @node("b", writes="versions_card")
    async def b(turn: TurnInput) -> Card | NoCard:
        return NO

    with pytest.raises(ContractError, match="already written by 'a'"):
        bind(a, b)


def test_a_node_never_writes_what_it_reads() -> None:
    @node("a", writes="versions_card")
    async def a(versions_card: Card | NoCard) -> Card | NoCard:
        return versions_card

    with pytest.raises(ContractError, match="never in place"):
        bind(a)


def test_dependencies_are_injected_by_type() -> None:
    seen: list[object] = []

    @node("a", writes="versions_card")
    async def a(turn: TurnInput, dep: Dep) -> Card | NoCard:
        seen.append(dep)
        return NO

    dep = Dep()
    p = bind(a, deps={Dep: dep})
    assert p.bound("a").reads == ("turn",)


async def test_a_missing_section_at_run_time_is_refused() -> None:
    @node("a", writes="versions_card")
    async def a(turn: TurnInput, action: ConfirmVersions) -> Card | NoCard:
        return NO

    with pytest.raises(ContractError, match="not on the board yet"):
        await bind(a).run("a", TurnBoard(turn=TURN))


async def test_a_wrong_value_at_run_time_is_refused() -> None:
    @node("a", writes="versions_card")
    async def a(turn: TurnInput) -> Card | NoCard:
        return "not a card"  # type: ignore[return-value]

    with pytest.raises(ContractError, match="returned str"):
        await bind(a).run("a", TurnBoard(turn=TURN))


def test_process_invariant_a_reply_answers_the_open_card() -> None:
    with pytest.raises(ValidationError, match="answers"):
        TurnBoard(turn=TURN, versions_card=NO, versions_reply=UserAnswer(question=QuestionId("q"), button="confirm"))


def test_an_answer_is_a_button_or_words_exactly_one() -> None:
    with pytest.raises(ValidationError):
        UserAnswer(question=QuestionId("q"))
    with pytest.raises(ValidationError):
        UserAnswer(question=QuestionId("q"), button="confirm", text="yes")


def test_sync_or_unannotated_bodies_are_refused() -> None:
    with pytest.raises(ContractError, match="async"):
        node("x", writes="versions_card")(lambda turn: NO)  # type: ignore[arg-type, return-value]
    assert ConfirmVersions(cars=(CarKey("c"),))


class A(BaseModel):
    model_config = ConfigDict(frozen=True)
    kind: Literal["a"] = "a"


class B(BaseModel):
    model_config = ConfigDict(frozen=True)
    kind: Literal["b"] = "b"


class UnionBoard(BoardBase):
    turn: TurnInput
    action: A | B | None = None
    versions_card: Card | NoCard | None = None


async def test_a_node_may_read_one_member_of_a_union_section_checked_at_run_time() -> None:
    @node("only_a", writes="versions_card")
    async def only_a(action: A) -> Card | NoCard:
        return NO

    p = Pipeline(UnionBoard, [only_a], {})
    await p.run("only_a", UnionBoard(turn=TURN, action=A()))
    with pytest.raises(ContractError, match="action"):
        await p.run("only_a", UnionBoard(turn=TURN, action=B()))
