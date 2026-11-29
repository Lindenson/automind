"""Persona reporters: which prompt writes the report for a persona (constitution VIII; R10).

The analysts get no tools: they write from the computed facts only (`report_writer.explain`)."""

from __future__ import annotations

PROMPT = {"EXPERT": "reporter_expert", "PERFORMANCE": "reporter_performance", "BUYER": "reporter_buyer",
          "UNKNOWN": "reporter_balanced"}  # fmt: skip


def prompt_name(role: str, persona: str) -> str:
    """The prompt of `role`: a reporter's by persona (balanced when unknown), any other role's by its name."""
    return PROMPT.get(persona, "reporter_balanced") if role == "reporter" else role
