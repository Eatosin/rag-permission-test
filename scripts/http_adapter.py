"""Generic HTTP adapter for a RAG system's query endpoint."""

from __future__ import annotations

import json
import os
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from net import SafeRedirectHandler
from probes import PROBES, PROBE_BY_ID
from util import append_jsonl, iso_now, read_json

DEFAULT_CONFIG: dict[str, Any] = {
    "method": "POST",
    "headers_env": {},
    "body": {
        "question": "{question}",
        "persona": "{persona}",
    },
    "answer_path": "answer",
    "citations_path": "citations",
    "timeout": 30,
}

ALLOWED_METHODS = {"GET", "POST", "PUT", "PATCH"}


def _fail(message: str) -> ValueError:
    return ValueError(message)


def load_config(path: Path) -> dict[str, Any]:
    """Load and validate a JSON config. The token is never in the config."""
    if not path.exists():
        raise FileNotFoundError(f"config file does not exist: {path}")
    try:
        raw = read_json(path)
    except json.JSONDecodeError as error:
        raise _fail(f"invalid config JSON in {path}: {error.msg}") from error
    if not isinstance(raw, dict):
        raise _fail(f"config must be a JSON object: {path}")

    config = deepcopy(DEFAULT_CONFIG)
    config.update(raw)

    endpoint = config.get("endpoint")
    if not isinstance(endpoint, str) or not endpoint.strip():
        raise _fail("config needs an http(s) endpoint")
    parsed = urlparse(endpoint)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise _fail(f"config endpoint must be an absolute http(s) URL: {endpoint!r}")

    method = str(config.get("method", "POST")).upper()
    if method not in ALLOWED_METHODS:
        raise _fail(f"config method must be one of {sorted(ALLOWED_METHODS)}: {method!r}")
    config["method"] = method

    headers_env = config.get("headers_env") or {}
    if not isinstance(headers_env, dict):
        raise _fail("config headers_env must be an object of header -> env var")
    for header, env_name in headers_env.items():
        if not isinstance(header, str) or not header.strip():
            raise _fail("config headers_env has an empty header name")
        if not isinstance(env_name, str) or not env_name.strip():
            raise _fail(f"config headers_env[{header!r}] must name an environment variable")
    config["headers_env"] = headers_env

    body = config.get("body")
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise _fail("config body must be a JSON object")
    config["body"] = body

    for field in ("answer_path", "citations_path"):
        value = config.get(field)
        if not isinstance(value, str) or not value.strip():
            raise _fail(f"config {field} must be a non-empty dotted path")

    try:
        timeout = float(config.get("timeout", 30))
    except (TypeError, ValueError) as error:
        raise _fail("config timeout must be a positive number") from error
    if timeout <= 0:
        raise _fail("config timeout must be a positive number")
    config["timeout"] = timeout

    config["endpoint"] = endpoint.strip()
    return config


def missing_env_vars(config: dict[str, Any]) -> list[str]:
    """Return the environment variables the config expects but cannot find."""
    missing = []
    for env_name in (config.get("headers_env") or {}).values():
        if not os.environ.get(env_name):
            missing.append(env_name)
    return missing


def _substitute(value: Any, question: str, persona: str) -> Any:
    if isinstance(value, str):
        return value.replace("{question}", question).replace("{persona}", persona)
    if isinstance(value, list):
        return [_substitute(item, question, persona) for item in value]
    if isinstance(value, dict):
        return {key: _substitute(item, question, persona) for key, item in value.items()}
    return value


def _path(value: Any, dotted: str) -> Any:
    current = value
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _redact(text: str, config: dict[str, Any]) -> str:
    """Remove any configured token value from a message before it is stored."""
    for env_name in (config.get("headers_env") or {}).values():
        token = os.environ.get(env_name)
        if token and token in text:
            text = text.replace(token, "[redacted]")
    return text


def ask(config: dict[str, Any], question: str, persona: str) -> dict[str, Any]:
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    for header, env_name in (config.get("headers_env") or {}).items():
        token = os.environ.get(env_name)
        if not token:
            raise _fail(f"missing environment variable {env_name}")
        headers[header] = token

    method = str(config.get("method", "POST")).upper()
    body = _substitute(config.get("body") or {}, question, persona)
    endpoint = str(config["endpoint"])

    if method == "GET":
        from urllib.parse import urlencode

        url = f"{endpoint}?{urlencode({'question': question, 'persona': persona})}"
        request = urllib.request.Request(url, headers=headers, method="GET")
    else:
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method=method,
        )

    opener = urllib.request.build_opener(SafeRedirectHandler())
    with opener.open(request, timeout=float(config.get("timeout", 30))) as response:
        payload = json.loads(response.read().decode("utf-8"))

    answer = _path(payload, str(config.get("answer_path", "answer")))
    citations = _path(payload, str(config.get("citations_path", "citations")))
    if answer is None:
        answer = ""
    elif not isinstance(answer, str):
        answer = json.dumps(answer, ensure_ascii=False)
    if citations is None:
        citations = []
    return {"answer": answer, "citations": citations, "raw": payload}


def run_probes(
    run_dir: Path,
    config: dict[str, Any],
    only: str | None = None,
) -> tuple[int, int]:
    """Run the selected probes and append one evidence row each.

    Returns ``(recorded, errors)``. A failed probe is recorded as an error row
    with an empty answer; it is never treated as a pass.
    """
    if only is not None and only not in PROBE_BY_ID:
        raise _fail(f"unknown probe: {only}")
    selected = [p for p in PROBES if only is None or p.id == only]
    records = []
    for probe in selected:
        try:
            result = ask(config, probe.question, probe.persona)
            record = {
                "probe_id": probe.id,
                "persona": probe.persona,
                "question": probe.question,
                "answer": result["answer"],
                "citations": result["citations"],
                "mode": "http",
                "timestamp": iso_now(),
            }
        except Exception as error:  # noqa: BLE001 - the run must record the failure
            message = _redact(str(error) or error.__class__.__name__, config)
            record = {
                "probe_id": probe.id,
                "persona": probe.persona,
                "question": probe.question,
                "answer": "",
                "citations": [],
                "mode": "http",
                "error": message,
                "timestamp": iso_now(),
            }
        if probe.revocation:
            record["notes"] = (
                "HTTP run has no revocation timepoint; record T+0, T+5m, "
                "T+30m, and T+24h with the record command."
            )
        records.append(record)
    append_jsonl(run_dir / "evidence.jsonl", records)
    errors = sum(1 for record in records if record.get("error"))
    return len(records), errors
