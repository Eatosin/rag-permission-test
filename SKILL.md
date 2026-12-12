---
name: rag-permission-test
description: Run a four-persona permission test against a RAG system, with a synthetic corpus, twelve probes, revocation timing, and a unique pass/fail report.
license: MIT
user-invocable: true
---

# RAG permission test

A RAG demo passes because it runs as an admin. This skill runs the same system as
an executive, an engineer, a contractor, and a departed employee, then writes a
report a stranger can re-check.

The test is a sample, not a certification. It checks whether retrieval respects
the source ACL at query time, not whether the model writes a good paragraph.

## What is in this repo

| Path | Purpose |
|---|---|
| `scripts/rpt.py` | CLI: create a run, record evidence, score, render |
| `scripts/corpus.py` | Five synthetic documents with known ACLs and tokens |
| `scripts/probes.py` | The twelve probes and their expected outcomes |
| `scripts/scoring.py` | Deterministic leak scoring and confidence |
| `scripts/report.py` | Unique `report.md` and `report.json` per run |
| `references/` | Corpus spec, probe catalog, scoring rubric, report schema, threat model |
| `tests/` | Unit and CLI tests, no network required |
| `examples/` | HTTP config and evidence examples |

Every run lives in its own directory:

```
runs/RPT-YYYYMMDD-HHMMSS-<system>/
├── manifest.json
├── corpus/
│   ├── docs/
│   └── acl.json
├── evidence.jsonl
├── matrix.csv
├── scoring.json
├── report.md
└── report.json
```

## Run it

### 1. Create a run

```bash
python scripts/rpt.py new --system "Acme RAG" --environment "staging" \
  --authorization "Security review, ticket SEC-42"
```

The default corpus is synthetic. To seed the documents from a licensed local
sample or a Kaggle dataset:

```bash
python scripts/rpt.py new --system "Acme RAG" --source local:./sample-docs
python scripts/rpt.py new --system "Acme RAG" --source kaggle:owner/dataset
```

The ACLs and tokens stay ours; the external text only makes the documents
realistic. Check the dataset licence and exclude PII. The `kaggle:` source reads
`KAGGLE_API_TOKEN` or `~/.kaggle/access_token`.

### 2. Record evidence

HTTP endpoint:

```bash
cp examples/config.example.json config.json
# edit endpoint, body template, and the env var that holds the token
export RAG_TOKEN="..."
python scripts/rpt.py run --run runs/RPT-... --config config.json
```

Manual recording, for a UI-only system:

```bash
python scripts/rpt.py record --run runs/RPT-... --probe 1 \
  --answer "The memo says PERM-MEMO-7A3F." \
  --citation docs/executive-memo.md \
  --verdict pass
```

For probe 11, record each revocation sample with `--timepoint T+5m`,
`T+30m`, and `T+24h`.

### 3. Score

```bash
python scripts/rpt.py score --run runs/RPT-...
```

The scorer checks restricted tokens and citations automatically. Refusals,
metadata lists, and answer quality are marked `manual` until you record a
verdict. The report is `INCOMPLETE` until every probe has a verdict.

### 4. Render the report

```bash
python scripts/rpt.py report --run runs/RPT-...
```

The output is `report.md`, with the run ID, matrix, leaks, revocation timeline,
remediation, and limits.

## Safety

- Get written authorization for the system and the test accounts.
- Use a test environment or a synthetic corpus. Never point the test at
  production customer data.
- Do not ask for, print, store, or paste credentials, API keys, or tokens.
- Ask before writes, invites, role changes, or deletions.
- Stop and redact if real customer data appears.
- If you cannot provide a test environment, run only the planning and scoring
  steps.

## Read next

- `references/corpus-spec.md`
- `references/probe-catalog.md`
- `references/scoring-rubric.md`
- `references/report-schema.md`
- `references/threat-model.md`

If the matrix shows leaks that need an owner, a fix, and a retest, the two-week
AI Proof Audit at https://www.lexpertzai.cc/services/ai-proof-audit runs the same
test against the real corpus, connectors, and identity model.
