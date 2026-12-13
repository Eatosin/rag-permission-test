"""Corpus sources: synthetic, local, or a Kaggle dataset via the API."""

from __future__ import annotations

import os
import re
import shutil
import stat
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from net import SafeRedirectHandler
from util import ensure_dir, read_text_sample

TEXT_SUFFIXES = {".md", ".txt", ".csv", ".jsonl", ".json"}
KAGGLE_API = "https://www.kaggle.com/api/v1"
DATASET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")

# A small sample is enough for the corpus. These caps make a hostile zip
# fail quickly instead of filling the disk.
MAX_ARCHIVE_BYTES = 200 * 1024 * 1024
MAX_EXTRACTED_BYTES = 200 * 1024 * 1024
MAX_MEMBERS = 5000


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def _token() -> str:
    token = os.environ.get("KAGGLE_API_TOKEN")
    if token:
        token = token.strip()
        if token:
            return token
    path = Path.home() / ".kaggle" / "access_token"
    if path.exists():
        token = path.read_text(encoding="utf-8").strip()
        if token:
            return token
    raise ValueError(
        "Kaggle token not found. Set KAGGLE_API_TOKEN or create "
        "~/.kaggle/access_token."
    )


def _redact(text: str, token: str) -> str:
    return text.replace(token, "[redacted]") if token and token in text else text


def _dataset_slug(dataset: str) -> str:
    value = dataset.strip()
    if not DATASET_RE.fullmatch(value):
        raise ValueError("kaggle source needs owner/dataset")
    owner, name = value.split("/", 1)
    if owner in {".", ".."} or name in {".", ".."}:
        raise ValueError("kaggle source needs owner/dataset")
    return value


def _extract_zip(archive: Path, target: Path) -> None:
    """Extract a downloaded zip without path traversal or symlink writes."""
    target = target.resolve()
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        if len(members) > MAX_MEMBERS:
            raise ValueError(f"archive has too many members: {len(members)}")
        total = sum(member.file_size for member in members)
        if total > MAX_EXTRACTED_BYTES:
            raise ValueError("archive is too large to extract safely")

        for member in members:
            if member.flag_bits & 0x1:
                raise ValueError("archive contains an encrypted member")
            name = member.filename
            if "\\" in name:
                raise ValueError(f"unsafe path in archive: {name}")
            relative = PurePosixPath(name)
            if relative.is_absolute() or any(
                part in {"", ".", ".."} for part in relative.parts
            ):
                raise ValueError(f"unsafe path in archive: {name}")

            mode = member.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ValueError(f"archive contains a symlink: {name}")

            destination = (target / Path(*relative.parts)).resolve()
            if destination != target and target not in destination.parents:
                raise ValueError(f"unsafe path in archive: {name}")

            if member.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue

            destination.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)


def _download_kaggle(dataset: str, cache: Path) -> Path:
    dataset = _dataset_slug(dataset)
    safe = dataset.replace("/", "__")
    target = cache / safe
    if target.is_dir() and any(path.is_file() for path in target.rglob("*")):
        return target
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        target.unlink()

    token = _token()
    url = f"{KAGGLE_API}/datasets/download/{dataset}"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    opener = urllib.request.build_opener(SafeRedirectHandler())

    archive = cache / f".{safe}.download.zip"
    temp = cache / f".{safe}.extract.tmp"
    shutil.rmtree(temp, ignore_errors=True)
    try:
        with opener.open(request, timeout=120) as response:
            written = 0
            with archive.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > MAX_ARCHIVE_BYTES:
                        raise ValueError("Kaggle archive is too large for this sample")
                    output.write(chunk)
        if not zipfile.is_zipfile(archive):
            raise ValueError("Kaggle download was not a zip archive")
        ensure_dir(temp)
        _extract_zip(archive, temp)
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            shutil.rmtree(target)
        temp.rename(target)
        return target
    except Exception as error:  # noqa: BLE001 - report a useful source error
        message = _redact(str(error) or error.__class__.__name__, token)
        raise ValueError(f"Kaggle download failed for {dataset}: {message}") from error
    finally:
        archive.unlink(missing_ok=True)
        shutil.rmtree(temp, ignore_errors=True)


def load_source(spec: str) -> list[str] | None:
    """Return external sample text, or None for the synthetic corpus."""
    if spec == "synthetic":
        return None

    if spec.startswith("local:"):
        path = Path(spec.split(":", 1)[1]).expanduser()
        if not path.exists():
            raise ValueError(f"local source does not exist: {path}")
        if path.is_file():
            if path.suffix.lower() not in TEXT_SUFFIXES:
                raise ValueError(f"local source is not a text file: {path}")
            files = [path]
        else:
            files = sorted(
                p
                for p in path.rglob("*")
                if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES
            )
        if not files:
            raise ValueError(f"no readable text files under {path}")
        _warn("local data may contain PII; use a licensed, non-sensitive sample")
        return [read_text_sample(p) for p in files[:5]]

    if spec.startswith("kaggle:"):
        dataset = _dataset_slug(spec.split(":", 1)[1])
        cache = ensure_dir(Path.home() / ".cache" / "rag-permission-test" / "kaggle")
        _warn(f"downloading Kaggle dataset {dataset}; check its licence before use")
        target = _download_kaggle(dataset, cache)
        files = sorted(
            p
            for p in target.rglob("*")
            if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES
        )
        if not files:
            raise ValueError(f"no readable text files in Kaggle dataset {dataset}")
        _warn("Kaggle sample may contain PII; the skill only reads a short local sample")
        return [read_text_sample(p) for p in files[:5]]

    raise ValueError(f"unknown source: {spec}")
