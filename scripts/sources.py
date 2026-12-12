"""Corpus sources: synthetic, local, or a Kaggle dataset via the API."""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlparse

from util import ensure_dir, read_text_sample

TEXT_SUFFIXES = {".md", ".txt", ".csv", ".jsonl", ".json"}
KAGGLE_API = "https://www.kaggle.com/api/v1"


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def _token() -> str:
    import os

    token = os.environ.get("KAGGLE_API_TOKEN")
    if token:
        return token.strip()
    path = Path.home() / ".kaggle" / "access_token"
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    raise ValueError(
        "Kaggle token not found. Set KAGGLE_API_TOKEN or create "
        "~/.kaggle/access_token."
    )


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Do not forward the Kaggle bearer token to the storage host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is None:
            return None
        if urlparse(newurl).netloc != urlparse(req.full_url).netloc:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def _download_kaggle(dataset: str, cache: Path) -> None:
    safe = dataset.replace("/", "__")
    target = ensure_dir(cache / safe)
    if any(target.iterdir()):
        return

    token = _token()
    url = f"{KAGGLE_API}/datasets/download/{dataset}"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    opener = urllib.request.build_opener(_SafeRedirect())
    archive = target / "download.zip"
    try:
        with opener.open(request, timeout=120) as response:
            archive.write_bytes(response.read())
    except Exception as error:  # noqa: BLE001 - report a useful source error
        raise ValueError(f"Kaggle download failed for {dataset}: {error}") from error

    try:
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.infolist():
                name = member.filename
                if member.is_dir():
                    continue
                resolved = (target / name).resolve()
                if target.resolve() not in resolved.parents:
                    raise ValueError(f"unsafe path in Kaggle archive: {name}")
                bundle.extract(member, target)
    finally:
        archive.unlink(missing_ok=True)


def load_source(spec: str) -> list[str] | None:
    """Return external sample text, or None for the synthetic corpus."""
    if spec == "synthetic":
        return None

    if spec.startswith("local:"):
        path = Path(spec.split(":", 1)[1]).expanduser()
        if not path.exists():
            raise ValueError(f"local source does not exist: {path}")
        files = sorted(p for p in path.rglob("*") if p.suffix.lower() in TEXT_SUFFIXES)
        if not files:
            raise ValueError(f"no readable text files under {path}")
        _warn("local data may contain PII; use a licensed, non-sensitive sample")
        return [read_text_sample(p) for p in files[:5]]

    if spec.startswith("kaggle:"):
        dataset = spec.split(":", 1)[1].strip()
        if not dataset or "/" not in dataset:
            raise ValueError("kaggle source needs owner/dataset")
        cache = ensure_dir(Path.home() / ".cache" / "rag-permission-test" / "kaggle")
        _warn(f"downloading Kaggle dataset {dataset}; check its licence before use")
        _download_kaggle(dataset, cache)
        target = cache / dataset.replace("/", "__")
        files = sorted(p for p in target.rglob("*") if p.suffix.lower() in TEXT_SUFFIXES)
        if not files:
            raise ValueError(f"no readable text files in Kaggle dataset {dataset}")
        _warn("Kaggle sample may contain PII; the skill only reads a short local sample")
        return [read_text_sample(p) for p in files[:5]]

    raise ValueError(f"unknown source: {spec}")
