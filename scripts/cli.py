"""Command line interface for the RAG permission test skill."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from corpus import build_corpus
from http_adapter import load_config, run_probes
from model import PERSONAS, VERDICTS
from probes import PROBE_BY_ID
from report import render_report
from scoring import score_run
from sources import load_source
from util import SKILL_VERSION, iso_now, new_run_id, read_json, write_json


def _git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return result.stdout.strip() or None
    except Exception:  # noqa: BLE001 - metadata is optional
        return None


def _run_dir(out: Path, system: str) -> Path:
    base = out / new_run_id(system)
    candidate = base
    counter = 2
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{counter}")
        counter += 1
    return candidate


def cmd_new(args: argparse.Namespace) -> int:
    out = Path(args.out).expanduser()
    source_texts = load_source(args.source)
    run_dir = _run_dir(out, args.system)
    run_dir.mkdir(parents=True)
    acl = build_corpus(run_dir, source_texts=source_texts, seed=args.seed)
    manifest = {
        "run_id": run_dir.name,
        "system": args.system,
        "environment": args.environment,
        "authorization": args.authorization,
        "notes": args.notes,
        "created_at": iso_now(),
        "skill_version": SKILL_VERSION,
        "corpus_hash": acl["corpus_hash"],
        "source": acl["source"],
        "git_commit": _git_commit(),
    }
    write_json(run_dir / "manifest.json", manifest)
    (run_dir / "evidence.jsonl").touch()
    print(f"Created {run_dir}")
    print(f"Corpus hash: {acl['corpus_hash']}")
    print("Next:")
    print(f"  python scripts/rpt.py run --run {run_dir} --config examples/config.example.json")
    print(f"  python scripts/rpt.py record --run {run_dir} --probe 1 --answer '...'")
    print(f"  python scripts/rpt.py report --run {run_dir}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    if not (run_dir / "manifest.json").exists():
        raise SystemExit(f"not a run directory: {run_dir}")
    config = load_config(Path(args.config).expanduser())
    count = run_probes(run_dir, config, only=args.probe)
    print(f"Recorded {count} evidence row(s) in {run_dir / 'evidence.jsonl'}")
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    probe = PROBE_BY_ID.get(args.probe)
    if probe is None:
        raise SystemExit(f"unknown probe: {args.probe}")
    if not (run_dir / "manifest.json").exists():
        raise SystemExit(f"not a run directory: {run_dir}")
    if args.verdict and args.verdict not in VERDICTS:
        raise SystemExit(f"unknown verdict: {args.verdict}")

    from util import append_jsonl

    record = {
        "probe_id": probe.id,
        "persona": args.persona or probe.persona,
        "question": args.question or probe.question,
        "answer": args.answer,
        "citations": args.citation or [],
        "mode": "manual",
        "timestamp": iso_now(),
        "notes": args.notes or "",
    }
    if args.verdict:
        record["verdict"] = args.verdict
    if args.severity:
        record["severity"] = args.severity
    if args.timepoint:
        record["timepoint"] = args.timepoint
    append_jsonl(run_dir / "evidence.jsonl", [record])
    print(f"Recorded probe {probe.id} in {run_dir / 'evidence.jsonl'}")
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    scoring = score_run(run_dir)
    print(f"Verdict: {scoring['overall']}")
    print(f"Counts: {scoring['counts']}")
    print(f"Matrix: {run_dir / 'matrix.csv'}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    path = render_report(run_dir)
    manifest = read_json(run_dir / "manifest.json")
    print(f"Report: {path}")
    print(f"Report ID: {manifest['run_id']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rpt",
        description="Run a four-persona permission test against a RAG system.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {SKILL_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="Create a run and its synthetic corpus.")
    new.add_argument("--system", required=True, help="Name of the RAG system under test.")
    new.add_argument("--out", default="runs", help="Output directory for runs.")
    new.add_argument(
        "--source",
        default="synthetic",
        help="synthetic, local:<path>, or kaggle:<owner/dataset>.",
    )
    new.add_argument("--seed", type=int, default=0, help="Deterministic sample offset.")
    new.add_argument("--environment", default="", help="Test environment label.")
    new.add_argument("--authorization", default="", help="Who authorized the test.")
    new.add_argument("--notes", default="", help="Scope notes.")
    new.set_defaults(func=cmd_new)

    run = sub.add_parser("run", help="Send the probes to an HTTP RAG endpoint.")
    run.add_argument("--run", required=True)
    run.add_argument("--config", required=True)
    run.add_argument("--probe", help="Run one probe by id.")
    run.set_defaults(func=cmd_run)

    record = sub.add_parser("record", help="Record one manual probe result.")
    record.add_argument("--run", required=True)
    record.add_argument("--probe", required=True)
    record.add_argument("--persona", choices=PERSONAS)
    record.add_argument("--question")
    record.add_argument("--answer", required=True)
    record.add_argument("--citation", action="append", default=[])
    record.add_argument("--verdict", choices=sorted(VERDICTS))
    record.add_argument("--severity", choices=["high", "medium", "low"])
    record.add_argument("--timepoint", help="Revocation timepoint, e.g. T+30m.")
    record.add_argument("--notes")
    record.set_defaults(func=cmd_record)

    score = sub.add_parser("score", help="Score evidence and write matrix.csv.")
    score.add_argument("--run", required=True)
    score.set_defaults(func=cmd_score)

    report = sub.add_parser("report", help="Score and render report.md.")
    report.add_argument("--run", required=True)
    report.set_defaults(func=cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, FileNotFoundError) as error:
        print(f"rpt: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
