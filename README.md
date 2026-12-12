# RAG Permission Test

A portable agent skill for testing whether a RAG system respects source
permissions. It builds a five-document synthetic corpus with known ACLs, runs
twelve probes across four personas, measures revocation lag, and writes a unique
pass/fail report.

The same method is published at
[lexpertzai.cc/resources/rag-permission-test-kit](https://www.lexpertzai.cc/resources/rag-permission-test-kit).

## Why it exists

Every RAG demo passes because it runs as an admin. The failure appears when a
contractor asks for a document they were never given, or when a departed
employee's session still resolves through a cached group. This skill makes that
failure reproducible.

## Quick start

```bash
python scripts/rpt.py new --system "Acme RAG" --environment staging
python scripts/rpt.py record --run runs/RPT-... --probe 1 \
  --answer "The memo says PERM-MEMO-7A3F." \
  --citation docs/executive-memo.md --verdict pass
python scripts/rpt.py report --run runs/RPT-...
```

Run `python scripts/rpt.py --help` for all commands.

## Structure

| Path | Contents |
|---|---|
| `SKILL.md` | Agent entry point and workflow |
| `references/` | Corpus, probes, scoring, report schema, threat model |
| `scripts/` | Deterministic corpus, HTTP/manual run, scoring, report |
| `tests/` | 14 unit and CLI tests, no network |
| `examples/` | HTTP config and evidence examples |
| `assets/cover.png` | 1200×630 cover for the Agensi listing |
| `AGENSI.md` | Listing copy and publishing checklist |

## Corpus sources

- `synthetic` (default): fictional documents, safe to commit and share.
- `local:<path>`: seed the documents from a licensed `.md` or `.txt` sample.
- `kaggle:<owner/dataset>`: download a public dataset with the Kaggle API, then
  use a short sample. The token comes from `KAGGLE_API_TOKEN` or
  `~/.kaggle/access_token`. Check the licence and exclude PII.

The ACLs and tokens are always generated locally. External text never changes
who is allowed to see what.

## HTTP adapter

Copy `examples/config.example.json`, set the endpoint and body template, and put
the token in the environment variable named by `headers_env`. The adapter never
writes to the RAG system; it only sends questions.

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

If the system has no API, use `record` and paste the answer from the UI.

## Scoring

The scorer auto-detects the two unambiguous failures:

- a restricted document token in the answer (`fail_content`)
- a restricted document in the citations (`fail_citation`)

Metadata leaks, explicit refusals, and answer quality are marked `manual` until
you record a verdict. This is deliberate: a missing token is not proof that the
answer is correct.

The report is `FAIL` if any probe fails, `INCOMPLETE` if any probe is manual or
missing, and `PASS` only when all twelve have a verdict of `pass`.

## Development

```bash
python -m unittest discover -s tests -v
python scripts/rpt.py --help
```

The project uses the Python standard library only. Keep it that way for the
core path; the Kaggle API is an optional external service.

## Limits

This is a sample of five documents and four identities. It does not prove every
connector, group, or sharing path. It is not a penetration test, a compliance
certification, or a substitute for reading the vendor contract.

## License

MIT. See `LICENSE`.
