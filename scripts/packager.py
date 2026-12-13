"""Build a clean distribution zip for the Agensi listing."""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT_FILES = (
    "SKILL.md",
    "README.md",
    "AGENSI.md",
    "CHANGELOG.md",
    "SECURITY.md",
    "LICENSE",
    "pyproject.toml",
    ".gitignore",
)
ROOT_DIRS = ("references", "scripts", "examples", "assets")
EXCLUDED_PARTS = {
    ".git",
    ".github",
    ".dsh",
    "runs",
    "tests",
    "dist",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    "htmlcov",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_NAMES = {".DS_Store", "config.json", ".env"}


def _included(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return False
    if path.suffix in EXCLUDED_SUFFIXES:
        return False
    if path.name in EXCLUDED_NAMES or path.name.startswith(".env."):
        return False
    return True


def package_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ROOT_FILES:
        path = root / name
        if path.is_file() and _included(path, root):
            files.append(path)
    for name in ROOT_DIRS:
        directory = root / name
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*")):
            if path.is_file() and _included(path, root):
                files.append(path)
    return sorted(set(files), key=lambda path: path.relative_to(root).as_posix())


def build_package(root: Path, out: Path) -> tuple[Path, list[Path]]:
    root = root.resolve()
    out = out.expanduser().resolve()
    if not (root / "SKILL.md").is_file():
        raise ValueError(f"not a skill repository (missing SKILL.md): {root}")
    if out == root or out.is_dir():
        raise ValueError(f"package output must be a file path: {out}")

    files = package_files(root)
    if not files:
        raise ValueError("nothing to package")

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            relative = path.relative_to(root).as_posix()
            info = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o644 & 0xFFFF) << 16
            archive.writestr(info, path.read_bytes())
    return out, files
