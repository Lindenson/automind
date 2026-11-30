# ADR-046: Extractors are code with a contract; no external parsers for now

- **Status:** Accepted
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` (T310; source `source-spec.md` ADR-14, §8)

## Context

Reading known formats in a message is done today by text helpers. Examples:
- amounts;
- distances;
- a car's condition;
- energy figures;
- car mentions;
- engine specs;
- yes / no.

These helpers have no negation, word-boundary or locale handling. The golden files of T301
(`backend/tests/golden/text_helpers/`) pin their defects as strict xfails (B5, B7, B8, B15, N3–N5). F1 replaces
them with nine extractors (source §8): `YesNo`, `Amount`, `Distance`, `Condition`, `EnergyFigure`, `CarMentions`,
`ReplacesOwnCar`, `Region`, `EngineSpec`.

Two questions are open:
1. Should parsing be declarative, as regexes and grammars in the rule files (one v1 review asked for this)?
2. Should we adopt an off-the-shelf parser? The source names Duckling, `price-parser` and `dateparser`.

## Options considered

### Where parsing lives

1. **In the rule DSL** (patterns in YAML). Rejected: regexes and grammars in YAML lose debugging, types and mutation
   testing. They would also mix reading text with deciding, against ADR-033's "no rule reads raw text".
2. **Code behind one `Extractor` contract, with golden sets.** Chosen.

### External parsers, measured on our golden set (2026-11-30)

The candidates ran against `amounts_in.yaml` (17 cases) and `parse_distance.yaml` (10 cases), plus the source §8
examples. The script and its output are in the session scratchpad (`extract-eval/run_eval.py`); it is not kept in
the repo.

| Candidate | Amounts | What failed |
|---|---|---|
| today's `amounts_in` | 11 / 17 | B5 (years, engine figures, mileage read as amounts; decimal after thousands lost), N4 (range "25-30 тыс") |
| `price-parser` 0.5.1 | 6 / 17 | ignores multipliers ("30к", "30 тыс", "1,5 млн", "25k", "25 mil" → 30, 1.5, 25); "Golf 7 2015" → 72015; "пробег 80 000 км" → 80000; one value per text, so no ranges |
| Duckling (`rasa/duckling`, HTTP) | 8 / 17 | right on the negatives; but in `ru_RU`: "25 000 €" → 0, "бюджет 25.000" → nothing; no "тыс", "к", "тыщ", "млн", "mil", "k"; "25-30 тыс" → 25, 30 |

Duckling on distances:
- "20 000 км в год" → 0 km, and "1-2 тыс км в месяц" → no distance (`ru_RU`);
- it reads a distance and a duration separately, never a yearly rate;
- the period, the range and the "mileage is not a yearly distance" rule are ours either way.

`dateparser` (1.5.1) has no use in the extractor catalogue: no extractor reads dates. The guard's date tokens are skipped
by pattern (T304), and the guard is deleted at F4b.

## Decision

1. **Every extractor is code** in its owning context (`conversation/domain/extractors/`, `EngineSpec` in
   `vehicle_identity`) behind the `shared/extract` contract:

   ```python
   @dataclass(frozen=True)
   class Span(Generic[T]):
       value: T
       start: int
       end: int
       text: str
       extraction: ExtractionConfidence   # EXACT (canonical format) / PARSED (normalised)
       negated: bool

   class Extractor(Protocol[T]):
       name: ClassVar[str]
       version: ClassVar[int]
       def extract(self, text: str, lang: Lang) -> list[Span[T]]: ...
   ```

2. **Rules for extractors:**
   - One task per module. An extractor knows nothing about the case and decides nothing.
   - The language is a required argument. Lexicons are in `locales/<lang>.yaml`.
   - Regexes only for lexical formats (numbers, units, engine codes), never for meaning. Word and digit boundaries
     come from `shared/extract/numbers.py`.
   - Negation uses one shared `NegationScope` within a clause.
   - Nothing recognised → an empty list, never a guess. Guessing belongs to `understand`, and its candidates go
     through the reading rules.
3. **No external parser is adopted in F1.** On our golden set, both measured candidates are below today's helpers.
   Both miss what our users write most: multipliers, ranges, Russian thousands separators. We would wrap them in as
   much code as we would write anyway. Duckling would also add a Haskell service and an HTTP call per message.

   A candidate can be reconsidered later only behind the same `Extractor` contract, and only if it passes that
   extractor's full golden set.

## Consequences

- We own the parsing code, the lexicons and their tests. Their size is bounded by the format list of source §8,
  not by open-ended language.
- Each extractor ships with:
  - ≥ 50 golden cases per language (ru / en / es), negations included;
  - mutation score ≥ 80 %;
  - a regex lint: no nested quantifiers without anchors;
  - a 10 000-character performance test: ≤ 5 ms per extractor (T313).
- A change to an extractor bumps its `version` and passes its golden and mutation sets before merge. `version` goes
  into the Decision Trace, so a replay shows which reader produced a value.
- The old helpers become wrappers over the extractors (T315) and are then deleted with their callers moved (T316).

## How we verify

| Claim | Check | When |
|---|---|---|
| Extractors beat today's helpers | every T301 xfail of B5, B7, B8, B15, N3–N5 turns into a passing case | T315 |
| Coverage of the language | ≥ 50 golden cases per extractor per language; `YesNo` ≥ 98 % right, the rest `UNKNOWN` | F1 acceptance |
| Tests catch real mistakes | mutation score ≥ 80 % (`scripts/mutation.sh`, ADR-044) | nightly from T313 |
| No catastrophic regexes | regex linter in `scripts/check.sh`; 10 k-char test ≤ 5 ms | T313 |

This ADR is wrong if live misreadings of known formats keep arriving after F1, that is, if the nightly
understanding eval and `turn_understanding` show misses in amounts, distances or yes/no that the golden sets did not
contain. Then the golden sets are too narrow, or an external parser deserves another look against the grown set.
