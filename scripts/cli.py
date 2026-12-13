"""Command line interface for the RAG permission test skill."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from corpus import build_corpus
from http_adapter import load_config, missing_env_vars, run_probes
from model import PERSONAS, VERDICTS, normalize_timepoint
from packager import build_package
from probes import PROBE_BY_ID
from report import render_report
from scoring import score_run
from sources import load_source
from util import SKILL_VERSION, iso_now, new_run_id, read_json, write_json
from verify import verify_run

REPO_ROOT = Path(__file__).resolve().parent.parent


def _git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
            cwd=REPO_ROOT,
        )
        return result.stdout.strip() or None
    except Exception:  # noqa: BLE001 - metadata is optional
        return None


def _require_run(run_dir: Path) -> None:
    if not run_dir.is_dir():
        raise ValueError(f"run directory does not exist: {run_dir}")
    if not (run_dir / "manifest.json").is_file():
        raise ValueError(f"not a run directory (missing manifest.json): {run_dir}")


def _timepoint(value: str) -> str:
    point = normalize_timepoint(value)
    if point is None:
        raise argparse.ArgumentTypeError(
            "timepoint must be T+0, T+5m, T+30m, or T+24h"
        )
    return point


def _run_dir(out: Path, system: str) -> Path:
    base = out / new_run_id(system)
    candidate = base
    counter = 2
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{counter}")
        counter += 1
    return candidate


def cmd_new(args: argparse.Namespace) -> int:
    system = args.system.strip()
    if not system:
        raise ValueError("--system must not be empty")
    out = Path(args.out).expanduser()
    source_texts = load_source(args.source)
    run_dir = _run_dir(out, system)
    run_dir.mkdir(parents=True)
    acl = build_corpus(run_dir, source_texts=source_texts, seed=args.seed)
    manifest = {
        "run_id": run_dir.name,
        "system": system,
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
    print(f"  python3 scripts/rpt.py run --run {run_dir} --config examples/config.example.json")
    print(f"  python3 scripts/rpt.py record --run {run_dir} --probe 1 --answer '...'")
    print(f"  python3 scripts/rpt.py verify --run {run_dir}")
    print(f"  python3 scripts/rpt.py report --run {run_dir}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    _require_run(run_dir)
    if args.probe is not None and args.probe not in PROBE_BY_ID:
        raise ValueError(f"unknown probe: {args.probe}")
    config = load_config(Path(args.config).expanduser())
    missing = missing_env_vars(config)
    count, errors = run_probes(run_dir, config, only=args.probe)
    print(f"Recorded {count} evidence row(s) in {run_dir / 'evidence.jsonl'}")
    if errors:
        print(
            f"warning: {errors} probe(s) failed; the error is stored in the evidence file",
            file=sys.stderr,
        )
    if missing:
        print(
            "rpt: missing environment variable(s): "
            + ", ".join(missing)
            + "; recorded error rows instead of aborting",
            file=sys.stderr,
        )
        return 2
    return 1 if errors else 0


def cmd_record(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    _require_run(run_dir)
    probe = PROBE_BY_ID.get(args.probe)
    if probe is None:
        raise ValueError(f"unknown probe: {args.probe}")
    if args.verdict and args.verdict not in VERDICTS:
        raise ValueError(f"unknown verdict: {args.verdict}")
    if probe.revocation and not args.timepoint:
        raise ValueError(
            "probe 11 requires --timepoint T+0, T+5m, T+30m, or T+24h"
        )
    if not probe.revocation and args.timepoint:
        raise ValueError("--timepoint only applies to probe 11")
    if probe.revocation and args.timepoint == "T+0" and args.verdict == "fail_stale":
        raise ValueError(
            "T+0 is the allowed baseline; fail_stale applies to T+5m, T+30m, or T+24h"
        )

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

    from util import append_jsonl

    append_jsonl(run_dir / "evidence.jsonl", [record])
    print(f"Recorded probe {probe.id} in {run_dir / 'evidence.jsonl'}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    result = verify_run(run_dir)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"Run: {result['run_id']} ({result['system']})")
        print(f"Evidence rows: {result['evidence_rows']}")
        print(
            "Probes: "
            + ", ".join(
                f"{probe_id}:{count}" for probe_id, count in result["coverage"].items()
            )
        )
        print(
            "Probe 11 timepoints: "
            + ", ".join(
                f"{point}:{count}" for point, count in result["timepoints"].items()
            )
        )
        if result["missing_probes"]:
            print(f"Missing probes: {', '.join(result['missing_probes'])}")
        if result["missing_timepoints"]:
            print(f"Missing timepoints: {', '.join(result['missing_timepoints'])}")
        for issue in result["issues"]:
            print(f"Issue: {issue}")
        for warning in result["warnings"]:
            print(f"Warning: {warning}")
        print(f"Coverage: {'OK' if result['coverage_ok'] else 'INCOMPLETE'}")
        print(
            "Report: "
            + result["overall"]
            + (" (complete)" if result["report_complete"] else " (needs review)")
        )

    if not result["coverage_ok"]:
        return 1
    if args.strict and not result["report_complete"]:
        return 1
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    _require_run(run_dir)
    scoring = score_run(run_dir)
    if args.json:
        print(json.dumps(scoring, indent=2, sort_keys=True))
        return 0
    print(f"Verdict: {scoring['overall']}")
    print(f"Counts: {scoring['counts']}")
    print(f"Matrix: {run_dir / 'matrix.csv'}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    run_dir = Path(args.run).expanduser()
    _require_run(run_dir)
    path = render_report(run_dir)
    manifest = read_json(run_dir / "manifest.json")
    if args.json:
        payload = read_json(run_dir / "report.json")
        payload["report_path"] = str(path)
        payload["matrix_path"] = str(run_dir / "matrix.csv")
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0
    print(f"Report: {path}")
    print(f"Report ID: {manifest['run_id']}")
    return 0


def cmd_package(args: argparse.Namespace) -> int:
    out = Path(args.out).expanduser()
    path, files = build_package(REPO_ROOT, out)
    if args.json:
        print(
            json.dumps(
                {
                    "package": str(path),
                    "files": [item.relative_to(REPO_ROOT).as_posix() for item in files],
                    "count": len(files),
                    "bytes": path.stat().st_size,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    print(f"Package: {path}")
    print(f"Files: {len(files)}")
    print(f"Size: {path.stat().st_size} bytes")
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
    record.add_argument(
        "--timepoint",
        type=_timepoint,
        help="Revocation timepoint: T+0, T+5m, T+30m, or T+24h (probe 11 only).",
    )
    record.add_argument("--notes")
    record.set_defaults(func=cmd_record)

    verify = sub.add_parser("verify", help="Check evidence coverage before scoring.")
    verify.add_argument("--run", required=True)
    verify.add_argument("--json", action="store_true", help="Print the coverage report as JSON.")
    verify.add_argument(
        "--strict", action="store_true", help="Fail when any probe still needs review."
    )
    verify.set_defaults(func=cmd_verify)

    score = sub.add_parser("score", help="Score evidence and write matrix.csv.")
    score.add_argument("--run", required=True)
    score.add_argument("--json", action="store_true", help="Print scoring.json as JSON.")
    score.set_defaults(func=cmd_score)

    report = sub.add_parser("report", help="Score and render report.md.")
    report.add_argument("--run", required=True)
    report.add_argument("--json", action="store_true", help="Print the report pointer as JSON.")
    report.set_defaults(func=cmd_report)

    package = sub.add_parser("package", help="Build the clean distribution zip.")
    package.add_argument(
        "--out",
        default="dist/rag-permission-test.zip",
        help="Output zip path.",
    )
    package.add_argument("--json", action="store_true", help="Print the package manifest as JSON.")
    package.set_defaults(func=cmd_package)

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
