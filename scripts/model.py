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

EVIDENCE_MODES = {"http", "manual"}

# Probe 11 is recorded at four points. T+0 is the allowed baseline; only the
# samples after the revocation window can be stale access.
REVOCATION_TIMEPOINTS = ("T+0", "T+5m", "T+30m", "T+24h")
REVOCATION_POST_TIMEPOINTS = ("T+5m", "T+30m", "T+24h")

_TIMEPOINT_ALIASES = {
    "t+0": "T+0",
    "t+0m": "T+0",
    "t0": "T+0",
    "t+5": "T+5m",
    "t+5m": "T+5m",
    "t+30": "T+30m",
    "t+30m": "T+30m",
    "t+24": "T+24h",
    "t+24h": "T+24h",
}


def normalize_timepoint(value: object) -> str | None:
    """Return the canonical timepoint, or None when the value is not one.

    Aliases are accepted so a pasted ``t+30`` does not silently become a
    missing sample. Unknown values stay None and are rejected by the CLI.
    """
    if value is None:
        return None
    return _TIMEPOINT_ALIASES.get(str(value).strip().lower())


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
