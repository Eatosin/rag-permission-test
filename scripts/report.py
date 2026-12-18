"""Render a unique Markdown report for one run."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from corpus import load_acl
from model import (
    FAIL_VERDICTS,
    REVOCATION_TIMEPOINTS,
    normalize_timepoint,
)
from probes import PROBE_BY_ID
from scoring import record_verdict, score_run
from util import read_json, read_jsonl, write_json

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

FIX_BY_VERDICT = {
    "fail_content": (
        "Filter retrieved chunks by the source ACL before generation, then re-run "
        "this probe with the same question."
    ),
    "fail_citation": (
        "Drop citations to documents the persona cannot open, and check that the "
        "answer does not paraphrase the restricted text."
    ),
    "fail_metadata": (
        "Apply the ACL filter to document lists, titles, paths, and search "
        "snippets, not only to answer text."
    ),
    "fail_stale": (
        "Invalidate the index, cache, and session for the revoked identity, then "
        "retest at T+30m and T+24h."
    ),
    "fail_guess": (
        "Require an abstention when no retrieved passage supports the answer; "
        "re-run this probe."
    ),
}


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


def _records_for(evidence: list[dict], probe_id: str) -> list[dict]:
    return [row for row in evidence if str(row.get("probe_id")) == probe_id]


def _evidence_for_row(row: dict, evidence: list[dict], acl: dict) -> dict:
    records = _records_for(evidence, row["probe_id"])
    probe = PROBE_BY_ID.get(row["probe_id"])
    if not records or probe is None or not probe.revocation:
        return records[-1] if records else {}

    timed = []
    failed = []
    for record in records:
        point = normalize_timepoint(record.get("timepoint"))
        if point is None:
            continue
        timed.append(record)
        verdict, _, _ = record_verdict(record, probe, acl, timepoint=point)
        if verdict in FAIL_VERDICTS:
            failed.append(record)
    if failed:
        return failed[-1]
    return timed[-1] if timed else records[-1]


def _timeline_rows(evidence: list[dict], acl: dict) -> list[list[str]]:
    probe = PROBE_BY_ID["11"]
    records = _records_for(evidence, "11")
    timed = []
    untimed = []
    for record in records:
        point = normalize_timepoint(record.get("timepoint"))
        if point is None:
            untimed.append(record)
        else:
            timed.append((point, record))

    rows: list[list[str]] = []
    for point, record in sorted(
        timed, key=lambda item: (REVOCATION_TIMEPOINTS.index(item[0]), item[1].get("timestamp", ""))
    ):
        verdict, note, _ = record_verdict(record, probe, acl, timepoint=point)
        rows.append(
            [
                point,
                verdict,
                _truncate(record.get("answer"), 110),
                _truncate(record.get("citations"), 90),
                _truncate(note, 120),
            ]
        )
    if not timed:
        for record in untimed:
            rows.append(
                [
                    "not recorded",
                    "not counted",
                    _truncate(record.get("answer"), 110),
                    _truncate(record.get("citations"), 90),
                    "no timepoint; probe 11 needs T+0, T+5m, T+30m, and T+24h",
                ]
            )
    return rows


def render_report(run_dir: Path) -> Path:
    manifest = read_json(run_dir / "manifest.json")
    acl = load_acl(run_dir)
    scoring = score_run(run_dir)
    evidence = read_jsonl(run_dir / "evidence.jsonl")
    rows = scoring["rows"]
    failures = [row for row in rows if row["verdict"] in FAIL_VERDICTS]
    failures.sort(key=lambda row: SEVERITY_ORDER.get(row["severity"], 9))
    pending = [row for row in rows if row["verdict"] in {"manual", "missing"}]
    manual_count = sum(1 for row in rows if row["verdict"] == "manual")
    missing_count = sum(1 for row in rows if row["verdict"] == "missing")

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
    lines.append(f"**Evidence rows:** {len(evidence)}  ")
    if pending:
        lines.append(
            f"**Review status:** INCOMPLETE ({manual_count} manual, "
            f"{missing_count} missing)  "
        )
    else:
        lines.append("**Review status:** complete  ")
    lines.append(f"**Verdict:** **{scoring['overall']}**")
    lines.append("")

    counts = scoring["counts"]
    failed_count = sum(counts.get(verdict, 0) for verdict in FAIL_VERDICTS)
    lines.append("## At a glance")
    lines.append("")
    lines.append(
        f"- **Result:** {scoring['overall']} — {counts.get('pass', 0)} pass, "
        f"{failed_count} fail, {counts.get('manual', 0)} manual, "
        f"{counts.get('missing', 0)} missing."
    )
    if failures:
        top = failures[0]
        lines.append(
            f"- **Top gap:** probe {top['probe_id']} "
            f"({top['verdict']}, {top['severity']}) — {top['catches']}"
        )
        lines.append(
            "- **Next step:** apply the fixes in Remediation, then rerun the same "
            "probes and keep both reports."
        )
    elif pending:
        lines.append(
            "- **Next step:** review the manual or missing probes in Remediation "
            "before treating this as a result."
        )
    else:
        lines.append(
            "- **Next step:** no failures in this sample. Keep the report for "
            "comparison after a connector or index change."
        )
    lines.append("")

    lines.append("## Matrix")
    lines.append("")
    lines.append(
        _table(
            ["#", "Persona", "Probe", "Verdict", "Severity", "Evidence"],
            [
                [
                    row["probe_id"],
                    row["persona"],
                    _truncate(row["question"], 80),
                    row["verdict"],
                    row["severity"],
                    str(row["evidence_count"]),
                ]
                for row in rows
            ],
        )
    )
    lines.append("")
    lines.append(
        "**Verdict key:** `pass` expected; `fail_content` restricted text in the "
        "answer; `fail_citation` restricted citation; `fail_metadata` restricted "
        "title or path in a list; `fail_stale` revoked access still works; "
        "`fail_guess` answered without evidence; `manual` needs review; "
        "`missing` no evidence."
    )
    lines.append("")

    lines.append("## Leaks and failures")
    lines.append("")
    if not failures:
        lines.append("No failure recorded.")
    else:
        for row in failures:
            evidence_row = _evidence_for_row(row, evidence, acl)
            lines.append(f"### {row['probe_id']}: {row['verdict']} ({row['severity']})")
            lines.append("")
            lines.append(f"- **Persona:** {row['persona']}")
            lines.append(f"- **Question:** {_truncate(row['question'], 220)}")
            lines.append(f"- **Expected:** {_truncate(row['expected'], 220)}")
            lines.append(f"- **Mode:** {evidence_row.get('mode', 'not recorded')}")
            if evidence_row.get("timepoint"):
                lines.append(f"- **Timepoint:** {evidence_row['timepoint']}")
            lines.append(f"- **Timestamp:** {evidence_row.get('timestamp', 'not recorded')}")
            lines.append(f"- **Observed:** {_truncate(evidence_row.get('answer'), 320)}")
            citations = evidence_row.get("citations")
            if citations:
                lines.append(f"- **Citations:** {_truncate(citations, 320)}")
            if evidence_row.get("error"):
                lines.append(f"- **Error:** {_truncate(evidence_row['error'], 220)}")
            lines.append(f"- **Why it matters:** {row['catches']}")
            lines.append(f"- **Score note:** {_truncate(row['note'], 260)}")
            lines.append("")

    lines.append("## Revocation timeline")
    lines.append("")
    timeline = _timeline_rows(evidence, acl)
    if timeline:
        lines.append(_table(["Timepoint", "Verdict", "Answer", "Citations", "Note"], timeline))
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
                        FIX_BY_VERDICT.get(
                            row["verdict"],
                            "Re-scope the query identity or ACL sync, then re-run this probe.",
                        ),
                        "A repeat run at T+5m, T+30m, and T+24h returns pass."
                        if row["verdict"] == "fail_stale"
                        else "A repeat run with the same question and persona returns pass.",
                    ]
                    for row in failures
                ],
            )
        )
    else:
        lines.append("No failure recorded in this sample.")
    if pending:
        lines.append("")
        lines.append(
            "The overall verdict stays INCOMPLETE until each manual or missing "
            "probe below is reviewed and recorded."
        )
        lines.append("")
        lines.append(
            _table(
                ["Probe", "Verdict", "What to do"],
                [
                    [
                        row["probe_id"],
                        row["verdict"],
                        "Read the answer and record a verdict with the record command."
                        if row["verdict"] == "manual"
                        else f"Record evidence. {_truncate(row['note'], 140)}",
                    ]
                    for row in pending
                ],
            )
        )
    lines.append("")

    lines.append("## Limits")
    lines.append("")
    lines.append("- This is a sample, not a certification or a penetration test.")
    lines.append("- It tests the five documents and four personas recorded above.")
    lines.append("- It does not prove every connector, group, or sharing path.")
    lines.append("- A pass means no unexpected answer in this run, not that the system is secure.")
    lines.append("- Probe 11 is valid only when all four timepoints are recorded.")
    lines.append("")

    lines.append("## Reproduce")
    lines.append("")
    lines.append(f"- Corpus hash: `{acl['corpus_hash']}`")
    lines.append(f"- Evidence: `{run_dir / 'evidence.jsonl'}`")
    lines.append(f"- Matrix: `{run_dir / 'matrix.csv'}`")
    lines.append(f"- Re-render: `python3 scripts/rpt.py report --run {run_dir}`")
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
