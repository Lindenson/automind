"""The business-rule engine as a port: a typed decision table in, a typed decision out (spec R1-R6).

A `DecisionTable` names a JDM file of a feature and the pydantic types of its input and output. The engine evaluates
the table on the input and returns the output with the trace of the rule that decided. It never returns a partial or
a default answer: no matching rule, or an output that does not fit the type, raises `RuleError` (fail-closed)."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from typing import Protocol, TypeVar

from pydantic import BaseModel, ConfigDict

In = TypeVar("In", bound=BaseModel)
Out = TypeVar("Out", bound=BaseModel)


@dataclass(frozen=True)
class DecisionTable[I: BaseModel, O: BaseModel]:
    """One decision table: `package` + `resource` locate its JDM file; `input` and `output` are its contract."""

    name: str
    package: str
    resource: str
    input: type[I]
    output: type[O]

    def jdm(self) -> str:
        """The table's JDM document as text."""
        return files(self.package).joinpath(self.resource).read_text(encoding="utf-8")


class RuleTrace(BaseModel):
    """Which rule decided: the table, the content hash of its JDM (its version), and the matched rule's id."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    table: str
    table_hash: str
    rule: str


@dataclass(frozen=True)
class Decided[O: BaseModel]:
    value: O
    trace: RuleTrace


class DecisionEngine(Protocol):
    def decide(self, table: DecisionTable[In, Out], facts: In) -> Decided[Out]:
        """The table's decision on `facts`. Raises RuleError when no rule matches or the output does not fit."""
        ...
