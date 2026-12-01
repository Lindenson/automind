"""Identifiers: distinct types for distinct ids, so a car key is never passed where a variant id is expected."""

from typing import NewType

CaseId = NewType("CaseId", str)
CarKey = NewType("CarKey", str)
VariantId = NewType("VariantId", str)
QuestionId = NewType("QuestionId", str)
