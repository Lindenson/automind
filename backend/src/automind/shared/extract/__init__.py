"""Extraction kit · automind.shared.extract (spec 018 T313, ADR-046): what every extractor stands on.

Owns:
- `span` — `Span[T]`: a value read from a message with its offsets, text, `ExtractionConfidence` and negation.
- `extractor` — the `Extractor` protocol (`name`, `version`, `extract(text, lang)`) and `contract_problems`.
- `numbers` — number tokens (locale decimals and thousands, digit boundaries).
- `patterns` — `whole_words`: lexicon phrases as one whole-word pattern (word boundaries), cached.
- `lexicon` — the words of `automind/locales/<lang>.yaml` (`lexicon` section), folded matching (`fold`).
- `negation` — `clauses` and `NegationScope`: negated ranges within a clause.
Depends on: `shared.kernel`, the standard library, PyYAML (contract `shared-extract-pure`).
Must not depend on: the old `shared.text` helpers, any context, any framework.
Public API: the modules above (callers import from them). The extractors themselves live in their contexts
(`conversation/domain/extractors/`, `EngineSpec` in `vehicle_identity`).
"""

__all__ = ["extractor", "lexicon", "negation", "numbers", "patterns", "span"]
