"""The turn board: the typed pipeline one turn runs on (spec B1-B8).

A board is a frozen pydantic model whose fields are *sections* (one typed value each). A node is an async function
whose parameters name the sections it reads (by field name and type) and the dependencies it needs (by type), and
whose return value is the one section it writes (named in `@node`). `Pipeline` binds nodes to a board class: it
checks every contract once, then runs nodes, injecting sections and dependencies and validating what they return.
A violation raises `ContractError`, in every environment (fail-closed)."""

from automind.core.board.base import BoardBase
from automind.core.board.node import Node, node
from automind.core.board.pipeline import Pipeline
from automind.core.board.sections import Card, CardLine, CardOption, NoCard, TurnInput, UserAnswer
from automind.core.board.wait import AnswerWait, open_card

__all__ = [
    "AnswerWait",
    "BoardBase",
    "Card",
    "CardLine",
    "CardOption",
    "NoCard",
    "Node",
    "Pipeline",
    "TurnInput",
    "UserAnswer",
    "node",
    "open_card",
]
