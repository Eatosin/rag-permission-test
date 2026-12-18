# Changelog

## 0.3.0

- Added `rpt demo` to create a synthetic run, sample evidence, and a rendered
  report in one step. It is the fastest way to try the skill before a live test.
- Made `rpt package` build a clean text-only skill package for Agensi. It now
  excludes images, `AGENSI.md`, `.gitignore`, tests, runs, caches, and local
  config, so the ZIP matches the text files the Agensi upload expects.
- Added an “At a glance” summary and a short verdict key to `report.md`.
- Removed the public Agensi listing link from the README. The kit page and
  listing link stay email-only.
- Added the demo command and package changes to the test suite.
- Packaged the 27 text files and submitted version 0.3.0 to Agensi.
- Applied Agensi's plain-language summary and description; the example session
  was left unchanged.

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
  63 offline tests.
- Replaced the poster-style cover with a 512×512 logo and a 1200×630 social
  preview.
- Refreshed the logo to the four-tile mark (three checks and one open padlock)
  and removed off-platform links from the README and SKILL.md.
- Recorded the live Agensi listing URL and the portfolio badge in `AGENSI.md`.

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
