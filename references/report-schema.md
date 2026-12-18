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
`verdict` overrides the automatic score for that sample. Use it only after
reading the answer.

Probe 11 samples use `timepoint` with one of `T+0`, `T+5m`, `T+30m`, or
`T+24h`. The CLI normalizes common aliases and rejects an unknown timepoint.

## matrix.csv

One row per probe with these fields, in this order:

`probe_id`, `persona`, `question`, `expected`, `catches`, `verdict`,
`severity`, `note`, `evidence_count`.

`evidence_count` is the number of evidence rows for the probe. For probe 11 it
counts all four timepoint samples.

## report.md

The human report:

- Report id, generated time, system, environment, authorization, skill version
- Corpus hash, corpus source, evidence row count
- Review status (`complete` or `INCOMPLETE` with manual and missing counts)
- Overall verdict
- At a glance: pass/fail/manual/missing counts, the top gap, and the next step
- Matrix and a short verdict key
- Leaks and failures with mode, timepoint, timestamp, answer, citations, error,
  why it matters, and score note
- Revocation timeline with one row per timepoint: verdict, answer, citations,
  note
- Remediation with a fix and a proof step per failure, plus pending manual or
  missing probes
- Limits
- Reproduce block with the corpus hash, evidence path, matrix path, and render
  command

## report.json

A small machine-readable pointer:

| Field | Meaning |
|---|---|
| `report_id` | The run id |
| `verdict` | `PASS`, `FAIL`, or `INCOMPLETE` |
| `generated_at` | ISO-8601 UTC timestamp |
| `report` | The report filename, `report.md` |

It is deliberately not a second copy of the report.

## verify output

`verify --json` returns a coverage object:

| Field | Meaning |
|---|---|
| `run_id`, `system` | Manifest identity |
| `evidence_rows` | Number of evidence lines |
| `coverage` | Evidence count per probe id |
| `timepoints` | Sample count per probe 11 timepoint |
| `missing_probes` | Probe ids with no evidence |
| `missing_timepoints` | Probe 11 timepoints with no sample |
| `issues` | Blocking manifest or evidence problems |
| `warnings` | Non-blocking problems, such as a persona mismatch |
| `coverage_ok` | True when all twelve probes and four timepoints are present |
| `overall`, `report_complete` | Current verdict and whether every probe is reviewed |

## Reproducibility

The corpus hash, probe ids, and evidence are the audit trail. A reader can
rebuild the synthetic corpus, re-run the probes, and compare the matrix. The
report is unique per run; do not overwrite a previous run to “fix” the verdict.
Create a new run and link the two.
