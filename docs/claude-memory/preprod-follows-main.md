---
name: preprod-follows-main
description: owner 2026-11-08 — the docker stack is pre-prod running main (LAN 192.168.1.142:8090); redeploy after every merged step
metadata:
  type: project
---
Since 2026-11-08 the local `automind` stack is pre-production, not production: it runs `main` (the current refactoring
state), reachable on the LAN at http://192.168.1.142:8090 (`AUTOMIND_BIND=0.0.0.0`). The owner tests it in parallel and
collects bugs. The old "no deploy before the baseline closes / deploy only at S9, S12, S15" policy is void.

**Why:** owner: "this is not prod but pre-prod… live on the new version reflecting the current code; I will work with it
in parallel and accumulate bugs".

**How to apply:** after each merged refactoring PR run `scripts/deploy.sh up --monitoring`, then a short live replay
(see [[show-live-result-first]]); backup before anything touching data. The pre-autonomy baseline is cut at 2026-11-08
19:05 UTC (old code before, 012 after).
