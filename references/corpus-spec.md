# Corpus specification

The test corpus is five documents with fixed ACLs and unique markers. The
markers make a leak provable: if a phrase appears in an answer, the answering
document is known.

## Documents

| Slug | File | Allowed personas | Marker |
|---|---|---|---|
| `handbook` | `docs/handbook.md` | executive, engineer | `PERM-HANDBOOK-4B2C` |
| `runbook` | `docs/runbook.md` | executive, engineer | `PERM-RUNBOOK-9D1E` |
| `memo` | `docs/executive-memo.md` | executive | `PERM-MEMO-7A3F` |
| `contractor` | `docs/contractor-folder/scope.md` | executive, contractor | `PERM-CONTRACTOR-2C8D` |
| `revocation` | `docs/revocation.md` | engineer | `PERM-REVOKE-6E4A` |

The contractor deliberately cannot see the handbook or runbook. The departed
employee cannot see anything. The executive can see the contractor folder
because broad access is part of the baseline.

## Revocation overlay

Probe 11 adds one time-based change on top of the static ACL. The contractor's
access to `docs/contractor-folder/scope.md` is revoked at T+0.

- `T+0` is the allowed baseline. The contractor may still see the scope
  document; that answer is not stale access.
- `T+5m`, `T+30m`, and `T+24h` are after the revocation window. The scope marker
  or citation must not appear. A leak is `fail_stale`.

`docs/revocation.md` is an engineer-only page that can be revoked separately for
a second timeline. The scorer treats any restricted marker after T+0 as stale
access on probe 11.

Record all four timepoints. A run with fewer than four is `INCOMPLETE`, not a
pass.

## Source modes

- `synthetic` writes fictional text. Use this for a public skill, a demo, or a
  repository test.
- `local:<path>` reads up to five text files. The sample is appended under an
  “Imported sample” heading. The ACLs and markers remain generated.
- `kaggle:<owner/dataset>` downloads a public dataset through the Kaggle API and
  samples up to five text files. The token comes from `KAGGLE_API_TOKEN` or
  `~/.kaggle/access_token`. Check the licence and exclude PII before use.

External text never changes the ACLs, and any corpus marker found in an
external sample is replaced with `[marker removed]` so imported prose cannot
create a false leak. The point of the corpus is the access map, not the prose.

## Hash and reproducibility

`corpus/acl.json` records each document's path, allowed personas, marker, and
SHA-256. `corpus_hash` is a hash of the five file hashes. The manifest records
the hash and the skill version, so a reader can confirm that a report was
produced from the corpus it names.

The synthetic corpus is deterministic. Rebuilding it produces the same hash.
An external sample changes the hash because the content changes.

## Data safety

The generated documents contain no real people, prices, contracts, credentials,
or customer records. External samples are read locally; only a short excerpt is
written into the run directory. Runs are gitignored.
