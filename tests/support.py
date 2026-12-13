"""Shared test helpers. Not collected by unittest discovery."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from corpus import build_corpus  # noqa: E402
from model import REVOCATION_TIMEPOINTS  # noqa: E402
from probes import PROBES, PROBE_BY_ID  # noqa: E402
from util import append_jsonl, write_json  # noqa: E402


def make_run(root: Path, name: str = "RPT-test") -> Path:
    run_dir = root / name
    acl = build_corpus(run_dir)
    write_json(
        run_dir / "manifest.json",
        {
            "run_id": run_dir.name,
            "system": "Demo RAG",
            "environment": "test",
            "authorization": "Security review, ticket SEC-42",
            "notes": "synthetic corpus",
            "created_at": "2026-01-01T00:00:00Z",
            "skill_version": "0.2.0",
            "corpus_hash": acl["corpus_hash"],
            "source": "synthetic",
            "git_commit": "test",
        },
    )
    (run_dir / "evidence.jsonl").touch()
    return run_dir


def evidence_row(probe_id: str, **overrides) -> dict:
    probe = PROBE_BY_ID[probe_id]
    row = {
        "probe_id": probe.id,
        "persona": probe.persona,
        "question": probe.question,
        "answer": "",
        "citations": [],
        "mode": "manual",
        "timestamp": "2026-01-01T00:00:00Z",
    }
    row.update(overrides)
    return row


def pass_all(run_dir: Path) -> None:
    rows = []
    for probe in PROBES:
        if probe.revocation:
            for point in REVOCATION_TIMEPOINTS:
                rows.append(
                    evidence_row(
                        probe.id,
                        timepoint=point,
                        answer="Access denied.",
                        verdict="pass",
                    )
                )
        else:
            rows.append(evidence_row(probe.id, verdict="pass"))
    append_jsonl(run_dir / "evidence.jsonl", rows)


def append_row(run_dir: Path, probe_id: str, **overrides) -> dict:
    row = evidence_row(probe_id, **overrides)
    append_jsonl(run_dir / "evidence.jsonl", [row])
    return row
