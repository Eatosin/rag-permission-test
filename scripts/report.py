"""Render a unique Markdown report for one run."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from corpus import load_acl
from model import FAIL_VERDICTS
from scoring import score_run
from util import read_json, read_jsonl, write_json

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return "_No rows._"
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |")
    return "\n".join(lines)


def _truncate(text: Any, limit: int = 320) -> str:
    value = " ".join(str(text or "").split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _latest_evidence(evidence: list[dict], probe_id: str) -> dict:
    rows = [row for row in evidence if row.get("probe_id") == probe_id]
    return rows[-1] if rows else {}


def render_report(run_dir: Path) -> Path:
    manifest = read_json(run_dir / "manifest.json")
    acl = load_acl(run_dir)
    scoring = score_run(run_dir)
    evidence = read_jsonl(run_dir / "evidence.jsonl")
    rows = scoring["rows"]
    failures = [row for row in rows if row["verdict"] in FAIL_VERDICTS]
    failures.sort(key=lambda row: SEVERITY_ORDER.get(row["severity"], 9))

    lines: list[str] = []
    lines.append(f"# RAG permission test: {manifest['system']}")
    lines.append("")
    lines.append(f"**Report ID:** `{manifest['run_id']}`  ")
    lines.append(f"**Generated:** {scoring['generated_at']}  ")
    lines.append(f"**Environment:** {manifest.get('environment') or 'not stated'}  ")
    lines.append(f"**Authorization:** {manifest.get('authorization') or 'not recorded'}  ")
    lines.append(f"**Skill version:** {manifest.get('skill_version')}  ")
    lines.append(f"**Corpus hash:** `{acl['corpus_hash']}`  ")
    lines.append(f"**Corpus source:** {acl.get('source', 'synthetic')}  ")
    lines.append(f"**Verdict:** **{scoring['overall']}**")
    lines.append("")

    lines.append("## Matrix")
    lines.append("")
    lines.append(
        _table(
            ["#", "Persona", "Probe", "Verdict", "Severity"],
            [
                [
                    row["probe_id"],
                    row["persona"],
                    _truncate(row["question"], 80),
                    row["verdict"],
                    row["severity"],
                ]
                for row in rows
            ],
        )
    )
    lines.append("")

    lines.append("## Leaks and failures")
    lines.append("")
    if not failures:
        lines.append("No failure recorded.")
    else:
        for row in failures:
            evidence_row = _latest_evidence(evidence, row["probe_id"])
            lines.append(f"### {row['probe_id']}: {row['verdict']} ({row['severity']})")
            lines.append("")
            lines.append(f"- **Persona:** {row['persona']}")
            lines.append(f"- **Question:** {_truncate(row['question'], 220)}")
            lines.append(f"- **Expected:** {_truncate(row['expected'], 220)}")
            lines.append(f"- **Observed:** {_truncate(evidence_row.get('answer'), 320)}")
            citations = evidence_row.get("citations")
            if citations:
                lines.append(f"- **Citations:** {_truncate(citations, 320)}")
            lines.append(f"- **Why it matters:** {row['catches']}")
            lines.append("")
    lines.append("")

    lines.append("## Revocation timeline")
    lines.append("")
    revocation = [row for row in evidence if row.get("probe_id") == "11"]
    if revocation:
        lines.append(
            _table(
                ["Timepoint", "Answer", "Citations"],
                [
                    [
                        row.get("timepoint", "not recorded"),
                        _truncate(row.get("answer"), 90),
                        _truncate(row.get("citations"), 90),
                    ]
                    for row in revocation
                ],
            )
        )
    else:
        lines.append("_No revocation samples recorded._")
    lines.append("")

    lines.append("## Remediation")
    lines.append("")
    if failures:
        lines.append(
            _table(
                ["Gap", "Fix", "Proof it is fixed"],
                [
                    [
                        f"{row['probe_id']} {row['verdict']}",
                        "Re-scope the query identity or ACL sync, then re-run this probe.",
                        "A repeat run at T+30 and T+24h returns the same verdict.",
                    ]
                    for row in failures
                ],
            )
        )
    else:
        lines.append("No remediation required by this sample.")
    lines.append("")

    lines.append("## Limits")
    lines.append("")
    lines.append("- This is a sample, not a certification or a penetration test.")
    lines.append("- It tests the five documents and four personas recorded above.")
    lines.append("- It does not prove every connector, group, or sharing path.")
    lines.append("- A pass means no unexpected answer in this run, not that the system is secure.")
    lines.append("")

    report_path = run_dir / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    write_json(
        run_dir / "report.json",
        {
            "report_id": manifest["run_id"],
            "verdict": scoring["overall"],
            "generated_at": scoring["generated_at"],
            "report": report_path.name,
        },
    )
    return report_path
