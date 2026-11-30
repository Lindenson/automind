"""The message catalogs of `automind/locales/<lang>.yaml` (spec 018 T314): the committed files agree (every key in
every language, the same parameters), malformed ones are refused, and `say` fills, falls back and fails loudly."""

from __future__ import annotations

import re

import pytest

from automind.shared.kernel.lang import Lang
from automind.shared.messages import has, say
from automind.shared.messages.catalog import Catalog, MessageError, catalogs, disagreements, parameters, parse_catalog

RU, EN, ES = Lang.RU, Lang.EN, Lang.ES


def test_the_committed_catalogs_agree() -> None:
    read = catalogs()  # raises MessageError listing every disagreement
    assert set(read) == set(Lang)
    assert disagreements(read) == []
    assert len(read[EN].entries) > 250


def test_no_message_is_left_in_english_in_another_language_by_accident() -> None:
    """A text equal in all three languages is a name or a symbol ("Euro NCAP", "{before} → {after}"), never a
    sentence: a long equal text (its parameters aside) means a translation was forgotten."""
    read = catalogs()
    same = [k for k, en in read[EN].entries.items() if read[RU].entries[k] == en == read[ES].entries[k]]
    assert all(len(re.sub(r"\{\w+\}", "", read[EN].entries[k])) <= 20 for k in same), same


@pytest.mark.parametrize(
    ("document", "problem"),
    [
        ({"lexicon": {}}, "no `messages`"),
        ({"messages": {"Chat.x": "a"}}, "not a group"),
        ({"messages": {"chat": "a"}}, "not a group"),
        ({"messages": {"chat.x": ""}}, "non-empty"),
        ({"messages": {"chat.x": ["a"]}}, "non-empty"),
        ({"messages": {"chat.x": "€{eur:.2f}"}}, "plain named"),
        ({"messages": {"chat.x": "{} cars"}}, "plain named"),
        ({"messages": {"chat.x": "{car!r}"}}, "plain named"),
        ({"messages": {"chat.x": "{car"}}, "malformed"),
    ],
)
def test_a_malformed_catalog_is_refused(document: object, problem: str) -> None:
    with pytest.raises(MessageError, match=problem):
        parse_catalog(EN, document)


def test_upper_case_codes_are_allowed_after_the_group() -> None:
    assert parse_catalog(EN, {"messages": {"market.EU": "Europe"}}).text("market.EU") == "Europe"


def test_disagreements_name_missing_keys_and_differing_parameters() -> None:
    en = Catalog(EN, {"chat.a": "{car} wins", "chat.b": "x"})
    ru = Catalog(RU, {"chat.a": "победил {model}"})
    assert disagreements({EN: en, RU: ru}) == [
        "ru: no chat.b",
        "chat.a: parameters differ: en ['car']; ru ['model']",
    ]


def test_parameters_of_a_template() -> None:
    assert parameters("{car} → {after}, {car}") == {"car", "after"}
    assert parameters("{{literal}}") == frozenset()


def test_say_fills_the_parameters_in_the_language() -> None:
    assert say("report.pick", "ru", car="RAV4") == "Для вас: RAV4"
    assert say("report.pick", Lang.ES, car="RAV4") == "Para ti: el RAV4"
    assert say("report.pick", "en-GB", car="RAV4") == "For you: the RAV4"


def test_a_language_the_hub_does_not_speak_reads_english() -> None:
    assert say("chat.stopped", "de") == say("chat.stopped", None) == say("chat.stopped", "en")


def test_without_parameters_the_template_is_handed_on() -> None:
    assert say("chat.remove_car", "en") == "Remove {car}"


def test_an_unknown_key_or_a_missing_parameter_is_an_error() -> None:
    with pytest.raises(MessageError, match="no key"):
        say("chat.no_such_message", "ru")
    with pytest.raises(KeyError):
        say("report.better", "ru", car="RAV4")
    assert has("report.pick") and not has("report.no_such_message")
