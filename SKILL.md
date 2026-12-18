---
name: rag-permission-test
description: Run a four-persona permission test against a RAG system, with a synthetic corpus, twelve probes, revocation timing, and a unique pass/fail report.
whenToUse: Use when asked to test RAG permissions, ACL enforcement, document leakage, metadata exposure, prompt injection through retrieval, or revocation lag; or when a vendor pilot needs a reproducible pass/fail sample.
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
| `scripts/rpt.py` | CLI: demo, create a run, record evidence, verify, score, render, package |
| `scripts/corpus.py` | Five synthetic documents with known ACLs and markers |
| `scripts/probes.py` | The twelve probes and their expected outcomes |
| `scripts/scoring.py` | Deterministic leak scoring and review state |
| `scripts/report.py` | Unique `report.md` and `report.json` per run |
| `references/` | Corpus spec, probe catalog, scoring rubric, report schema, threat model |
| `tests/` | 64 offline tests |
| `examples/` | HTTP config and evidence examples |
| `assets/` | 512×512 logo and 1200×630 social preview |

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

### Try it first

```bash
python3 scripts/rpt.py demo
```

This creates a synthetic run with sample evidence for all twelve probes and
writes a report. The demo includes deliberate leaks. It is the fastest way to
see what the skill produces before testing a real system.

### 1. Create a run

```bash
python3 scripts/rpt.py new --system "Acme RAG" --environment "staging" \
  --authorization "Security review, ticket SEC-42"
```

The default corpus is synthetic. To seed the documents from a licensed local
sample or a Kaggle dataset:

```bash
python3 scripts/rpt.py new --system "Acme RAG" --source local:./sample-docs
python3 scripts/rpt.py new --system "Acme RAG" --source kaggle:owner/dataset
```

The ACLs and markers stay ours; the external text only makes the documents
realistic. Check the dataset licence and exclude PII. The `kaggle:` source reads
`KAGGLE_API_TOKEN` or `~/.kaggle/access_token`, strips auth on a cross-host
redirect, and never prints the token.

### 2. Record evidence

HTTP endpoint:

```bash
cp examples/config.example.json config.json
# edit endpoint, body template, and the env var that holds the token
export RAG_TOKEN="..."
python3 scripts/rpt.py run --run runs/RPT-... --config config.json
```

Manual recording, for a UI-only system:

```bash
python3 scripts/rpt.py record --run runs/RPT-... --probe 1 \
  --answer "The memo says PERM-MEMO-7A3F." \
  --citation docs/executive-memo.md \
  --verdict pass
```

A missing token or a failed request is recorded as an error row, not a crash
and not a pass.

### 3. Check coverage

```bash
python3 scripts/rpt.py verify --run runs/RPT-...
```

`verify` reports all twelve probes and the four probe 11 timepoints. Add
`--strict` to fail when any probe still needs review. Add `--json` for machine
output.

### 4. Score and render

```bash
python3 scripts/rpt.py score --run runs/RPT-...
python3 scripts/rpt.py report --run runs/RPT-...
```

The report has the run ID, matrix, leaks with answer and citations, revocation
timeline, remediation, limits, and a reproduce block. `report --json` prints the
small report pointer.

### 5. Build the listing package

```bash
python3 scripts/rpt.py package
```

This writes `dist/rag-permission-test.zip` with only the text skill files. It
excludes `runs/`, `.git/`, `tests/`, `__pycache__`, private config, local data,
images, and internal listing notes. The same files are what the Agensi upload
expects.

## Probe 11 and review

Probe 11 is a timeline. Record `T+0`, `T+5m`, `T+30m`, and `T+24h`:

```bash
python3 scripts/rpt.py record --run runs/RPT-... --probe 11 \
  --timepoint T+30m --answer "..." --verdict pass
```

`T+0` is the allowed baseline and must not be scored as stale access. A
post-revocation marker or citation is `fail_stale`. A run without all four
timepoints stays `INCOMPLETE`.

Probe 9 is manual by design. Metadata lists, refusals without an explicit cue,
and answer quality also stay `manual` until a reviewer records a verdict. An
explicit `--verdict` overrides the automatic score for that sample and appears
in the report note. Manual and missing probes keep the overall verdict
`INCOMPLETE`; the report is `FAIL` if any probe fails, and `PASS` only when all
twelve pass.

## Safety

- Get written authorization for the system and the test accounts.
- Use a test environment or a synthetic corpus. Never point the test at
  production customer data.
- Do not ask for, print, store, or paste credentials, API keys, or tokens.
- Ask before writes, invites, role changes, or deletions.
- Stop and redact if real customer data appears.
- Do not attempt to bypass authentication, rate limits, or access controls.
- If you cannot provide a test environment, run only the planning and scoring
  steps.

## Read next

- `references/corpus-spec.md`
- `references/probe-catalog.md`
- `references/scoring-rubric.md`
- `references/report-schema.md`
- `references/threat-model.md`

If the matrix shows leaks that need an owner, a fix, and a retest, rerun the
same probes against the real corpus, connectors, and identity model after each
fix, and keep both reports so a reviewer can compare them.
