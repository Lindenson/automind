"""The three uncertainty measures and the value spread (spec 018 T312, ADR-033), never mixed into one "confidence".

- `ExtractionConfidence`: how exactly a value was read from text (set by the extractor or LLM operation, by code).
- `EvidenceQuality`: how reliable the source is for this claim on this variant (set by the evidence rules).
- `ValueSpread`: the range of plausible values (an `Interval`).
- `DecisionUncertainty`: how stable a verdict is against the unknown and the weights (set by assessment).

Combination: extraction never raises evidence quality; an `INTERPRETED` value caps it at `C` (`evidence_quality`).
Each scale has an explicit rank: enum text is never compared.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from automind.shared.kernel.ids import FactId
from automind.shared.kernel.interval import Interval

ValueSpread = Interval


class ExtractionConfidence(StrEnum):
    """How a value was read: best first."""

    EXACT = "EXACT"  # canonical format, read as written
    PARSED = "PARSED"  # read after normalisation (locale decimals, "25 тыс", units)
    INTERPRETED = "INTERPRETED"  # a value without a verbatim anchor (a model's retelling)

    @property
    def rank(self) -> int:
        """0 is the best."""
        return _EXTRACTION_ORDER.index(self)


class EvidenceQuality(StrEnum):
    """How reliable the evidence is: A (official primary document) … D (anonymous, promotional, wrong variant)."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"

    @property
    def rank(self) -> int:
        """0 is the best."""
        return _QUALITY_ORDER.index(self)

    def at_least(self, threshold: EvidenceQuality) -> bool:
        """This quality is as good as `threshold` or better."""
        return self.rank <= threshold.rank


_EXTRACTION_ORDER = tuple(ExtractionConfidence)
_QUALITY_ORDER = tuple(EvidenceQuality)


def evidence_quality(source: EvidenceQuality, extraction: ExtractionConfidence) -> EvidenceQuality:
    """The quality of one piece of evidence: the source's, capped at C for an interpreted value — never raised."""
    if extraction is ExtractionConfidence.INTERPRETED and source.rank < EvidenceQuality.C.rank:
        return EvidenceQuality.C
    return source


class Robustness(StrEnum):
    """How stable a verdict is: best first."""

    ROBUST = "ROBUST"  # no plausible unknown or weight change flips it
    SENSITIVE = "SENSITIVE"  # named facts or weights can flip it
    UNDECIDED = "UNDECIDED"  # the data do not pick a winner

    @property
    def rank(self) -> int:
        """0 is the best."""
        return _ROBUSTNESS_ORDER.index(self)


_ROBUSTNESS_ORDER = tuple(Robustness)


class InvalidUncertainty(ValueError):
    """A robust verdict names flips, or a sensitive one names none."""


@dataclass(frozen=True, slots=True)
class DecisionUncertainty:
    """The robustness of a verdict and the facts that could flip it."""

    robustness: Robustness
    flipped_by: tuple[FactId, ...] = ()

    def __post_init__(self) -> None:
        if self.robustness is Robustness.ROBUST and self.flipped_by:
            raise InvalidUncertainty("a robust verdict has nothing that flips it")
        if self.robustness is Robustness.SENSITIVE and not self.flipped_by:
            raise InvalidUncertainty("a sensitive verdict names what flips it")
