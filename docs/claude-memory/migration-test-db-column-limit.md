---
name: migration-test-db-column-limit
description: "test_migrations failing with \"tables can have at most 1600 columns\" = the automind_mig test DB is worn out, not a code bug"
metadata:
  node_type: memory
  type: project
  originSessionId: 1e03954d-cd77-42eb-99a8-b951c139197d
  modified: 2026-12-04T10:15:06.157Z
---

`tests/integration/test_migrations.py` roundtrips migrations on the local test DB `automind_mig`; Postgres counts
dropped columns toward its 1600-column limit, so after many roundtrips `alembic upgrade head` fails on `evidence`
with "tables can have at most 1600 columns". Seen 2026-12-04.

**Why:** dropped columns are never reclaimed in place; the DB is a throwaway fixture that `scripts/check.sh` creates
when missing.

**How to apply:** when those tests fail that way, recreate it (env from `.env.docker` first):
`docker compose exec -T postgres dropdb -U automind automind_mig && docker compose exec -T postgres createdb -U automind automind_mig`.
Never touch the `automind` (stand) database. Related: [[preprod-follows-main]].
