#!/usr/bin/env bash
# Spec 018 ADR-044 §3: the nightly mutation run of the new domain packages (mutmut; packages and tests in
# backend/pyproject.toml [tool.mutmut]). Not in check.sh: the score is a phase acceptance number (≥ 80 % per package).
#
# Free (no model calls), ≈ 15 s for shared/{kernel,extract} on 8 workers. Hypothesis runs its `nightly` profile.
# Writes, under eval-runs/mutation/ (gitignored): <date>.json (per package and every surviving mutant) and
# latest.json (the summary). A survivor is killed by a new test or marked `# pragma: no mutate` with a reason; the
# marks are counted in the report.
#
# Cron (host, owner's machine): 0 4 * * * <repo>/scripts/mutation.sh >> <repo>/eval-runs/mutation/cron.log 2>&1
# Usage: scripts/mutation.sh [--workers N]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/eval-runs/mutation"
WORKERS=8
[[ "${1:-}" == "--workers" ]] && WORKERS="$2"
mkdir -p "$OUT"
exec 9>"$OUT/.lock"
flock -n 9 || { echo "$(date -Is) another mutation run is going"; exit 0; }
UV="${UV:-$HOME/.local/bin/uv}"
DAY="$(date +%F)"
cd "$ROOT/backend"
echo "$(date -Is) mutation start"
rm -rf mutants  # a full run every night: the incremental cache would hide a test change
# the copy under backend/mutants/ cannot find backend/config by its own path
CONFIG_DIR="$ROOT/backend/config" HYPOTHESIS_PROFILE=nightly \
  "$UV" run mutmut run --max-children "$WORKERS" > "$OUT/$DAY.log" 2>&1 || {
  echo "$(date -Is) mutmut failed, see $OUT/$DAY.log"; exit 1; }
"$UV" run mutmut results --all true 2>/dev/null | "$UV" run python "$ROOT/scripts/mutation_report.py" \
  --sources src/automind --out "$OUT/$DAY.json" --summary "$OUT/latest.json.tmp"
mv "$OUT/latest.json.tmp" "$OUT/latest.json"
echo "$(date -Is) mutation done: $(head -c 400 "$OUT/latest.json" | tr -d '\n')"
