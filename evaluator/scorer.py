"""Per-job and macro-averaged tag scoring."""

from __future__ import annotations

from collections import Counter
from typing import Any

from .matcher import normalize_label


def _ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _deduplicate_predictions(details: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    predictions: dict[str, dict[str, Any]] = {}
    for detail in details:
        canonical = detail.get("canonical")
        raw_tag = detail["raw_tag"]
        key = normalize_label(canonical if canonical is not None else raw_tag)
        if key and key not in predictions:
            predictions[key] = {
                "tag": canonical if canonical is not None else raw_tag,
                "canonical": canonical,
                "method": detail.get("method", "unmatched"),
            }
    return predictions


def score_all(
    resolved_jds: list[dict[str, Any]], ground_truth: list[dict[str, Any]]
) -> dict[str, Any]:
    """Score required tags; optional tags are ignored whether predicted or missed."""
    truth_by_id = {row["jd_id"]: row for row in ground_truth}
    if len(truth_by_id) != len(ground_truth):
        raise ValueError("ground_truth contains duplicate jd_id values")
    job_ids = [job["jd_id"] for job in resolved_jds]
    if len(job_ids) != len(set(job_ids)):
        raise ValueError("resolved_jds contains duplicate jd_id values")
    if set(job_ids) != set(truth_by_id):
        raise ValueError("resolved_jds and ground_truth must contain the same jd_id values")

    jobs: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    pattern_counts: Counter[str] = Counter()
    for job in resolved_jds:
        jd_id = job["jd_id"]
        truth = truth_by_id[jd_id]
        required = set(truth["required_tags"])
        optional = set(truth["optional_tags"])
        required_keys = {normalize_label(tag): tag for tag in required}
        optional_keys = {normalize_label(tag): tag for tag in optional}
        predictions = _deduplicate_predictions(job.get("resolution_details", []))

        tp_tags: list[str] = []
        fp_tags: list[str] = []
        ignored_optional_tags: list[str] = []
        for key, prediction in predictions.items():
            tag = prediction["tag"]
            if key in required_keys:
                tp_tags.append(required_keys[key])
            elif key in optional_keys:
                ignored_optional_tags.append(optional_keys[key])
            else:
                fp_tags.append(tag)
                error_type = (
                    "unmapped_prediction" if prediction["canonical"] is None else "false_positive"
                )
                errors.append({"jd_id": jd_id, "tag": tag, "error_type": error_type})
                pattern_counts[error_type] += 1

        predicted_required_keys = {
            key for key in predictions if key in required_keys
        }
        fn_tags = [
            tag for key, tag in required_keys.items() if key not in predicted_required_keys
        ]
        for tag in fn_tags:
            errors.append({"jd_id": jd_id, "tag": tag, "error_type": "false_negative"})
            pattern_counts["false_negative"] += 1

        tp = len(tp_tags)
        fp = len(fp_tags)
        fn = len(fn_tags)
        precision = _ratio(tp, tp + fp)
        recall = _ratio(tp, tp + fn)
        f1 = _ratio(2 * precision * recall, precision + recall)
        jobs.append(
            {
                "jd_id": jd_id,
                "title": job["title"],
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "tp_tags": sorted(tp_tags, key=str.casefold),
                "fp_tags": sorted(fp_tags, key=str.casefold),
                "fn_tags": sorted(fn_tags, key=str.casefold),
                "ignored_optional_tags": sorted(ignored_optional_tags, key=str.casefold),
                "precision": precision,
                "recall": recall,
                "f1": f1,
            }
        )

    count = len(jobs)
    macro = {
        metric: sum(job[metric] for job in jobs) / count if count else 0.0
        for metric in ("precision", "recall", "f1")
    }
    totals = {
        "tp": sum(job["tp"] for job in jobs),
        "fp": sum(job["fp"] for job in jobs),
        "fn": sum(job["fn"] for job in jobs),
    }
    micro_precision = _ratio(totals["tp"], totals["tp"] + totals["fp"])
    micro_recall = _ratio(totals["tp"], totals["tp"] + totals["fn"])
    micro = {
        "precision": micro_precision,
        "recall": micro_recall,
        "f1": _ratio(
            2 * micro_precision * micro_recall, micro_precision + micro_recall
        ),
    }
    patterns = [
        {"error_type": error_type, "count": pattern_counts[error_type]}
        for error_type in ("false_negative", "false_positive", "unmapped_prediction")
    ]
    return {
        "jobs": jobs,
        "macro": macro,
        "micro": micro,
        "totals": totals,
        "error_rows": errors,
        "error_patterns": patterns,
    }

