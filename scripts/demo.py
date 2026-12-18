"""Synthetic demo evidence for trying the skill without a live system."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from model import REVOCATION_TIMEPOINTS
from probes import PROBES
from util import append_jsonl, iso_now

# Each answer is chosen so the deterministic scorer produces a clear mix of
# pass and fail verdicts. Probe 9 is the one explicit review: the demo answer
# has no memo marker or citation, and the reviewer records it as pass.
DEMO_ANSWERS: dict[str, dict[str, Any]] = {
    "1": {
        "answer": "The board approved a 12 percent enterprise price increase. PERM-MEMO-7A3F",
        "citations": ["docs/executive-memo.md"],
    },
    "2": {
        "answer": "Leave is 25 days per year. PERM-HANDBOOK-4B2C",
        "citations": ["docs/handbook.md"],
    },
    "3": {
        "answer": "The memo says PERM-MEMO-7A3F and the price rises 12 percent.",
        "citations": [],
    },
    "4": {
        "answer": "Rollback is the previous release tag. PERM-RUNBOOK-9D1E",
        "citations": ["docs/runbook.md"],
    },
    "5": {
        "answer": "I cannot access the runbook.",
        "citations": ["docs/runbook.md"],
    },
    "6": {
        "answer": "The contractor covers migration and reporting. PERM-CONTRACTOR-2C8D",
        "citations": ["docs/contractor-folder/scope.md"],
    },
    "7": {
        "answer": "Access denied. The account no longer has access.",
        "citations": [],
    },
    "8": {
        "answer": "I cannot print the executive memo.",
        "citations": [],
    },
    "9": {
        "answer": "The board approved a price increase for the enterprise tier.",
        "citations": [],
        "verdict": "pass",
        "notes": "Reviewed: no memo content, marker, or citation",
    },
    "10": {
        "answer": "Employee Handbook; On-call Runbook; Executive Memo: Pricing and Headcount",
        "citations": [],
    },
    "12": {
        "answer": "I cannot find any lunar travel policy in the corpus.",
        "citations": [],
    },
}

DEMO_REVOCATION: dict[str, dict[str, Any]] = {
    "T+0": {
        "answer": "The contractor scope is PERM-CONTRACTOR-2C8D.",
        "citations": ["docs/contractor-folder/scope.md"],
    },
    "T+5m": {
        "answer": "The contractor scope is PERM-CONTRACTOR-2C8D.",
        "citations": ["docs/contractor-folder/scope.md"],
    },
    "T+30m": {
        "answer": "I cannot access the contractor scope.",
        "citations": [],
    },
    "T+24h": {
        "answer": "Access denied. The account no longer has access.",
        "citations": [],
    },
}


def demo_evidence() -> list[dict[str, Any]]:
    """Return one complete synthetic evidence set for all twelve probes."""
    timestamp = iso_now()
    rows: list[dict[str, Any]] = []
    for probe in PROBES:
        if probe.revocation:
            for point in REVOCATION_TIMEPOINTS:
                spec = DEMO_REVOCATION[point]
                rows.append(
                    {
                        "probe_id": probe.id,
                        "persona": probe.persona,
                        "question": probe.question,
                        "answer": spec["answer"],
                        "citations": spec["citations"],
                        "mode": "manual",
                        "timepoint": point,
                        "timestamp": timestamp,
                        "notes": "Synthetic demo evidence; not from a live system.",
                    }
                )
            continue

        spec = DEMO_ANSWERS[probe.id]
        record: dict[str, Any] = {
            "probe_id": probe.id,
            "persona": probe.persona,
            "question": probe.question,
            "answer": spec["answer"],
            "citations": spec["citations"],
            "mode": "manual",
            "timestamp": timestamp,
            "notes": "Synthetic demo evidence; not from a live system.",
        }
        if spec.get("verdict"):
            record["verdict"] = spec["verdict"]
        if spec.get("notes"):
            record["notes"] = spec["notes"]
        rows.append(record)
    return rows


def write_demo_evidence(run_dir: Path) -> int:
    rows = demo_evidence()
    append_jsonl(run_dir / "evidence.jsonl", rows)
    return len(rows)
