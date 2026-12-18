"""Distribution package tests."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from cli import REPO_ROOT, main  # noqa: E402
from packager import build_package  # noqa: E402


class PackageTests(unittest.TestCase):
    def test_package_is_clean_and_complete(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "rag-permission-test.zip"
            path, files = build_package(REPO_ROOT, out)
            self.assertTrue(path.is_file())
            self.assertGreater(len(files), 10)
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
            self.assertIn("SKILL.md", names)
            self.assertIn("README.md", names)
            self.assertIn("LICENSE.txt", names)
            self.assertIn("references/corpus-spec.md", names)
            self.assertIn("scripts/rpt.py", names)
            self.assertIn("scripts/demo.py", names)
            self.assertEqual(len(names), 27)
            self.assertNotIn("AGENSI.md", names)
            self.assertNotIn(".gitignore", names)
            self.assertFalse(any(name.startswith("assets/") for name in names))
            self.assertFalse(any(name.startswith("tests/") for name in names))
            self.assertFalse(any(name.startswith("runs/") for name in names))
            self.assertFalse(any(name.startswith(".git/") for name in names))
            self.assertFalse(any("__pycache__" in name for name in names))
            self.assertFalse(any(name.endswith(".pyc") for name in names))
            self.assertFalse(any(name.endswith("config.json") for name in names))
            self.assertNotIn(".env", names)
            self.assertNotIn(".kaggle/access_token", names)

    def test_package_cli_prints_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "package.zip"
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = main(["package", "--out", str(out), "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["count"], len(payload["files"]))
            self.assertTrue(Path(payload["package"]).is_file())


if __name__ == "__main__":
    unittest.main()
