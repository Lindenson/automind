#!/usr/bin/env bash
# The core's gate (docs/architecture/SPEC.md section 8, P3): the lock of the reference slice, then the core's own
# format, lint, types, import contracts and tests, each with its protected config from guard/core/ (never the
# backend's pyproject sections). Called by scripts/check.sh (and so by CI and the pre-commit hook). Protected file.
set -euo pipefail
cd "$(dirname "$0")/../backend"
export PATH="$HOME/.local/bin:$PATH"

uv run python ../tools/etalon_lock.py --verify
uv run ruff format --check --config ../guard/core/ruff.toml src/automind/core tests/core
uv run ruff check --config ../guard/core/ruff.toml src/automind/core tests/core
uv run mypy --config-file ../guard/core/mypy.ini
PYTHONPATH=src uv run lint-imports --no-cache --config core.importlinter
uv run pytest -c ../guard/core/pytest.ini --rootdir . tests/core
