"""Resolve model tag strings to canonical taxonomy skills."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

try:
    from rapidfuzz.fuzz import ratio
except ImportError:  # Keep the evaluator usable in offline Python environments.
    from difflib import SequenceMatcher

    def ratio(left: str, right: str) -> float:
        return 100.0 * SequenceMatcher(None, left, right, autojunk=False).ratio()


FUZZY_THRESHOLD = 90.0


def normalize_label(value: str) -> str:
    """Normalize case and punctuation for exact comparisons."""
    normalized = unicodedata.normalize("NFKC", value).casefold().strip()
    return " ".join(re.findall(r"[\w]+", normalized, flags=re.UNICODE))


def _resolve_one(tag: str, taxonomy: dict[str, Any]) -> dict[str, Any]:
    skills = taxonomy["skills"]
    canonical = {normalize_label(skill): skill for skill in skills}
    synonyms = {
        normalize_label(alias): target for alias, target in taxonomy.get("synonyms", {}).items()
    }
    key = normalize_label(tag)

    if key in synonyms:
        return {"raw_tag": tag, "canonical": synonyms[key], "method": "synonym"}
    if key in canonical:
        return {"raw_tag": tag, "canonical": canonical[key], "method": "exact"}

    ranked = sorted(
        ((ratio(key, normalize_label(skill)), skill) for skill in skills),
        key=lambda item: item[0],
        reverse=True,
    )
    if ranked and ranked[0][0] >= FUZZY_THRESHOLD:
        # Avoid guessing if multiple taxonomy entries are equally plausible.
        if len(ranked) == 1 or ranked[0][0] > ranked[1][0]:
            return {"raw_tag": tag, "canonical": ranked[0][1], "method": "fuzzy"}

    return {"raw_tag": tag, "canonical": None, "method": "unmatched"}


def resolve_tags(jds: list[dict[str, Any]], taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    """Add per-tag resolution details to each job record.

    Unknown predictions retain their original text and are later counted as
    false positives. Their resolution method is ``unmatched``.
    """
    resolved: list[dict[str, Any]] = []
    for job in jds:
        item = dict(job)
        item["resolution_details"] = [
            _resolve_one(tag, taxonomy) for tag in job["predicted_tags"]
        ]
        resolved.append(item)
    return resolved

