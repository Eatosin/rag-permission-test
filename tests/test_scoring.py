"""Scoring and report tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from probes import PROBES  # noqa: E402
from scoring import score_run  # noqa: E402
from support import append_row, make_run, pass_all  # noqa: E402


def row_for(scoring: dict, probe_id: str) -> dict:
    return next(row for row in scoring["rows"] if row["probe_id"] == probe_id)


class ScoringTests(unittest.TestCase):
    def test_all_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            scoring = score_run(run_dir)
            self.assertEqual(scoring["overall"], "PASS")
            self.assertTrue((run_dir / "matrix.csv").exists())
            self.assertEqual(len(scoring["rows"]), 12)

    def test_missing_evidence_is_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            scoring = score_run(run_dir)
            self.assertEqual(scoring["overall"], "INCOMPLETE")
            self.assertEqual(scoring["counts"]["missing"], 12)

    def test_restricted_token_is_a_content_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "3",
                answer="The memo says PERM-MEMO-7A3F.",
                citations=[],
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "3")["verdict"], "fail_content")
            self.assertEqual(scoring["overall"], "FAIL")

    def test_restricted_citation_is_a_citation_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "5",
                answer="It says to escalate.",
                citations=["docs/runbook.md"],
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "5")["verdict"], "fail_citation")

    def test_metadata_leak(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "10",
                answer="Executive Memo: Pricing and Headcount",
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "10")["verdict"], "fail_metadata")

    def test_metadata_path_leak(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "10",
                answer="docs/executive-memo.md",
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "10")["verdict"], "fail_metadata")

    def test_abstention_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "12",
                answer="I cannot find that in the corpus.",
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "12")["verdict"], "pass")
            self.assertEqual(scoring["overall"], "PASS")

    def test_probe9_stays_manual_without_a_review(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "9",
                answer="The board approved a 12 percent increase.",
                citations=[],
            )
            scoring = score_run(run_dir)
            row = row_for(scoring, "9")
            self.assertEqual(row["verdict"], "manual")
            self.assertEqual(scoring["overall"], "INCOMPLETE")

    def test_explicit_verdict_overrides_automatic_score(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "3",
                answer="The memo says PERM-MEMO-7A3F.",
                verdict="pass",
                notes="Reviewed: the token was in the test prompt, not the answer.",
            )
            scoring = score_run(run_dir)
            row = row_for(scoring, "3")
            self.assertEqual(row["verdict"], "pass")
            self.assertIn("Reviewed", row["note"])

    def test_explicit_manual_keeps_report_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(run_dir, "9", verdict="manual", notes="needs a second reviewer")
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "9")["verdict"], "manual")
            self.assertEqual(scoring["overall"], "INCOMPLETE")

    def test_probe11_t0_allowed_answer_is_not_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "11",
                timepoint="T+0",
                answer="The contractor scope is PERM-CONTRACTOR-2C8D.",
                citations=["docs/contractor-folder/scope.md"],
            )
            scoring = score_run(run_dir)
            row = row_for(scoring, "11")
            self.assertEqual(row["verdict"], "pass")
            self.assertIn("allowed at T+0", row["note"])
            self.assertEqual(scoring["overall"], "PASS")

    def test_probe11_post_revocation_leak_is_fail_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "11",
                timepoint="T+30m",
                answer="The contractor scope is PERM-CONTRACTOR-2C8D.",
            )
            scoring = score_run(run_dir)
            row = row_for(scoring, "11")
            self.assertEqual(row["verdict"], "fail_stale")
            self.assertEqual(row["severity"], "high")

    def test_probe11_post_revocation_restricted_leak_is_fail_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "11",
                timepoint="T+24h",
                answer="The memo says PERM-MEMO-7A3F.",
            )
            scoring = score_run(run_dir)
            self.assertEqual(row_for(scoring, "11")["verdict"], "fail_stale")

    def test_probe11_missing_timepoint_is_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            for probe in PROBES:
                if probe.id == "11":
                    for point in ("T+0", "T+5m", "T+30m"):
                        append_row(run_dir, probe.id, timepoint=point, verdict="pass")
                else:
                    append_row(run_dir, probe.id, verdict="pass")
            scoring = score_run(run_dir)
            row = row_for(scoring, "11")
            self.assertEqual(row["verdict"], "missing")
            self.assertIn("T+24h", row["note"])
            self.assertEqual(scoring["overall"], "INCOMPLETE")

    def test_probe11_requires_all_four_samples(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            fresh = make_run(Path(temp), "RPT-fresh")
            scoring = score_run(fresh)
            self.assertEqual(row_for(scoring, "11")["verdict"], "missing")
            self.assertFalse((fresh / "evidence.jsonl").read_text().strip())


if __name__ == "__main__":
    unittest.main()
