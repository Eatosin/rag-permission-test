"""End-to-end CLI and report tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from cli import main  # noqa: E402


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
            self.assertEqual(
                main(["report", "--run", str(run_dir)]),
                0,
            )
            report = (run_dir / "report.md").read_text(encoding="utf-8")
            self.assertIn(run_dir.name, report)
            self.assertIn("## Matrix", report)
            self.assertTrue((run_dir / "matrix.csv").exists())


if __name__ == "__main__":
    unittest.main()
