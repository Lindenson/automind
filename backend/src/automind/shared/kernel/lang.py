"""The languages the hub speaks (spec 018 T312), instead of `Optional[str]` in every signature."""

from __future__ import annotations

from enum import StrEnum


class Lang(StrEnum):
    """A reply language."""

    RU = "ru"
    EN = "en"
    ES = "es"

    @classmethod
    def from_code(cls, code: str | None) -> Lang | None:
        """The language of a code ("ru", "ES", "en-GB", "es_ES"), or None when the hub does not speak it."""
        if not code:
            return None
        head = code.strip().replace("_", "-").split("-", 1)[0].lower()
        return next((lang for lang in cls if lang.value == head), None)
