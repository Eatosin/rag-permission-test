"""Evidence coverage checks for one run.

``verify`` answers a narrower question than ``score``: can this run be scored
at all? It checks the manifest, the evidence rows, all twelve probes, and the
four probe 11 timepoints. It does not write ``scoring.json`` or ``matrix.csv``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from corpus import load_acl
from model import (
    EVIDENCE_MODES,
    PERSONAS,
    REVOCATION_TIMEPOINTS,
    VERDICTS,
    normalize_timepoint,
)
from probes import PROBES, PROBE_BY_ID
from scoring import evaluate, overall_verdict
from util import read_json, read_jsonl

REQUIRED_MANIFEST_FIELDS = (
    "run_id",
    "system",
    "created_at",
    "skill_version",
    "corpus_hash",
    "source",
)

REQUIRED_EVIDENCE_FIELDS = (
    "probe_id",
    "persona",
    "question",
    "answer",
    "citations",
    "mode",
    "timestamp",
)


def verify_run(run_dir: Path) -> dict[str, Any]:
    """Return a coverage report for a run directory.

    ``coverage_ok`` is true only when the run has the twelve probes and all
    four probe 11 timepoints. ``report_complete`` additionally requires every
    verdict to be reviewed (no manual or missing rows).
    """
    issues: list[str] = []
    warnings: list[str] = []

    if not run_dir.exists():
        raise FileNotFoundError(f"run directory does not exist: {run_dir}")
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"not a run directory (missing manifest.json): {run_dir}")

    manifest = read_json(manifest_path)
    for field in REQUIRED_MANIFEST_FIELDS:
        if not str(manifest.get(field) or "").strip():
            issues.append(f"manifest.json is missing {field}")

    acl_path = run_dir / "corpus" / "acl.json"
    if not acl_path.exists():
        issues.append("corpus/acl.json is missing")
        acl = None
    else:
        acl = load_acl(run_dir)

    evidence_path = run_dir / "evidence.jsonl"
    if not evidence_path.exists():
        issues.append("evidence.jsonl is missing")
        evidence: list[dict] = []
    else:
        evidence = read_jsonl(evidence_path)

    coverage: dict[str, int] = {probe.id: 0 for probe in PROBES}
    timepoints: dict[str, int] = {point: 0 for point in REVOCATION_TIMEPOINTS}
    for index, row in enumerate(evidence, start=1):
        prefix = f"evidence line {index}"
        for field in REQUIRED_EVIDENCE_FIELDS:
            if field not in row:
                issues.append(f"{prefix} is missing {field}")
        probe_id = str(row.get("probe_id") or "")
        if probe_id not in PROBE_BY_ID:
            issues.append(f"{prefix} has unknown probe_id {probe_id!r}")
            continue
        probe = PROBE_BY_ID[probe_id]
        coverage[probe_id] = coverage.get(probe_id, 0) + 1

        persona = str(row.get("persona") or "")
        if persona not in PERSONAS:
            issues.append(f"{prefix} has unknown persona {persona!r}")
        elif persona != probe.persona:
            warnings.append(
                f"{prefix} uses persona {persona!r}; probe {probe_id} expects {probe.persona!r}"
            )

        mode = str(row.get("mode") or "")
        if mode and mode not in EVIDENCE_MODES:
            issues.append(f"{prefix} has unknown mode {mode!r}")

        explicit = str(row.get("verdict") or "").strip()
        if explicit and explicit not in VERDICTS:
            issues.append(f"{prefix} has unknown verdict {explicit!r}")
        if explicit == "fail_stale" and normalize_timepoint(row.get("timepoint")) == "T+0":
            issues.append(f"{prefix} marks T+0 as fail_stale; T+0 is the allowed baseline")

        if probe.revocation:
            point = normalize_timepoint(row.get("timepoint"))
            if point is None:
                warnings.append(
                    f"{prefix} has no valid timepoint; probe 11 needs T+0, T+5m, T+30m, T+24h"
                )
            else:
                timepoints[point] = timepoints.get(point, 0) + 1

    missing_probes = [probe.id for probe in PROBES if coverage[probe.id] == 0]
    missing_timepoints = [point for point in REVOCATION_TIMEPOINTS if timepoints[point] == 0]

    rows: list[dict] = []
    if acl is not None:
        rows = evaluate(acl, evidence)

    report_complete = bool(rows) and all(
        row["verdict"] not in {"manual", "missing"} for row in rows
    )
    coverage_ok = not issues and not missing_probes and not missing_timepoints

    return {
        "run_id": manifest.get("run_id"),
        "system": manifest.get("system"),
        "evidence_rows": len(evidence),
        "coverage": coverage,
        "timepoints": timepoints,
        "missing_probes": missing_probes,
        "missing_timepoints": missing_timepoints,
        "issues": issues,
        "warnings": warnings,
        "coverage_ok": coverage_ok,
        "overall": overall_verdict(rows) if rows else "INCOMPLETE",
        "report_complete": report_complete,
    }
