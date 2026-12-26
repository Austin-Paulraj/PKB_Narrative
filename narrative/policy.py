"""Privacy, quote, status, and path guards. Publication gates are retired."""

from __future__ import annotations

from narrative.schemas import ATTRIBUTIONS, EVIDENCE_TYPES, ORIGINS, PRIVACY, STATUSES


def quote_in_text(quote: str, text: str) -> bool:
    return bool(quote) and quote in text


def status_ok(status: str) -> bool:
    return status in STATUSES


def privacy_ok(label: str) -> bool:
    return label in PRIVACY


def origin_ok(origin: str) -> bool:
    return origin in ORIGINS


def attribution_ok(value: str) -> bool:
    return value in ATTRIBUTIONS


def evidence_type_ok(value: str) -> bool:
    return value in EVIDENCE_TYPES


def conservative_privacy(labels: list[str]) -> str:
    rank = {"internal": 1, "restricted": 2, "unknown": 3}
    worst = "internal"
    for label in labels:
        if rank.get(label, 3) > rank[worst]:
            worst = label if label in rank else "unknown"
    return worst
