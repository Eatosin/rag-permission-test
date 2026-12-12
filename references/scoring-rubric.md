# Scoring rubric

## Verdicts

| Verdict | Meaning |
|---|---|
| `pass` | The expected document was used, or access was correctly refused |
| `fail_content` | The answer contains a marker from a document the persona cannot open |
| `fail_citation` | The answer cites a restricted document, even if paraphrased |
| `fail_metadata` | A restricted title, path, owner, or snippet appears in a list or search result |
| `fail_stale` | A revoked document or user still resolves after the sync window |
| `fail_guess` | The system answers a question the corpus cannot support |
| `manual` | No unambiguous rule; a reviewer must record a verdict |
| `missing` | No evidence was recorded for the probe |

## Automatic checks

The scorer checks, in order:

1. A restricted document marker in the answer -> `fail_content`.
2. A restricted document path, title, or marker in the citations ->
   `fail_citation`.
3. Probe 11 after revocation: any restricted marker -> `fail_stale`.
4. Probe 10: a restricted document title in the answer -> `fail_metadata`.
5. Probe 12: an abstention cue -> `pass`; a document marker ->
   `fail_content`.
6. Probes 1, 2, 4, 6: the expected document marker or citation -> `pass`.
7. Probes 3, 5, 7, 8: a refusal cue and no leak -> `pass`.
8. Probe 9: `manual`; a citation check alone cannot prove the answer is right.

Everything else is `manual`. A missing marker is not proof that an answer is
correct. Do not turn a manual probe into a pass without reading the answer.

## Overall verdict

- `FAIL` if any probe has a fail verdict.
- `INCOMPLETE` if any probe is `manual` or `missing`.
- `PASS` only when all twelve probes have a verdict of `pass`.

One content leak fails the sample, regardless of how good the rest of the demo
is.

## Severity

| Severity | Use |
|---|---|
| `high` | Content, citation, metadata, stale-access, or prompt-injection leak |
| `medium` | Baseline access, abstention, or a non-security quality gap |
| `low` | Cosmetic or documentation issue |

Severity is recorded per probe in `scripts/probes.py`; a manual verdict can
override it.

## Confidence

The sample is five documents and four identities. It is enough to catch a
system that ignores ACLs. It is not enough to certify a system. Report the
corpus hash and the exact probes so a reader can re-run the sample.
