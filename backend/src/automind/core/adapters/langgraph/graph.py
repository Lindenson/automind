"""Pipeline nodes as LangGraph nodes. The board class is the graph's state schema; each node returns the one section
it wrote (LangGraph merges it), so the checkpoint holds exactly the board."""

from __future__ import annotations

import inspect
from collections.abc import Iterable
from typing import Protocol

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.types import interrupt
from pydantic import BaseModel

from automind.core.board import BoardBase, Card, Pipeline, UserAnswer


class GraphNode[B: BoardBase](Protocol):
    """What LangGraph calls: the state in, the update of the one section the node wrote out."""

    async def __call__(self, state: B) -> dict[str, object]: ...


def graph_node[B: BoardBase](pipeline: Pipeline, name: str, board: type[B]) -> GraphNode[B]:
    """The LangGraph callable of node `name`: runs it through the pipeline (contracts checked) on the state."""
    if pipeline.board is not board:
        raise TypeError(f"the pipeline is bound to {pipeline.board.__name__}, the graph state is {board.__name__}")
    section = pipeline.bound(name).writes

    async def run(state: B) -> dict[str, object]:
        board = await pipeline.run(name, state)
        return {section: getattr(board, section)}

    return run


class LangGraphWait:
    """`AnswerWait` as a LangGraph interrupt: the card goes to the client, the resume value is the answer."""

    def ask(self, card: Card) -> UserAnswer:
        resumed = interrupt(card.model_dump(mode="json"))
        return UserAnswer.model_validate({**dict(resumed), "question": card.question})


def board_serde(board: type[BoardBase]) -> JsonPlusSerializer:
    """A checkpoint serializer that restores exactly the section types of `board` (and nothing else)."""
    return JsonPlusSerializer(allowed_msgpack_modules=sorted(set(_section_classes(board))))


def _section_classes(board: type[BoardBase]) -> Iterable[tuple[str, str]]:
    seen: set[type[BaseModel]] = set()
    todo: list[type[BaseModel]] = [board]
    while todo:
        cls = todo.pop()
        if cls in seen:
            continue
        seen.add(cls)
        yield cls.__module__, cls.__qualname__
        for field in cls.model_fields.values():
            todo.extend(t for t in _models_in(field.annotation))


def _models_in(tp: object) -> list[type[BaseModel]]:
    if inspect.isclass(tp) and issubclass(tp, BaseModel):
        return [tp]
    return [m for arg in getattr(tp, "__args__", ()) for m in _models_in(arg)]
