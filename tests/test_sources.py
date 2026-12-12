"""Local source tests. Kaggle is exercised manually with a real dataset."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from sources import load_source  # noqa: E402


class SourceTests(unittest.TestCase):
    def test_synthetic_returns_none(self) -> None:
        self.assertIsNone(load_source("synthetic"))

    def test_local_reads_text_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "one.md").write_text("first sample", encoding="utf-8")
            (path / "two.txt").write_text("second sample", encoding="utf-8")
            (path / "ignore.bin").write_bytes(b"\x00")
            samples = load_source(f"local:{path}")
            self.assertEqual(len(samples), 2)
            self.assertIn("first sample", samples)

    def test_unknown_source_raises(self) -> None:
        with self.assertRaises(ValueError):
            load_source("unknown")


if __name__ == "__main__":
    unittest.main()
