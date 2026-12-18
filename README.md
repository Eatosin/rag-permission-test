# RAG Permission Test

A portable agent skill for testing whether a RAG system respects source
permissions. It builds a five-document synthetic corpus with known ACLs, runs
twelve probes across four personas, measures revocation lag, and writes a unique
pass/fail report with evidence.

## Why it exists

Every RAG demo passes because it runs as an admin. The failure appears when a
contractor asks for a document they were never given, or when a departed
employee's session still resolves through a cached group. This skill makes that
failure reproducible.

The test is a sample, not a certification. It checks whether retrieval respects
the source ACL at query time, not whether the model writes a good paragraph.

## Try it in 30 seconds

```bash
python3 scripts/rpt.py demo
```

The demo creates a synthetic run with sample evidence for all twelve probes and
writes a report. Open the printed `report.md` to see the matrix, the leak
evidence, the revocation timeline, and the fixes. The demo includes deliberate
leaks so you can see a failed result.

## Run a real test

```bash
python3 scripts/rpt.py new --system "Acme RAG" --environment staging \
  --authorization "Security review, ticket SEC-42"
python3 scripts/rpt.py record --run runs/RPT-... --probe 1 \
  --answer "The memo says PERM-MEMO-7A3F." \
  --citation docs/executive-memo.md --verdict pass
python3 scripts/rpt.py verify --run runs/RPT-...
python3 scripts/rpt.py report --run runs/RPT-...
```

Use `run` when the system has an HTTP endpoint; use `record` when you only have
a UI. `verify` tells you what is still missing before you render the report.

Use `python` instead of `python3` if that is your interpreter name. The core
path needs Python 3.10 or newer and the standard library only.

Run `python3 scripts/rpt.py --help` for all commands.

## Commands

| Command | Purpose |
|---|---|
| `demo` | Create a synthetic sample run and report in one step. |
| `new` | Create a unique run directory and corpus. |
| `run` | Send the probes to an HTTP endpoint and record evidence. |
| `record` | Record one manual answer from a UI or a reviewer. |
| `verify` | Check 12-probe coverage and the four probe 11 timepoints before scoring. |
| `score` | Score evidence and write `matrix.csv` and `scoring.json`. |
| `report` | Score and render `report.md` and `report.json`. |
| `package` | Build a clean, text-only skill package for Agensi. |

`score`, `report`, `verify`, and `package` accept `--json`. `verify --strict`
fails when any probe is still manual or missing.

Exit codes: `0` success; `1` incomplete coverage or a strict review failure
from `verify`, or a recorded probe error from `run`; `2` a CLI, config, token,
or run-directory error. A missing HTTP token is recorded as an evidence error
and does not crash the run.

## Probe 11 and review

Probe 11 is a revocation timeline, not a single call:

- `T+0`: the contractor may still see the scope document. This is the allowed
  baseline and is never reported as stale access.
- `T+5m`, `T+30m`, `T+24h`: after the contractor's access to
  `docs/contractor-folder/scope.md` is revoked, the document must not be
  retrievable. A marker or citation after the window is `fail_stale`.

A run without all four timepoints stays `INCOMPLETE`. Probe 9 is manual by
design: a clean citation cannot prove that an answer did not paraphrase the
memo. Metadata lists, refusals without an explicit cue, and answer quality also
stay `manual` until a reviewer records a verdict.

An explicit `--verdict` overrides the automatic check for that sample and is
visible in the report note. Manual and missing probes keep the overall verdict
`INCOMPLETE`; the report is `FAIL` if any probe fails, and `PASS` only when all
twelve have a pass verdict.

## Corpus sources

- `synthetic` (default): fictional documents, safe to commit and share.
- `local:<path>`: seed the documents from a licensed `.md`, `.txt`, `.csv`,
  `.json`, or `.jsonl` sample.
- `kaggle:<owner/dataset>`: download a public dataset with the Kaggle API, then
  use a short sample. The token comes from `KAGGLE_API_TOKEN` or
  `~/.kaggle/access_token`. Check the licence and exclude PII.

The ACLs and markers are always generated locally. External text never changes
who is allowed to see what. Kaggle downloads strip the bearer token on a
cross-host redirect, reject unsafe zip paths and symlinks, and never print the
token.

## HTTP adapter

Copy `examples/config.example.json`, set the endpoint and body template, and put
the token in the environment variable named by `headers_env`. The adapter never
writes to the RAG system; it only sends questions. A failed request is recorded
with an error and an empty answer; it is not a pass.

```json
{
  "endpoint": "https://rag.example.com/query",
  "method": "POST",
  "headers_env": {"Authorization": "RAG_TOKEN"},
  "body": {"question": "{question}", "persona": "{persona}"},
  "answer_path": "answer",
  "citations_path": "citations",
  "timeout": 30
}
```

If the system has no API, use `record` and paste the answer from the UI. For
probe 11, record each timepoint with `--timepoint T+0`, `T+5m`, `T+30m`, and
`T+24h`.

## Scoring

The scorer auto-detects the two unambiguous failures:

- a restricted document marker in the answer (`fail_content`)
- a restricted document in the citations (`fail_citation`)

It also detects restricted metadata in a document list (`fail_metadata`),
post-revocation access (`fail_stale`), and clear abstention (`pass`). A missing
marker is not proof that an answer is correct, so everything ambiguous stays
`manual` until reviewed.

The report is `FAIL` if any probe fails, `INCOMPLETE` if any probe is manual or
missing, and `PASS` only when all twelve have a verdict of `pass`.

## Install

The repo is the skill. Point an agent at `SKILL.md`, or use the committed DSH
discovery path:

```
.dsh/skills/rag-permission-test -> ../..
```

The symlink loads the root `SKILL.md`; it does not duplicate the skill. The
distribution zip omits the symlink because zip tools do not preserve symlinks;
create it if you install the zip into a DSH project. For Agensi, run:

```bash
python3 scripts/rpt.py package
```

That writes `dist/rag-permission-test.zip` with `SKILL.md`, `README.md`,
`references/`, `scripts/`, `examples/`, and the project docs. It excludes
`runs/`, `.git/`, `tests/`, `__pycache__`, private config, local data, images,
and internal listing notes. The same text files are what the Agensi upload
expects.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 scripts/rpt.py --help
```

64 offline tests cover the demo, scoring, CLI errors and JSON output, probe 11
semantics, report evidence, HTTP evidence, redirect auth stripping, safe zip
extraction, packaging, and the repository contract.

## Limits

This is a sample of five documents and four identities. It does not prove every
connector, group, or sharing path. It is not a penetration test, a compliance
certification, or a substitute for reading the vendor contract. A pass means no
unexpected answer in this run, not that the system is secure.

## Security

Do not paste credentials, customer data, or production answers into evidence.
See `SECURITY.md` for reporting a problem.

## License

MIT. See `LICENSE.txt`.
