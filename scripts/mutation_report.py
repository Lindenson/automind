#!/usr/bin/env python3
"""The mutation report of scripts/mutation.sh (spec 018 ADR-044 §3): `mutmut results --all true` on stdin → score per
package.

A package is the first three parts of a mutant's module ("automind.shared.extract"). Score = killed / (all − skipped);
a mutant no test reaches ("no tests") counts as a survivor. `equivalent_marks`: the `# pragma: no mutate` marks in the
package's sources, so a score cannot be raised by marks unseen.

Usage: mutmut results --all true | python mutation_report.py --sources src/automind --out day.json --summary latest.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

_LINE = re.compile(r"^\s*(?P<mutant>[\w.ǁ]+?)__mutmut_\d+:\s*(?P<status>[\w ]+?)\s*$")
_MARK = re.compile(r"#\s*pragma:\s*no mutate")
GOAL = 0.80


def package_of(mutant: str) -> str:
    """The package of a mutant: "automind.shared.extract.numbers.x__read" → "automind.shared.extract"."""
    return ".".join(mutant.split(".")[:3])


def parse(lines: list[str]) -> dict[str, Counter[str]]:
    """Status counts per package ("no tests" as `no_tests`)."""
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for line in lines:
        m = _LINE.match(line)
        if m:
            counts[package_of(m["mutant"])][m["status"].replace(" ", "_")] += 1
    return dict(counts)


def survivors(lines: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for line in lines:
        m = _LINE.match(line)
        if m and m["status"] in ("survived", "no tests"):
            out[package_of(m["mutant"])].append(line.strip())
    return dict(out)


def marks(sources: Path, package: str) -> int:
    root = sources.parent.joinpath(*package.split("."))
    files = sorted(root.rglob("*.py")) if root.is_dir() else []
    return sum(len(_MARK.findall(f.read_text(encoding="utf-8"))) for f in files)


def report(lines: list[str], sources: Path) -> dict[str, object]:
    packages = {}
    for package, c in sorted(parse(lines).items()):
        counted = sum(c.values()) - c["skipped"]
        score = c["killed"] / counted if counted else 1.0
        packages[package] = {
            "score": round(score, 4),
            "meets_goal": score >= GOAL,
            "killed": c["killed"],
            "survived": c["survived"],
            "no_tests": c["no_tests"],
            "timeout": c["timeout"],
            "other": counted - c["killed"] - c["survived"] - c["no_tests"] - c["timeout"],
            "equivalent_marks": marks(sources, package),
        }
    return {"finished_at": datetime.now(UTC).isoformat(timespec="seconds"), "goal": GOAL, "packages": packages}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", type=Path, required=True, help="the automind package dir (src/automind)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--summary", type=Path, required=True)
    args = ap.parse_args()
    lines = sys.stdin.read().splitlines()
    summary = report(lines, args.sources)
    args.out.write_text(json.dumps({**summary, "survivors": survivors(lines)}, ensure_ascii=False, indent=2) + "\n")
    args.summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    for package, row in summary["packages"].items():  # type: ignore[union-attr]
        print(
            f"{package}: {row['score']:.1%} ({row['killed']} killed, {row['survived']} survived, "
            f"{row['no_tests']} no tests, {row['equivalent_marks']} marks)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
