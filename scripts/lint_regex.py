#!/usr/bin/env python3
"""Regex linter of the extractor packages (spec 018 T313, ADR-046): no nested quantifier without an anchor.

A repeated group whose body holds another repeat can backtrack catastrophically ("(a+)+", "(\\d+)*"): one string splits
into the iterations in exponentially many ways. Such a group is allowed only when its body has an *anchor*: a
mandatory element (at least once per iteration) whose characters no other element of the body can match, so every
iteration is delimited ("(?:[.,]\\d+)*"; "(?:\\s+\\w+)*", as `\\s` and `\\w` never match the same character). An anchor
that itself repeats needs another mandatory element after it ("(\\w+\\s?)+" is a finding).

Characters are compared on a probe alphabet (ASCII, Latin-1, Cyrillic, spaces, typographic punctuation): an element
"may match" a probe when its node says so. An element the linter cannot read (a backreference, a lookaround inside the
repeat, a nested group) counts as matching everything, so the check errs on the side of a finding.

Usage (from backend/): uv run python ../scripts/lint_regex.py   — exits 1 and lists the findings when any.
Linted: every module-level compiled pattern of the modules under `PACKAGES`.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
import sys
from collections.abc import Iterator
from re import _constants as C  # noqa: N812 - the parser's opcode names
from re import _parser as P  # noqa: N812

PACKAGES = ["automind.shared.extract", "automind.conversation.domain.extractors", "automind.vehicle_identity.domain"]

PROBES = (
    [chr(c) for c in range(0x20, 0x7F)]
    + [chr(c) for c in range(0xA0, 0x180)]
    + [chr(c) for c in range(0x400, 0x460)]
    + list("\t\n\r  –—’«»…€")
)
_REPEATS = (C.MAX_REPEAT, C.MIN_REPEAT, C.POSSESSIVE_REPEAT)
_CATEGORY = {
    C.CATEGORY_DIGIT: re.compile(r"\d"),
    C.CATEGORY_NOT_DIGIT: re.compile(r"\D"),
    C.CATEGORY_SPACE: re.compile(r"\s"),
    C.CATEGORY_NOT_SPACE: re.compile(r"\S"),
    C.CATEGORY_WORD: re.compile(r"\w"),
    C.CATEGORY_NOT_WORD: re.compile(r"\W"),
}


def problems(pattern: str | re.Pattern[str]) -> list[str]:
    """The nested quantifiers without an anchor in `pattern` (empty: none)."""
    source = pattern.pattern if isinstance(pattern, re.Pattern) else pattern
    flags = pattern.flags if isinstance(pattern, re.Pattern) else 0
    parsed = P.parse(source, flags)
    ignore_case = bool(parsed.state.flags & re.I)  # inline "(?i)" included
    return [f"{source!r}: {finding}" for finding in _walk(parsed, ignore_case)]


def _walk(items: P.SubPattern | list[tuple[object, object]], ignore_case: bool) -> Iterator[str]:
    for op, av in items:
        if op in _REPEATS:
            _low, high, body = av
            if high != 1 and _has_repeat(body) and not _anchored(list(body), ignore_case):
                yield f"repeated group {_show(body)} holds a repeat and has no anchor"
            yield from _walk(body, ignore_case)
        elif op is C.SUBPATTERN:
            yield from _walk(av[-1], ignore_case)
        elif op is C.BRANCH:
            for branch in av[1]:
                yield from _walk(branch, ignore_case)
        elif op in (C.ASSERT, C.ASSERT_NOT):
            yield from _walk(av[1], ignore_case)


def _has_repeat(items: P.SubPattern | list[tuple[object, object]]) -> bool:
    for op, av in items:
        if op in _REPEATS and av[1] != 1:
            return True
        if op in _REPEATS and _has_repeat(av[2]):
            return True
        if op is C.SUBPATTERN and _has_repeat(av[-1]):
            return True
        if op is C.BRANCH and any(_has_repeat(b) for b in av[1]):
            return True
    return False


def _anchored(body: list[tuple[object, object]], ignore_case: bool) -> bool:
    """True when some mandatory element of `body` matches characters no other element matches."""
    if len(body) == 1 and body[0][0] is C.SUBPATTERN:
        return _anchored(list(body[0][1][-1]), ignore_case)
    sets = [_chars(item, ignore_case) for item in body]
    for i, item in enumerate(body):
        if not _mandatory(item) or not sets[i]:
            continue
        others = set().union(*(s for j, s in enumerate(sets) if j != i))
        if sets[i] & others:
            continue
        # an anchor that repeats itself ("a+" in "(a+)+") runs into the next iteration's: only another mandatory
        # element (which cannot match its characters) closes the iteration
        if not _repeats(item) or any(_mandatory(b) and sets[j] for j, b in enumerate(body) if j != i):
            return True
    return False


def _repeats(item: tuple[object, object]) -> bool:
    op, av = item
    return op in _REPEATS and av[1] != 1


def _mandatory(item: tuple[object, object]) -> bool:
    op, av = item
    if op in _REPEATS:
        return av[0] >= 1
    return op in (C.LITERAL, C.NOT_LITERAL, C.IN, C.ANY)


def _chars(item: tuple[object, object], ignore_case: bool) -> set[str]:
    """The probes `item` may match (all of them when it cannot be read)."""
    op, av = item
    if op in _REPEATS:
        return set().union(*(_chars(sub, ignore_case) for sub in av[2]))
    if op in (C.AT, C.ASSERT, C.ASSERT_NOT):
        return set()  # zero-width
    if op not in (C.LITERAL, C.NOT_LITERAL, C.IN, C.ANY):
        return set(PROBES)
    return {ch for ch in PROBES if _matches(op, av, ch, ignore_case)}


def _matches(op: object, av: object, ch: str, ignore_case: bool) -> bool:
    if op is C.ANY:
        return ch != "\n"
    variants = {v for v in (ch, ch.lower(), ch.upper()) if len(v) == 1} if ignore_case else {ch}
    if op is C.LITERAL:
        return any(ord(v) == av for v in variants)
    if op is C.NOT_LITERAL:
        return all(ord(v) != av for v in variants)
    return any(_in(av, v) for v in variants)


def _in(items: list[tuple[object, object]], ch: str) -> bool:
    negate = bool(items) and items[0][0] is C.NEGATE
    hit = False
    for op, av in items[1:] if negate else items:
        if op is C.LITERAL:
            hit = hit or ord(ch) == av
        elif op is C.RANGE:
            hit = hit or av[0] <= ord(ch) <= av[1]
        elif op is C.CATEGORY:
            category = _CATEGORY.get(av)
            hit = hit or category is None or bool(category.match(ch))
        else:  # an opcode the linter does not read (RANGE_UNI_IGNORE …): assume it matches
            hit = True
    return hit != negate


def _show(body: P.SubPattern) -> str:
    return " ".join(str(op).lower() for op, _ in body)


def module_patterns(package: str) -> Iterator[tuple[str, re.Pattern[str]]]:
    """(module.name, pattern) of every module-level compiled pattern under `package` (none when it does not exist)."""
    try:
        root = importlib.import_module(package)
    except ModuleNotFoundError:
        return
    names = [package]
    if hasattr(root, "__path__"):
        names += [m.name for m in pkgutil.walk_packages(root.__path__, f"{package}.")]
    for name in names:
        module = importlib.import_module(name)
        for attr, value in vars(module).items():
            if isinstance(value, re.Pattern) and isinstance(value.pattern, str):
                yield f"{name}.{attr}", value


def main() -> int:
    findings = [f"{where}: {p}" for pkg in PACKAGES for where, pat in module_patterns(pkg) for p in problems(pat)]
    for line in findings:
        print(line)
    print(f"regex lint: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
