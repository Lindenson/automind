"""The turn board: the typed pipeline one turn runs on (spec B1-B8).

A board is a frozen pydantic model whose fields are *sections* (one typed value each). A node is an async function
whose parameters name the sections it reads (by field name and type) and the dependencies it needs (by type), and
whose return value is the one section it writes (named in `@node`). `Pipeline` binds nodes to a board class: it
checks every contract once, then runs nodes, injecting sections and dependencies and validating what they return.
A violation raises `ContractError`, in every environment (fail-closed).

Features declare their part of the one turn graph as a `Fragment` (spec 019 §3.1); the composition root connects the
fragments by data and `assemble` checks the whole graph (routes total, exits connected, nodes reachable, every read
section written on every path) before any adapter builds it."""

from automind.core.board.assembly import Assembly, Branch, Place, assemble
from automind.core.board.base import BoardBase
from automind.core.board.fragment import Fragment, NodeKind, Opaque, Route
from automind.core.board.node import Node, node
from automind.core.board.pipeline import Pipeline
from automind.core.board.sections import Card, CardLine, CardOption, NoCard, TurnInput, UserAnswer
from automind.core.board.wait import AnswerWait, open_card

__all__ = [
    "AnswerWait",
    "Assembly",
    "BoardBase",
    "Branch",
    "Card",
    "CardLine",
    "CardOption",
    "Fragment",
    "NoCard",
    "Node",
    "NodeKind",
    "Opaque",
    "Pipeline",
    "Place",
    "Route",
    "TurnInput",
    "UserAnswer",
    "assemble",
    "node",
    "open_card",
]
