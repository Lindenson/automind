"""Spec 018 T313: the locale lexicons load and agree across languages; the negation scope stays within a clause."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from automind.shared.extract.lexicon import Lexicon, LexiconError, fold, key_gaps, lexicon, parse_lexicon
from automind.shared.extract.negation import NegationScope, clauses
from automind.shared.kernel.lang import Lang

RU, EN, ES = Lang.RU, Lang.EN, Lang.ES


# --- lexicon ------------------------------------------------------------------------------------------------------
def test_every_language_has_every_lexicon_key() -> None:
    lexicons = {lang: lexicon(lang) for lang in Lang}
    assert key_gaps(lexicons) == []
    assert {"clause.breaks", "negation.cues", "negation.whole_clause", "negation.not_negating"} <= set(
        lexicons[RU].entries
    )


def test_yaml_booleans_never_sneak_into_a_lexicon() -> None:
    # unquoted `no` is YAML 1.1 false: the loader refuses it, and the files quote it
    assert "no" in lexicon(EN).phrases("negation.cues")
    assert "no" in lexicon(ES).phrases("negation.cues")
    with pytest.raises(LexiconError, match="not a list of non-empty phrases"):
        parse_lexicon(EN, {"lexicon": {"negation.cues": ["not", False]}})


@pytest.mark.parametrize(
    ("document", "message"),
    [
        (None, "no `lexicon` mapping"),
        ({"phrases": {}}, "no `lexicon` mapping"),
        ({"lexicon": {"Bad Key": ["x"]}}, "is not dotted lower-case words"),
        ({"lexicon": {1: ["x"]}}, "is not dotted lower-case words"),
        ({"lexicon": {"a.b": "x"}}, "not a list"),
        ({"lexicon": {"a.b": ["x", " "]}}, "not a list"),
        ({"lexicon": {"a.b": ["Sí", "si"]}}, "repeats a phrase"),
    ],
)
def test_a_malformed_lexicon_is_refused(document: object, message: str) -> None:
    with pytest.raises(LexiconError, match=message):
        parse_lexicon(ES, document)


def test_phrases_are_stored_folded_and_an_unknown_key_is_an_error() -> None:
    lex = parse_lexicon(ES, {"lexicon": {"a.b": ["  Sí   Claro ", "Ёлка"], "c": []}})
    assert lex.lang is ES
    assert lex.phrases("a.b") == ("si claro", "елка")
    assert lex.phrases("c") == ()
    assert lex.find("c", "anything") == ()
    with pytest.raises(LexiconError, match="no key 'x.y'"):
        lex.phrases("x.y")


def test_find_matches_whole_words_ignoring_case_and_accents() -> None:
    lex = parse_lexicon(ES, {"lexicon": {"yes": ["sí claro", "vale"]}})
    text = "¡SÍ  CLARO! valencia, Vale"
    assert [text[s:e] for s, e in lex.find("yes", text)] == ["SÍ  CLARO", "Vale"]


def test_key_gaps_names_the_missing_keys() -> None:
    a = Lexicon(RU, {"x": (), "y": ()})
    b = Lexicon(EN, {"x": ()})
    assert key_gaps({RU: a, EN: b}) == ["en: no y"]


@pytest.mark.parametrize(
    ("text", "folded"),
    [
        ("Ёлка", "елка"),
        ("Sí, MÁS ñ Ü", "si, mas n u"),
        ("don’t", "don't"),
        ("Йогурт", "йогурт"),
        ("İx", "ix"),
        ("ẞ", "ß"),
    ],
)
def test_fold(text: str, folded: str) -> None:
    assert fold(text) == folded


@given(st.text(max_size=100))
def test_fold_keeps_the_length_for_any_text(text: str) -> None:
    assert len(fold(text)) == len(text)


# --- clauses and negation -----------------------------------------------------------------------------------------
def _negated(text: str, lang: Lang) -> list[str]:
    return [text[s:e] for s, e in NegationScope.of(text, lang).ranges]


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        ("нужен новый, не б/у", RU, ["нужен новый", "не б/у"]),
        ("не BMW, а Audi", RU, ["не BMW", "Audi"]),
        ("Расход 6,5 л, а у Kia 8 л", RU, ["Расход 6,5 л", "у Kia 8 л"]),
        ("2.0d или 1.5 TSI. Дальше!", RU, ["2.0d или 1.5 TSI", "Дальше"]),
        ("ok but stop", EN, ["ok", "stop"]),
        ("petrol - not diesel", EN, ["petrol", "not diesel"]),
        ("Golf-7 (2019)\nfine", EN, ["Golf-7", "2019", "fine"]),
        ("sí, pero sin embargo no", ES, ["sí", "no"]),
        ("  ", RU, []),
        ("", RU, []),
    ],
)
def test_clauses_split_at_punctuation_and_contrast_words(text: str, lang: Lang, expected: list[str]) -> None:
    assert [text[s:e] for s, e in clauses(text, lexicon(lang))] == expected


@pytest.mark.parametrize(
    ("text", "lang", "negated"),
    [
        # a cue negates what follows it, to the clause end
        ("нужен новый, не б/у", RU, ["б/у"]),
        ("Tucson 1.6 T-GDI 150 без 48V", RU, ["48V"]),
        ("не BMW, а Audi", RU, ["BMW"]),
        ("хочу Kia но не Rio и не Ceed", RU, ["Rio и не Ceed"]),
        ("I want a new one, not used", EN, ["used"]),
        ("I won’t take a diesel, petrol is fine", EN, ["take a diesel"]),
        ("without the hybrid", EN, ["the hybrid"]),
        ("quiero un coche nuevo, no de segunda mano", ES, ["de segunda mano"]),
        ("sin techo solar", ES, ["techo solar"]),
        # a whole-clause cue negates the words before it too
        ("дизель не нужен, бензин да", RU, ["дизель не нужен"]),
        ("Diesel is not an option. Petrol ok", EN, ["Diesel is not an option"]),
        ("el diésel no me interesa", ES, ["el diésel no me interesa"]),
        ("не нужен дизель", RU, ["не нужен дизель"]),
        ("дизель не нужен, но без люка", RU, ["дизель не нужен", "люка"]),
        ("нет проблем, дизель не нужен", RU, ["дизель не нужен"]),
        ("нет проблем, но не дизель", RU, ["дизель"]),
        ("I don’t want a diesel, petrol is fine", EN, ["I don’t want a diesel"]),
        # a phrase holding a cue that negates nothing
        ("нет проблем продолжай", RU, []),
        ("Без проблем, давай", RU, []),
        ("no problem go on", EN, []),
        ("not only the price", EN, []),
        ("why not go hybrid", EN, []),
        ("почему бы и нет, но не дизель", RU, ["дизель"]),
        ("¿por qué no el híbrido?", ES, []),
        ("sin problema, sigue", ES, []),
        # no cue, or a cue with nothing after it
        ("Расход 6,5 л, а у Kia 8 л", RU, []),
        ("хочу без", RU, []),
        ("небольшой пробег, безопасность", RU, []),
        ("nothing, nowhere, notable", EN, []),
    ],
)
def test_negation_scope(text: str, lang: Lang, negated: list[str]) -> None:
    assert _negated(text, lang) == negated


def test_covers_reads_the_start_of_a_span() -> None:
    text = "нужен новый, не б/у"
    scope = NegationScope.of(text, RU)
    used = text.index("б/у")
    assert scope.covers(used, used + 3)
    assert not scope.covers(text.index("новый"), text.index("новый") + 5)
    assert not scope.covers(used, used)
    assert not scope.covers(len(text), len(text) + 1)


def test_a_custom_lexicon_replaces_the_locale_file() -> None:
    lex = parse_lexicon(
        RU,
        {
            "lexicon": {
                "clause.breaks": [],
                "negation.cues": ["кроме"],
                "negation.whole_clause": [],
                "negation.not_negating": [],
            }
        },
    )
    assert NegationScope.of("всё кроме дизеля", RU, lex).ranges == ((10, 16),)
    assert NegationScope.of("не дизель", RU, lex).ranges == ()


@given(st.text(alphabet="не без not но, .а xyz1", max_size=120), st.sampled_from(list(Lang)))
def test_negated_ranges_are_ordered_disjoint_and_inside_clauses(text: str, lang: Lang) -> None:
    lex = lexicon(lang)
    parts = clauses(text, lex)
    ranges = NegationScope.of(text, lang).ranges
    for i, (start, end) in enumerate(ranges):
        assert start < end
        assert not text[start].isspace() and not text[end - 1].isspace()
        assert any(c_start <= start and end <= c_end for c_start, c_end in parts)
        if i:
            assert ranges[i - 1][1] <= start
    for i, (start, end) in enumerate(parts):
        assert text[start:end].strip() == text[start:end] != ""
        if i:
            assert parts[i - 1][1] <= start
