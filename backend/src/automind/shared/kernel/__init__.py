"""Shared kernel · automind.shared.kernel (spec 018 T312, ADR-043): value objects every context speaks.

Owns:
- `ids` — typed ids (`CarKey`, `VariantId`, `FactId`, `ClaimId`, `SourceId`, `ChatId`, `TurnId`, `MessageId`,
  `DecisionId`).
- `money` — `Money` (Decimal, currency), never a float.
- `lang` — `Lang` (ru / en / es).
- `interval` — `Interval(low, mid, high)`.
- `known` — `Known[T] | Unknown(reason)` instead of None.
- `uncertainty` — `ExtractionConfidence`, `EvidenceQuality`, `ValueSpread`, `DecisionUncertainty` (never mixed).
- `citation` — `EvidenceCitation`: a verbatim quote of a message.
- `outcome` — `LimitReached`, `InsufficientData`: expected outcomes shared by the contexts.
- `option_id` — `OptionId`: what a tapped chip means, with the parser of today's chip ids.
Depends on: the standard library only (contract `shared-kernel-pure`).
Must not depend on: any other package of automind, any third-party library.
Public API: the modules above (callers import from them).
"""

__all__ = ["citation", "ids", "interval", "known", "lang", "money", "option_id", "outcome", "uncertainty"]
