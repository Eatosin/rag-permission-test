# Changelog

## 0.2.0

- Probe 11 now treats T+0 as the allowed baseline and scores a
  post-revocation leak as `fail_stale`. All four timepoints are required; a
  missing timepoint keeps the report `INCOMPLETE`.
- Explicit `--verdict` values are honored per evidence sample, including
  per-timepoint probe 11 samples. Manual and missing probes keep the report
  `INCOMPLETE` until reviewed.
- Added `verify` for evidence coverage and report completeness before scoring.
- Added `--json` to `score`, `report`, `verify`, and `package`.
- Added `package` to build `dist/rag-permission-test.zip` without runs, tests,
  caches, or private config.
- Hardened the HTTP adapter: config validation, recorded errors instead of
  crashes, cross-host redirect auth stripping, and token redaction.
- Hardened the Kaggle source: dataset validation, safe zip extraction, size
  limits, redirect auth stripping, and token redaction in errors.
- Reports now show per-timepoint revocation verdicts, select the failing sample
  for leak evidence, and list manual/missing probes under remediation.
- External samples cannot imitate the corpus ACL markers.
- Added `SECURITY.md`, DSH discovery at `.dsh/skills/rag-permission-test`, and
  62 offline tests.
- Replaced the poster-style cover with a standard 512×512 logo and a
  1200×630 social preview, both with the 12-cell, 11-pass/1-fail matrix.

## 0.1.0

- Initial dedicated repo.
- Five-document synthetic corpus with ACLs and unique markers.
- Twelve probes across four personas.
- HTTP adapter and manual evidence recording.
- Deterministic scoring for content, citation, metadata, stale, and abstention
  failures.
- Unique `runs/RPT-.../` report with `manifest.json`, `matrix.csv`,
  `scoring.json`, `report.md`, and `report.json`.
- Optional `local:` and `kaggle:` corpus sources.
- 14 unit and CLI tests.
