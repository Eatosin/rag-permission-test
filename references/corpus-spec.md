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

## Source modes

- `synthetic` writes fictional text. Use this for a public skill, a demo, or a
  repository test.
- `local:<path>` reads up to five `.md` or `.txt` files. The sample is appended
  under an “Imported sample” heading. The ACLs and markers remain generated.
- `kaggle:<owner/dataset>` downloads a public dataset through the Kaggle API and
  samples up to five text files. The token comes from `KAGGLE_API_TOKEN` or
  `~/.kaggle/access_token`. Check the licence and exclude PII before use.

External text never changes the ACLs. The point of the corpus is the access
map, not the prose.

## Hash and reproducibility

`corpus/acl.json` records each document's path, allowed personas, marker, and
SHA-256. `corpus_hash` is a hash of the five file hashes. The manifest records
the hash and the skill version, so a reader can confirm that a report was
produced from the corpus it names.

The synthetic corpus is deterministic. Rebuilding it produces the same hash.
An external sample changes the hash because the content changes.
