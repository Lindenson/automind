"""The lock of the reference slice: a SHA-256 of every protected file (guard/PROTECTED) in guard/etalon.lock.

    python tools/etalon_lock.py --verify   # CI and the test suite: fails when a protected file changed
    python tools/etalon_lock.py --write    # the architecture owner only, in a PR labelled architecture-change

The lock does not stop a change by itself; it makes every change of the reference visible and reviewable: CI fails
until the lock is rewritten, and the lock file is owned by the architecture owner (.github/CODEOWNERS)."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = ROOT / "guard" / "PROTECTED"
LOCK = ROOT / "guard" / "etalon.lock"


def protected() -> list[Path]:
    files: set[Path] = set()
    for line in PATTERNS.read_text().splitlines():
        pattern = line.split("#")[0].strip()
        if pattern:
            matched = [p for p in ROOT.glob(pattern) if p.is_file() and "__pycache__" not in p.parts]
            if not matched:
                raise SystemExit(f"guard/PROTECTED: {pattern!r} matches no file")
            files.update(matched)
    return sorted(files)


def digest() -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in protected()}


def read_lock() -> dict[str, str]:
    entries = (line.split("  ", 1) for line in LOCK.read_text().splitlines() if line and not line.startswith("#"))
    return {path: sha for sha, path in entries}


def differences() -> list[str]:
    now, locked = digest(), read_lock()
    changed = [f"changed: {p}" for p in sorted(now.keys() & locked.keys()) if now[p] != locked[p]]
    added = [f"not in the lock: {p}" for p in sorted(now.keys() - locked.keys())]
    gone = [f"missing: {p}" for p in sorted(locked.keys() - now.keys())]
    return changed + added + gone


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = args.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--write", action="store_true")
    if args.parse_args().write:
        lines = [f"{sha}  {path}" for path, sha in digest().items()]
        LOCK.write_text("# sha256  path — written by tools/etalon_lock.py --write; do not edit by hand\n"
                        + "\n".join(lines) + "\n")
        print(f"locked {len(lines)} files")
        return 0
    problems = differences()
    for p in problems:
        print(p, file=sys.stderr)
    if problems:
        print("\nThe reference slice or its rules changed. Only the architecture owner may change them: "
              "label the PR `architecture-change` and rewrite the lock (spec section 8).", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
