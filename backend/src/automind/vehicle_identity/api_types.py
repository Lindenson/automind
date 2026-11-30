"""Frozen types of the vehicle_identity context's public API.

A change here is a contract change: the same PR updates every consumer and its contract tests (ADR-043). This module
is the lowest layer of the context: it imports only `automind.shared.kernel` and the stdlib.
"""

__all__: list[str] = []
