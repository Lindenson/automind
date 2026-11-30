"""The texts the hub shows the person, by key, in the conversation language (spec 018 T314; `catalog`)."""

from __future__ import annotations

from automind.shared.kernel.lang import Lang
from automind.shared.messages.catalog import FALLBACK, Catalog, MessageError, catalogs

__all__ = ["Catalog", "MessageError", "has", "say"]


def say(key: str, lang: Lang | str | None, **params: object) -> str:
    """The message `key` in `lang` (a language the hub does not speak → English) with `params` filled in. Without
    `params` the text is returned as written, its `{name}` placeholders kept (a template handed on to be filled
    later). A missing parameter or an unknown key is an error, never a silent English text."""
    text = catalogs()[_lang(lang)].text(key)
    return text.format(**params) if params else text


def has(key: str) -> bool:
    """Whether the catalogs hold `key` (every language holds the same keys)."""
    return key in catalogs()[FALLBACK].entries


def _lang(lang: Lang | str | None) -> Lang:
    if isinstance(lang, Lang):
        return lang
    return Lang.from_code(lang) or FALLBACK
