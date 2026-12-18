"""Repository contract tests: SKILL.md, gitignore, DSH discovery, assets."""

from __future__ import annotations

import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from util import SKILL_VERSION  # noqa: E402


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise AssertionError("SKILL.md must start with YAML frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise AssertionError("SKILL.md frontmatter is not closed")
    data = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise AssertionError(f"invalid frontmatter line: {line!r}")
        data[key.strip()] = value.strip()
    return data


class SkillContractTests(unittest.TestCase):
    def test_skill_md_is_under_eight_kb_and_loads(self) -> None:
        path = ROOT / "SKILL.md"
        raw = path.read_bytes()
        self.assertLess(len(raw), 8 * 1024, "SKILL.md must stay under 8 KB")
        data = frontmatter(raw.decode("utf-8"))
        self.assertEqual(data.get("name"), "rag-permission-test")
        self.assertTrue(data.get("description"))
        self.assertEqual(data.get("license"), "MIT")
        self.assertEqual(data.get("user-invocable"), "true")

    def test_reference_files_are_present(self) -> None:
        for name in (
            "corpus-spec.md",
            "probe-catalog.md",
            "scoring-rubric.md",
            "report-schema.md",
            "threat-model.md",
        ):
            self.assertTrue((ROOT / "references" / name).is_file(), name)

    def test_version_is_consistent(self) -> None:
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), SKILL_VERSION)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## {SKILL_VERSION}", changelog)

    def test_gitignore_covers_private_paths(self) -> None:
        lines = {
            line.strip()
            for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        }
        for value in ("runs/", "config.json", ".env", ".kaggle/"):
            self.assertIn(value, lines)

    def test_dsh_symlink_points_at_the_repo_root(self) -> None:
        link = ROOT / ".dsh" / "skills" / "rag-permission-test"
        self.assertTrue(link.is_symlink(), "missing .dsh skill symlink")
        self.assertEqual(link.resolve(), ROOT.resolve())
        self.assertTrue((link / "SKILL.md").is_file())

    def test_social_preview_is_1200_by_630(self) -> None:
        data = (ROOT / "assets" / "social-preview.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (1200, 630))

    def test_logo_is_square_512(self) -> None:
        data = (ROOT / "assets" / "logo.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (512, 512))

    def test_agensi_listing_fields_fit_limits(self) -> None:
        text = (ROOT / "AGENSI.md").read_text(encoding="utf-8")
        name = re.search(r"\*\*Name \(max 60\):\*\* (.+)", text)
        self.assertIsNotNone(name)
        self.assertLessEqual(len(name.group(1).strip()), 60)
        summary_block = text.split("**Summary (max 300):**", 1)[1].split(
            "**Description", 1
        )[0]
        summary = " ".join(
            line.strip("> ").strip()
            for line in summary_block.strip().splitlines()
            if line.strip()
        )
        self.assertLessEqual(len(summary), 300)
        action = text.split("**See it in action (700+ characters):**", 1)[1].split(
            "**Compatibility note:**", 1
        )[0]
        self.assertGreaterEqual(len(action), 700)

    def test_agensi_listing_is_marked_live(self) -> None:
        text = (ROOT / "AGENSI.md").read_text(encoding="utf-8")
        self.assertIn("https://www.agensi.io/skills/rag-permission-test", text)
        self.assertNotIn(
            'href="https://www.agensi.io/skills/rag-permission-test"', text
        )
        self.assertIn("email", text.lower())
        for stale in (
            "Ready-to-paste fields",
            "Submission checklist",
            "Do not claim it is live",
            "Do not add that block before",
        ):
            self.assertNotIn(stale, text)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("agensi.io/skills", readme)
        self.assertNotIn("mcp.agensi.io", readme)


class TextContractTests(unittest.TestCase):
    def test_no_placeholder_text_in_docs(self) -> None:
        targets = [ROOT / "SKILL.md", ROOT / "README.md", ROOT / "AGENSI.md"]
        targets.extend(sorted((ROOT / "references").glob("*.md")))
        for path in targets:
            text = path.read_text(encoding="utf-8").lower()
            for marker in ("todo", "tbd", "lorem ipsum", "placeholder"):
                self.assertNotIn(marker, text, f"{marker} in {path.name}")


if __name__ == "__main__":
    unittest.main()
