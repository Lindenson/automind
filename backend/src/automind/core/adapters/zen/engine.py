"""`DecisionEngine` on GoRules ZEN (`zen-engine`): JDM tables evaluated in-process, fail-closed.

Facts go in as the JSON of their pydantic model; the result is validated into the table's output type. No rule
matched, an output that does not fit, or a table that does not load raises `RuleError`; nothing is guessed."""

from __future__ import annotations

import hashlib
from typing import Any

import zen
from pydantic import BaseModel, ValidationError

from automind.core.kernel import RuleError
from automind.core.ports.decisions import Decided, DecisionTable, RuleTrace


class ZenDecisionEngine:
    """Loads each table once (by name) and evaluates it with the rule trace on."""

    def __init__(self) -> None:
        self._engine = zen.ZenEngine()
        self._loaded: dict[str, tuple[Any, str]] = {}

    def decide[In: BaseModel, Out: BaseModel](self, table: DecisionTable[In, Out], facts: In) -> Decided[Out]:
        decision, table_hash = self._load(table)
        try:
            answer = decision.evaluate(facts.model_dump(mode="json"), {"trace": True})
        except Exception as e:  # noqa: BLE001 - a ZEN evaluation error of any kind is a RuleError (fail-closed)
            raise RuleError(table.name, f"evaluation failed: {e}") from e
        result = answer.get("result") or {}
        if not result:
            raise RuleError(table.name, f"no rule matched {facts.model_dump(mode='json')}")
        try:
            value = table.output.model_validate(result)
        except ValidationError as e:
            raise RuleError(table.name, f"output {result} does not fit {table.output.__name__}: {e}") from e
        return Decided(value, RuleTrace(table=table.name, table_hash=table_hash, rule=_matched_rule(answer)))

    def _load(self, table: DecisionTable[Any, Any]) -> tuple[Any, str]:
        if table.name not in self._loaded:
            text = table.jdm()
            try:
                decision = self._engine.create_decision(text)
            except Exception as e:  # noqa: BLE001 - a table that does not load must stop the turn
                raise RuleError(table.name, f"cannot load: {e}") from e
            self._loaded[table.name] = (decision, hashlib.sha256(text.encode()).hexdigest()[:12])
        return self._loaded[table.name]


def _matched_rule(answer: dict[str, Any]) -> str:
    """The id of the decision-table row that decided (the ZEN trace), or "?" when the trace has none."""
    for step in (answer.get("trace") or {}).values():
        rule = ((step or {}).get("traceData") or {}).get("rule") if isinstance(step, dict) else None
        if isinstance(rule, dict) and "_id" in rule:
            return str(rule["_id"])
    return "?"
