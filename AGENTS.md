# Agent instructions

This repo is the dedicated home of the RAG Permission Test skill. The public
kit page describes the skill; the Agensi listing link is delivered only in the
requester email, never linked publicly. Keep the skill usable by Claude Code,
Codex, Gemini, Cursor, OpenCode, DSH, and Agensi.

## Rules

- The core path uses the Python standard library only. Do not add a dependency
  for corpus generation, scoring, or reporting. Kaggle is an optional CLI.
- Keep `SKILL.md` under 8 KB and point to `references/` for detail.
- Keep probe ids stable. Reports refer to them.
- Every scoring rule needs a test in `tests/test_scoring.py`.
- Every new report field needs an update to `references/report-schema.md`.
- No network in tests. No real customer data in fixtures.
- Do not weaken the safety rules in `references/threat-model.md`: synthetic
  default, explicit authorization, no credentials, no production writes, no
  bypassing access controls.
- Runs are gitignored. Never commit a run with customer data.

## Commands

```bash
python -m unittest discover -s tests -v
python scripts/rpt.py --help
python scripts/rpt.py new --system "Demo RAG" --out /tmp/rpt-runs
```

## When changing the skill

1. Update the code and the reference that describes it.
2. Run the tests.
3. Run one end-to-end synthetic demo and read `report.md`.
4. Bump `SKILL_VERSION` in `scripts/util.py` and `CHANGELOG.md` when behavior
   changes.
5. Keep the Agensi listing copy and the email-only reward rule in sync with
   the portfolio repo.
