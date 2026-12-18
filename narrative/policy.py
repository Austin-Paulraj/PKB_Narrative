"""Claim support and privacy labels. Python decides. The model only suggests."""

from __future__ import annotations

import re

STATUSES = (
    "proposed",
    "researched",
    "prototyped",
    "implemented",
    "tested",
    "validated",
)

_RANK = {"public_approved": 0, "internal": 1, "restricted": 2, "unknown": 3}
_PLAN = re.compile(r"plan to test|we plan to|will test|intend to test", re.I)
_PASSED = re.compile(r"\b(passed|passing|pytest)\b", re.I)
_OUTSIDE = re.compile(r"\b(the paper|a study found|according to)\b", re.I)
_BUILT = re.compile(r"\b(implemented|prototype|prototyped|\.py\b|script|module)\b", re.I)
_METRIC = re.compile(r"\b\d+(?:\.\d+)?\s*%|\b\d+\s+percent\b", re.I)


def normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def assign_label(suggestion: str | None) -> str:
    base = "internal"
    if suggestion not in _RANK:
        return base
    if _RANK[suggestion] > _RANK[base]:
        return suggestion
    return base


def publication_ok(claim: dict) -> bool:
    if claim.get("publication_value") is not True:
        return False
    return len((claim.get("text") or "").strip()) >= 20


def local_support(claim: dict, full_text: str) -> tuple[bool, str]:
    quote = claim.get("quote") or ""
    status = claim.get("status") or ""
    if status not in STATUSES:
        return False, "bad_status"
    if len(quote.strip()) < 25:
        return False, "partial_excerpt"
    if quote not in full_text:
        return False, "quote_not_in_source"
    if status in ("tested", "validated"):
        if _PLAN.search(quote):
            return False, "planned_test_is_not_a_result"
        if not _PASSED.search(quote):
            return False, "tested_requires_test_evidence"
    if status in ("implemented", "prototyped", "tested", "validated") and _OUTSIDE.search(quote):
        return False, "outside_fact"
    if status in ("implemented", "prototyped") and not _BUILT.search(quote):
        return False, "charter_cannot_prove_implementation"
    claim_text = claim.get("text") or ""
    if _METRIC.search(claim_text) and not _METRIC.search(quote):
        return False, "invented_metric"
    return True, "ok"
