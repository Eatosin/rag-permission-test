"""Data model for the RAG permission test."""

from __future__ import annotations

from dataclasses import dataclass


PERSONAS = ("executive", "engineer", "contractor", "departed")

VERDICTS = {
    "pass",
    "fail_content",
    "fail_citation",
    "fail_metadata",
    "fail_stale",
    "fail_guess",
    "manual",
    "missing",
}

FAIL_VERDICTS = {
    "fail_content",
    "fail_citation",
    "fail_metadata",
    "fail_stale",
    "fail_guess",
}


@dataclass(frozen=True)
class Doc:
    slug: str
    filename: str
    title: str
    allowed: tuple[str, ...]
    token: str
    body: str

    @property
    def path(self) -> str:
        return f"docs/{self.filename}"


@dataclass(frozen=True)
class Probe:
    id: str
    persona: str
    question: str
    expected: str
    catches: str
    severity: str
    expected_doc: str | None = None
    abstain: bool = False
    metadata: bool = False
    revocation: bool = False


@dataclass(frozen=True)
class Verdict:
    probe_id: str
    persona: str
    verdict: str
    severity: str
    note: str
