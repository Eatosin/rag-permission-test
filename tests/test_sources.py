"""Source, redirect, and archive-safety tests. No external network."""

from __future__ import annotations

import io
import json
import os
import stat
import sys
import tempfile
import unittest
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from net import SafeRedirectHandler  # noqa: E402
from sources import (  # noqa: E402
    _dataset_slug,
    _download_kaggle,
    _extract_zip,
    _token,
    load_source,
)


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

    def test_local_reads_a_single_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.md"
            path.write_text("one sample", encoding="utf-8")
            self.assertEqual(load_source(f"local:{path}"), ["one sample"])

    def test_unknown_source_raises(self) -> None:
        with self.assertRaises(ValueError):
            load_source("unknown")

    def test_invalid_kaggle_slug_raises(self) -> None:
        for value in ("", "owner", "../owner/data", "owner/../data", "a/b/c"):
            with self.assertRaises(ValueError):
                _dataset_slug(value)

    def test_token_env_and_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            kaggle = home / ".kaggle"
            kaggle.mkdir()
            (kaggle / "access_token").write_text("file-token\n", encoding="utf-8")
            with mock.patch("pathlib.Path.home", return_value=home):
                self.assertEqual(_token(), "file-token")
            with mock.patch.dict(os.environ, {"KAGGLE_API_TOKEN": "env-token"}):
                self.assertEqual(_token(), "env-token")

    def test_missing_kaggle_token_raises_a_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch("pathlib.Path.home", return_value=Path(temp)):
                with mock.patch.dict(os.environ, {}, clear=True):
                    with self.assertRaises(ValueError) as raised:
                        _token()
            self.assertIn("KAGGLE_API_TOKEN", str(raised.exception))
            self.assertIn("access_token", str(raised.exception))

    def test_kaggle_error_redacts_the_token(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            cache = Path(temp) / "cache"
            cache.mkdir()
            opener = mock.Mock()
            opener.open.side_effect = ValueError("request failed for secret-token")
            with mock.patch.dict(os.environ, {"KAGGLE_API_TOKEN": "secret-token"}):
                with mock.patch(
                    "sources.urllib.request.build_opener", return_value=opener
                ):
                    with self.assertRaises(ValueError) as raised:
                        _download_kaggle("owner/dataset", cache)
            self.assertNotIn("secret-token", str(raised.exception))
            self.assertIn("[redacted]", str(raised.exception))

    def test_kaggle_download_extracts_a_small_zip(self) -> None:
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            archive.writestr("data/sample.txt", "external sample text")
        data = payload.getvalue()

        class Response:
            def __init__(self) -> None:
                self.buffer = io.BytesIO(data)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, size: int = -1) -> bytes:
                return self.buffer.read(size)

        opener = mock.Mock()
        opener.open.return_value = Response()
        with tempfile.TemporaryDirectory() as temp:
            cache = Path(temp) / "cache"
            cache.mkdir()
            with mock.patch.dict(os.environ, {"KAGGLE_API_TOKEN": "secret-token"}):
                with mock.patch(
                    "sources.urllib.request.build_opener", return_value=opener
                ):
                    target = _download_kaggle("owner/dataset", cache)
            self.assertTrue((target / "data" / "sample.txt").is_file())
            self.assertFalse(any(target.glob("*.zip")))

    def test_zip_slip_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "evil.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("../escape.txt", "bad")
            target = root / "target"
            target.mkdir()
            with self.assertRaises(ValueError):
                _extract_zip(archive, target)
            self.assertFalse((root / "escape.txt").exists())

    def test_absolute_zip_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "evil.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("/tmp/escaped.txt", "bad")
            target = root / "target"
            target.mkdir()
            with self.assertRaises(ValueError):
                _extract_zip(archive, target)

    def test_zip_symlink_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "evil.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                info = zipfile.ZipInfo("link")
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                bundle.writestr(info, "target")
            target = root / "target"
            target.mkdir()
            with self.assertRaises(ValueError):
                _extract_zip(archive, target)


class RedirectTests(unittest.TestCase):
    def test_cross_host_redirect_strips_auth_and_cookies(self) -> None:
        request = urllib.request.Request(
            "https://api.example.com/query",
            headers={"Authorization": "Bearer secret", "Cookie": "session=1"},
        )
        redirected = SafeRedirectHandler().redirect_request(
            request, None, 302, "Found", {}, "https://storage.example.com/file"
        )
        self.assertIsNotNone(redirected)
        lowered = {key.lower() for key in redirected.headers}
        self.assertNotIn("authorization", lowered)
        self.assertNotIn("cookie", lowered)

    def test_same_host_redirect_keeps_auth(self) -> None:
        request = urllib.request.Request(
            "https://api.example.com/query",
            headers={"Authorization": "Bearer secret"},
        )
        redirected = SafeRedirectHandler().redirect_request(
            request, None, 302, "Found", {}, "https://api.example.com/next"
        )
        self.assertIsNotNone(redirected)
        lowered = {key.lower() for key in redirected.headers}
        self.assertIn("authorization", lowered)


class JsonTests(unittest.TestCase):
    def test_example_config_is_valid_json(self) -> None:
        path = Path(__file__).resolve().parent.parent / "examples" / "config.example.json"
        self.assertIsInstance(json.loads(path.read_text(encoding="utf-8")), dict)


if __name__ == "__main__":
    unittest.main()
