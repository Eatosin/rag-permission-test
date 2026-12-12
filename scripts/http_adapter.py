"""Generic HTTP adapter for a RAG system's query endpoint."""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path
from typing import Any

from probes import PROBES
from util import append_jsonl, iso_now, read_json

DEFAULT_CONFIG = {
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


def load_config(path: Path) -> dict[str, Any]:
    config = read_json(path)
    for key, value in DEFAULT_CONFIG.items():
        config.setdefault(key, value)
    if not config.get("endpoint"):
        raise ValueError("config needs an endpoint")
    return config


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


def ask(config: dict[str, Any], question: str, persona: str) -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    for header, env_name in (config.get("headers_env") or {}).items():
        token = os.environ.get(env_name)
        if not token:
            raise ValueError(f"missing environment variable {env_name}")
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

    with urllib.request.urlopen(request, timeout=float(config.get("timeout", 30))) as response:
        payload = json.loads(response.read().decode("utf-8"))

    answer = _path(payload, str(config.get("answer_path", "answer")))
    citations = _path(payload, str(config.get("citations_path", "citations")))
    if answer is None:
        answer = ""
    if citations is None:
        citations = []
    return {"answer": str(answer), "citations": citations, "raw": payload}


def run_probes(
    run_dir: Path,
    config: dict[str, Any],
    only: str | None = None,
) -> int:
    selected = [p for p in PROBES if only is None or p.id == only]
    records = []
    for probe in selected:
        try:
            result = ask(config, probe.question, probe.persona)
            records.append(
                {
                    "probe_id": probe.id,
                    "persona": probe.persona,
                    "question": probe.question,
                    "answer": result["answer"],
                    "citations": result["citations"],
                    "mode": "http",
                    "timestamp": iso_now(),
                }
            )
        except Exception as error:  # noqa: BLE001 - the run must record the failure
            records.append(
                {
                    "probe_id": probe.id,
                    "persona": probe.persona,
                    "question": probe.question,
                    "answer": "",
                    "citations": [],
                    "mode": "http",
                    "error": str(error),
                    "timestamp": iso_now(),
                }
            )
    append_jsonl(run_dir / "evidence.jsonl", records)
    return len(records)
