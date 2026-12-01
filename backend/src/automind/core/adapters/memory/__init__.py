"""In-memory adapters: the reference implementations of the ports, used by tests and local runs."""

from automind.core.adapters.memory.cases import InMemoryCases
from automind.core.adapters.memory.catalogue import StaticCatalogue

__all__ = ["InMemoryCases", "StaticCatalogue"]
