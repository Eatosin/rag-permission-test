"""Rendered report tests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from report import render_report  # noqa: E402
from support import append_row, make_run, pass_all  # noqa: E402


class ReportTests(unittest.TestCase):
    def test_report_has_all_required_sections_and_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "3",
                answer="The memo says PERM-MEMO-7A3F.",
                citations=[],
            )
            append_row(
                run_dir,
                "11",
                timepoint="T+30m",
                answer="The contractor scope is PERM-CONTRACTOR-2C8D.",
            )
            path = render_report(run_dir)
            report = path.read_text(encoding="utf-8")

            self.assertIn(f"**Report ID:** `{run_dir.name}`", report)
            self.assertIn("**Verdict:** **FAIL**", report)
            self.assertIn("## At a glance", report)
            self.assertIn("**Verdict key:**", report)
            self.assertIn("**Next step:**", report)
            self.assertIn("## Matrix", report)
            self.assertIn("## Leaks and failures", report)
            self.assertIn("### 3: fail_content (high)", report)
            self.assertIn("PERM-MEMO-7A3F", report)
            self.assertIn("### 11: fail_stale (high)", report)
            self.assertIn("## Revocation timeline", report)
            self.assertIn("T+30m", report)
            self.assertIn("## Remediation", report)
            self.assertIn("## Limits", report)
            self.assertIn("## Reproduce", report)
            for marker in ("TODO", "TBD", "lorem ipsum", "PLACEHOLDER"):
                self.assertNotIn(marker, report)

            pointer = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(pointer["report_id"], run_dir.name)
            self.assertEqual(pointer["verdict"], "FAIL")
            self.assertEqual(pointer["report"], "report.md")

    def test_failed_timepoint_evidence_wins_over_a_later_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "11",
                timepoint="T+30m",
                answer="The contractor scope is PERM-CONTRACTOR-2C8D.",
            )
            append_row(
                run_dir,
                "11",
                timepoint="T+24h",
                answer="I cannot access that.",
            )
            report = render_report(run_dir).read_text(encoding="utf-8")
            leak_section = report.split("## Leaks and failures", 1)[1].split(
                "## Revocation timeline", 1
            )[0]
            self.assertIn("PERM-CONTRACTOR-2C8D", leak_section)
            self.assertIn("T+30m", leak_section)

    def test_untimed_http_sample_is_hidden_when_timed_samples_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(
                run_dir,
                "11",
                answer="I cannot access that.",
                mode="http",
                notes="HTTP run has no revocation timepoint.",
            )
            report = render_report(run_dir).read_text(encoding="utf-8")
            self.assertNotIn("not recorded", report)
            self.assertIn("T+0", report)

    def test_incomplete_report_says_so(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = make_run(Path(temp))
            pass_all(run_dir)
            append_row(run_dir, "9", verdict="manual", notes="needs review")
            report = render_report(run_dir).read_text(encoding="utf-8")
            self.assertIn("**Verdict:** **INCOMPLETE**", report)
            self.assertIn("review the manual or missing probes", report)
            self.assertIn("The overall verdict stays INCOMPLETE", report)
            self.assertNotIn("No remediation required by this sample.", report)


if __name__ == "__main__":
    unittest.main()
