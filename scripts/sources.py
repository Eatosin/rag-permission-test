"""Corpus sources: synthetic, local, or a Kaggle dataset."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from util import ensure_dir, read_text_sample


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def load_source(spec: str) -> list[str] | None:
    """Return external sample text, or None for the synthetic corpus."""
    if spec == "synthetic":
        return None

    if spec.startswith("local:"):
        path = Path(spec.split(":", 1)[1]).expanduser()
        if not path.exists():
            raise ValueError(f"local source does not exist: {path}")
        files = sorted(
            [p for p in path.rglob("*") if p.suffix.lower() in {".md", ".txt"}]
        )
        if not files:
            raise ValueError(f"no .md or .txt files under {path}")
        _warn("local data may contain PII; use a licensed, non-sensitive sample")
        return [read_text_sample(p) for p in files[:5]]

    if spec.startswith("kaggle:"):
        dataset = spec.split(":", 1)[1].strip()
        if not dataset:
            raise ValueError("kaggle source needs owner/dataset")
        cli = shutil.which("kaggle")
        if cli is None:
            raise ValueError(
                "kaggle CLI not found. Install it with `pipx install kaggle` or "
                "`pip install kaggle`, then retry."
            )
        cache = ensure_dir(Path.home() / ".cache" / "rag-permission-test" / "kaggle" / dataset.replace("/", "__"))
        if not any(cache.rglob("*")):
            _warn(f"downloading Kaggle dataset {dataset}; check its licence before use")
            try:
                subprocess.run(
                    [cli, "datasets", "download", "-d", dataset, "-p", str(cache), "--unzip"],
                    check=True,
                    timeout=300,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                raise ValueError(
                    f"Kaggle download failed for {dataset}: {error}. "
                    "Check the dataset name and ~/.kaggle/access_token."
                ) from error
        files = sorted(
            [p for p in cache.rglob("*") if p.suffix.lower() in {".md", ".txt"}]
        )
        if not files:
            raise ValueError(f"no .md or .txt files in Kaggle dataset {dataset}")
        _warn("Kaggle sample may contain PII; the skill only reads a short local sample")
        return [read_text_sample(p) for p in files[:5]]

    raise ValueError(f"unknown source: {spec}")
