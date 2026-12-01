"""The shared kernel: identifiers and the error families every layer may raise or catch. Knows nothing about cars."""

from automind.core.kernel.errors import ContractError, DomainError, InvalidTransition, InvariantViolated, RuleError
from automind.core.kernel.ids import CarKey, CaseId, QuestionId, VariantId

__all__ = [
    "CarKey",
    "CaseId",
    "ContractError",
    "DomainError",
    "InvalidTransition",
    "InvariantViolated",
    "QuestionId",
    "RuleError",
    "VariantId",
]
