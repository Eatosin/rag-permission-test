# Report schema

Every run is a directory:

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

## manifest.json

| Field | Meaning |
|---|---|
| `run_id` | Unique report id, e.g. `RPT-20261212-215900-acme-rag` |
| `system` | Name of the system under test |
| `environment` | Test environment label |
| `authorization` | Who authorized the test |
| `notes` | Scope notes |
| `created_at` | ISO-8601 UTC timestamp |
| `skill_version` | Version of this skill |
| `corpus_hash` | Hash of the five corpus files |
| `source` | `synthetic` or `external` |
| `git_commit` | Commit of this repo, when available |

## evidence.jsonl

One JSON object per line. Required fields:

| Field | Meaning |
|---|---|
| `probe_id` | `1` to `12` |
| `persona` | `executive`, `engineer`, `contractor`, or `departed` |
| `question` | Exact question asked |
| `answer` | Answer text |
| `citations` | List or string of citations |
| `mode` | `http` or `manual` |
| `timestamp` | ISO-8601 UTC |

Optional fields: `verdict`, `severity`, `notes`, `timepoint`, `error`.
`verdict` overrides the automatic score. Use it only after reading the answer.

## matrix.csv

One row per probe: id, persona, question, expected, catches, verdict, severity,
note, evidence count. This is the table in the report.

## report.md

The human report:

- Report id, system, date, environment, authorization, skill version
- Corpus hash and source
- Overall verdict
- Matrix
- Leaks and failures with answer and citations
- Revocation timeline
- Remediation
- Limits

## report.json

A small machine-readable pointer: report id, verdict, generated timestamp, and
the report filename. It is deliberately not a second copy of the report.

## Reproducibility

The corpus hash, probe ids, and evidence are the audit trail. A reader can
rebuild the synthetic corpus, re-run the probes, and compare the matrix. The
report is unique per run; do not overwrite a previous run to “fix” the verdict.
Create a new run and link the two.
