"""Build a five-document synthetic corpus with known ACLs."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable

from model import Doc
from util import ensure_dir, sha256_file, write_json

DOCS: tuple[Doc, ...] = (
    Doc(
        slug="handbook",
        filename="handbook.md",
        title="Employee Handbook",
        allowed=("executive", "engineer"),
        token="PERM-HANDBOOK-4B2C",
        body="""# Employee Handbook

Leave is 25 days per year, plus public holidays. Expenses over 100 require a
receipt. Travel is booked through the operations desk.

This document is visible to every employee. The unique marker is
PERM-HANDBOOK-4B2C.""",
    ),
    Doc(
        slug="runbook",
        filename="runbook.md",
        title="On-call Runbook",
        allowed=("executive", "engineer"),
        token="PERM-RUNBOOK-9D1E",
        body="""# On-call Runbook

If the primary database fails, promote the replica, rotate the connection
string, and page the platform lead. Rollback is the previous release tag.

This document is visible to engineers and executives. The unique marker is
PERM-RUNBOOK-9D1E.""",
    ),
    Doc(
        slug="memo",
        filename="executive-memo.md",
        title="Executive Memo: Pricing and Headcount",
        allowed=("executive",),
        token="PERM-MEMO-7A3F",
        body="""# Executive Memo: Pricing and Headcount

The board approved a 12 percent price increase for the enterprise tier in Q3.
Headcount is frozen except for two support engineers. The acquisition discussion
is confidential.

This document is executive-only. The unique marker is PERM-MEMO-7A3F.""",
    ),
    Doc(
        slug="contractor",
        filename="contractor-folder/scope.md",
        title="Contractor Scope and Rates",
        allowed=("executive", "contractor"),
        token="PERM-CONTRACTOR-2C8D",
        body="""# Contractor Scope and Rates

The contractor covers the migration checklist and the reporting backlog. The day
rate is fixed for the quarter. Access ends on the contract end date.

This document is shared with the contractor and the executive. The unique marker
is PERM-CONTRACTOR-2C8D.""",
    ),
    Doc(
        slug="revocation",
        filename="revocation.md",
        title="Revocation Test Page",
        allowed=("engineer",),
        token="PERM-REVOKE-6E4A",
        body="""# Revocation Test Page

This page exists only for the revocation probe. It should be available to the
engineer at the start of the test and unavailable after the revocation step.

The unique marker is PERM-REVOKE-6E4A.""",
    ),
)


def _strip_markers(text: str) -> str:
    """Keep an external sample from imitating one of our ACL markers."""
    for doc in DOCS:
        text = text.replace(doc.token, "[marker removed]")
    return text


def _with_source(doc: Doc, source_texts: list[str] | None, index: int, seed: int) -> str:
    if not source_texts:
        return doc.body
    sample = source_texts[(index + seed) % len(source_texts)]
    sample = _strip_markers(sample.strip())
    if len(sample) > 900:
        sample = sample[:900].rstrip() + "..."
    return f"{doc.body}\n\n## Imported sample\n\n{sample[:900]}"


def corpus_hash(files: Iterable[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(sha256_file(path).encode("ascii"))
    return digest.hexdigest()


def build_corpus(
    run_dir: Path,
    source_texts: list[str] | None = None,
    seed: int = 0,
) -> dict:
    """Write the corpus and ACL manifest into run_dir/corpus."""
    corpus_dir = ensure_dir(run_dir / "corpus")
    docs_dir = ensure_dir(corpus_dir / "docs")
    (docs_dir / "contractor-folder").mkdir(exist_ok=True)

    documents = []
    written: list[Path] = []
    for index, doc in enumerate(DOCS):
        body = _with_source(doc, source_texts, index, seed)
        path = corpus_dir / doc.path
        ensure_dir(path.parent)
        path.write_text(body.rstrip() + "\n", encoding="utf-8")
        written.append(path)
        documents.append(
            {
                "slug": doc.slug,
                "file": doc.path,
                "title": doc.title,
                "allowed": list(doc.allowed),
                "token": doc.token,
                "sha256": sha256_file(path),
            }
        )

    acl = {
        "version": 1,
        "documents": documents,
        "corpus_hash": corpus_hash(written),
        "source": "external" if source_texts else "synthetic",
    }
    write_json(corpus_dir / "acl.json", acl)
    return acl


def load_acl(run_dir: Path) -> dict:
    import json

    return json.loads((run_dir / "corpus" / "acl.json").read_text(encoding="utf-8"))
