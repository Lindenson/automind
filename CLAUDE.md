# Claude Code in this repository

@AGENTS.md

Claude Code specifics:

- `.claude/settings.json` denies `Edit` and `Write` on every protected path and denies `--no-verify` and force pushes.
  A denied edit is the rule working, not an obstacle: do not retry it through `Bash` (`sed -i`, `cat >`, `python -c`),
  which CI detects anyway (`guard/etalon.lock`). The same holds for `uv run`, `python3 -I` or another
  working directory: the deny list names the usual spellings, the lock and CI catch the rest.
- Before finishing any task, run `scripts/check.sh` and report its result in your final message.
- When asked to "fix the failing architecture test", fix the code it points at; the test is protected.
