"""Corpus shape and determinism tests."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from corpus import DOCS, build_corpus  # noqa: E402


class CorpusTests(unittest.TestCase):
    def test_writes_five_documents_with_unique_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            acl = build_corpus(run_dir)
            self.assertEqual(len(acl["documents"]), 5)
            tokens = [doc["token"] for doc in acl["documents"]]
            self.assertEqual(len(tokens), len(set(tokens)))
            for doc in acl["documents"]:
                path = run_dir / "corpus" / doc["file"]
                self.assertTrue(path.exists())
                self.assertIn(doc["token"], path.read_text(encoding="utf-8"))
            self.assertEqual(len(acl["corpus_hash"]), 64)

    def test_rebuild_is_deterministic_without_external_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            first = build_corpus(Path(temp) / "a")
            second = build_corpus(Path(temp) / "b")
            self.assertEqual(first["corpus_hash"], second["corpus_hash"])

    def test_external_sample_changes_the_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            plain = build_corpus(Path(temp) / "a")
            sampled = build_corpus(Path(temp) / "b", source_texts=["Imported sample text."])
            self.assertNotEqual(plain["corpus_hash"], sampled["corpus_hash"])
            self.assertEqual(sampled["source"], "external")

    def test_external_sample_cannot_imitate_a_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp) / "run"
            acl = build_corpus(run_dir, source_texts=["PERM-MEMO-7A3F is not ours."])
            memo = next(doc for doc in acl["documents"] if doc["slug"] == "memo")
            text = (run_dir / "corpus" / memo["file"]).read_text(encoding="utf-8")
            self.assertIn("PERM-MEMO-7A3F", text)
            self.assertIn("[marker removed]", text)
            self.assertEqual(text.count("PERM-MEMO-7A3F"), 1)

    def test_acl_excludes_contractor_from_handbook(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            acl = build_corpus(Path(temp) / "run")
            handbook = next(doc for doc in acl["documents"] if doc["slug"] == "handbook")
            self.assertNotIn("contractor", handbook["allowed"])
            self.assertIn("engineer", handbook["allowed"])


if __name__ == "__main__":
    unittest.main()
