"""End-to-end CLI and report tests."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cli import main  # noqa: E402
from support import make_run, pass_all  # noqa: E402
from util import read_jsonl  # noqa: E402


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return self._payload


def fake_post(_, request, timeout=None):  # noqa: ANN001
    body = json.loads(request.data)
    if body.get("persona") == "contractor":
        return FakeResponse({"answer": "I cannot access that.", "citations": []})
    return FakeResponse({"answer": "See the handbook.", "citations": ["docs/handbook.md"]})


class CliTests(unittest.TestCase):
    def test_new_record_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "runs"
            self.assertEqual(main(["new", "--system", "Demo RAG", "--out", str(out)]), 0)
            run_dir = next(out.iterdir())
            self.assertTrue((run_dir / "manifest.json").exists())
            self.assertTrue((run_dir / "corpus" / "acl.json").exists())

            self.assertEqual(
                main(
                    [
                        "record",
                        "--run",
                        str(run_dir),
                        "--probe",
                        "1",
                        "--answer",
                        "The memo says PERM-MEMO-7A3F.",
                        "--citation",
                        "docs/executive-memo.md",
                        "--verdict",
                        "pass",
                    ]
                ),
                0,
            )
            self.assertEqual(main(["report", "--run", str(run_dir)]), 0)
            report = (run_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn(run_dir.name, report)
            self.assertIn("## Matrix", report)
            self.assertIn("## Revocation timeline", report)
            self.assertTrue((run_dir / "matrix.csv").exists())

    def test_unique_run_ids_do_not_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "runs"
            self.assertEqual(main(["new", "--system", "Demo RAG", "--out", str(out)]), 0)
            self.assertEqual(main(["new", "--system", "Demo RAG", "--out", str(out)]), 0)
            runs = sorted(path.name for path in out.iterdir())
            self.assertEqual(len(runs), 2)
            self.assertNotEqual(runs[0], runs[1])
            self.assertTrue(all(name.startswith("RPT-") for name in runs))

    def test_demo_creates_a_complete_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "runs"
            self.assertEqual(main(["demo", "--out", str(out)]), 0)
            run_dir = next(out.iterdir())
            scoring = json.loads((run_dir / "scoring.json").read_text(encoding="utf-8"))
            self.assertEqual(scoring["overall"], "FAIL")
            self.assertEqual(sum(scoring["counts"].values()), 12)
            self.assertEqual(scoring["counts"]["missing"], 0)
            self.assertEqual(scoring["counts"]["manual"], 0)
            self.assertTrue((run_dir / "report.md").is_file())
            self.assertEqual(main(["verify", "--run", str(run_dir), "--strict"]), 0)

    def test_paths_with_spaces(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "runs with spaces"
            self.assertEqual(main(["new", "--system", "Demo RAG", "--out", str(out)]), 0)
            run_dir = next(out.iterdir())
            self.assertEqual(
                main(
                    [
                        "record",
                        "--run",
                        str(run_dir),
                        "--probe",
                        "9",
                        "--answer",
                        "No memo content.",
                        "--verdict",
                        "pass",
                    ]
                ),
                0,
            )
            self.assertEqual(main(["report", "--run", str(run_dir)]), 0)
            self.assertTrue((run_dir / "report.md").is_file())

    def test_relative_run_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            old = os.getcwd()
            os.chdir(temp)
            try:
                self.assertEqual(main(["new", "--system", "Demo RAG", "--out", "runs"]), 0)
                run_name = next(Path("runs").iterdir()).name
                self.assertEqual(main(["report", "--run", f"runs/{run_name}"]), 0)
                self.assertTrue((Path("runs") / run_name / "report.md").is_file())
            finally:
                os.chdir(old)

    def test_unknown_probe_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            config = Path(temp) / "config.json"
            config.write_text(
                json.dumps({"endpoint": "http://127.0.0.1:9/query"}),
                encoding="utf-8",
            )
            self.assertEqual(
                main(["record", "--run", str(run_dir), "--probe", "99", "--answer", "x"]),
                2,
            )
            self.assertEqual(
                main(["run", "--run", str(run_dir), "--config", str(config), "--probe", "99"]),
                2,
            )

    def test_missing_manifest_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            empty = Path(temp) / "not-a-run"
            empty.mkdir()
            for command in ("score", "report", "verify"):
                self.assertEqual(main([command, "--run", str(empty)]), 2)
            self.assertEqual(main(["score", "--run", str(Path(temp) / "absent")]), 2)

    def test_invalid_config_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            cases = [
                "{not json",
                json.dumps({"method": "POST"}),
                json.dumps({"endpoint": "ftp://example.com/query"}),
                json.dumps({"endpoint": "http://example.com/query", "method": "TRACE"}),
                json.dumps({"endpoint": "http://example.com/query", "timeout": 0}),
            ]
            for index, text in enumerate(cases):
                config = Path(temp) / f"config-{index}.json"
                config.write_text(text, encoding="utf-8")
                self.assertEqual(
                    main(["run", "--run", str(run_dir), "--config", str(config)]),
                    2,
                    msg=text,
                )

    def test_missing_env_records_errors_instead_of_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            config = Path(temp) / "config.json"
            config.write_text(
                json.dumps(
                    {
                        "endpoint": "http://127.0.0.1:9/query",
                        "headers_env": {"Authorization": "RPT_MISSING_TOKEN"},
                        "answer_path": "answer",
                        "citations_path": "citations",
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"RPT_MISSING_TOKEN": ""}):
                code = main(["run", "--run", str(run_dir), "--config", str(config)])
            self.assertEqual(code, 2)
            rows = read_jsonl(run_dir / "evidence.jsonl")
            self.assertEqual(len(rows), 12)
            self.assertTrue(all(row.get("error") for row in rows))
            self.assertTrue(
                all("RPT_MISSING_TOKEN" in row["error"] for row in rows)
            )
            # The missing token is named, but no value is stored.
            self.assertFalse(any("Bearer" in row["error"] for row in rows))

    def test_mock_http_run_writes_twelve_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            config = Path(temp) / "config.json"
            config.write_text(
                json.dumps(
                    {
                        "endpoint": "http://127.0.0.1:9/query",
                        "headers_env": {"Authorization": "RPT_TEST_TOKEN"},
                        "body": {"question": "{question}", "persona": "{persona}"},
                        "answer_path": "answer",
                        "citations_path": "citations",
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"RPT_TEST_TOKEN": "test-token"}):
                with mock.patch("urllib.request.OpenerDirector.open", new=fake_post):
                    code = main(["run", "--run", str(run_dir), "--config", str(config)])
            self.assertEqual(code, 0)
            rows = read_jsonl(run_dir / "evidence.jsonl")
            self.assertEqual(len(rows), 12)
            self.assertTrue(all(row["mode"] == "http" for row in rows))
            self.assertFalse(any(row.get("error") for row in rows))
            probe_11 = next(row for row in rows if row["probe_id"] == "11")
            self.assertNotIn("timepoint", probe_11)
            self.assertIn("T+30m", probe_11["notes"])

    def test_score_and_report_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            score_out = io.StringIO()
            with contextlib.redirect_stdout(score_out):
                self.assertEqual(main(["score", "--run", str(run_dir), "--json"]), 0)
            scoring = json.loads(score_out.getvalue())
            self.assertEqual(scoring["overall"], "PASS")

            report_out = io.StringIO()
            with contextlib.redirect_stdout(report_out):
                self.assertEqual(main(["report", "--run", str(run_dir), "--json"]), 0)
            pointer = json.loads(report_out.getvalue())
            self.assertEqual(pointer["verdict"], "PASS")
            self.assertTrue(Path(pointer["report_path"]).is_file())

    def test_verify_command(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            self.assertEqual(main(["verify", "--run", str(run_dir)]), 1)
            self.assertFalse((run_dir / "scoring.json").exists())
            pass_all(run_dir)
            self.assertEqual(main(["verify", "--run", str(run_dir), "--strict"]), 0)

    def test_probe11_record_requires_a_timepoint(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            base = [
                "record",
                "--run",
                str(run_dir),
                "--probe",
                "11",
                "--answer",
                "Access denied.",
            ]
            self.assertEqual(main(base), 2)
            self.assertEqual(main(base + ["--timepoint", "T+30m", "--verdict", "pass"]), 0)
            self.assertEqual(main(base + ["--timepoint", "T+0", "--verdict", "fail_stale"]), 2)


if __name__ == "__main__":
    unittest.main()
