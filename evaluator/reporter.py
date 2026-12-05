"""Write Markdown and CSV evaluation outputs."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def _markdown_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def write_report(results: dict[str, Any], out_dir: str | Path = "output") -> None:
    """Write ``report.md`` and ``errors.csv`` under ``out_dir``."""
    output = Path(out_dir)
    output.mkdir(parents=True, exist_ok=True)

    macro = results["macro"]
    micro = results["micro"]
    totals = results["totals"]
    jobs = results["jobs"]
    lines = [
        "# Job Tag Evaluation Report",
        "",
        f"Evaluated **{len(jobs)}** job descriptions.",
        "",
        "## Macro-average metrics",
        "",
        "| Precision | Recall | F1 |",
        "| ---: | ---: | ---: |",
        f"| {macro['precision']:.3f} | {macro['recall']:.3f} | {macro['f1']:.3f} |",
        "",
        "Scores are macro-averaged across jobs. Optional tags are ignored: they do not count "
        "as true positives, false positives, or false negatives. A metric with a zero "
        "denominator is reported as 0.000.",
        "",
        "## Pooled counts and rates",
        "",
        "| TP | FP | FN | Precision | Recall | F1 |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
        (
            f"| {totals['tp']} | {totals['fp']} | {totals['fn']} "
            f"| {micro['precision']:.3f} | {micro['recall']:.3f} | {micro['f1']:.3f} |"
        ),
        "",
        "## Error patterns",
        "",
        "| Pattern | Count |",
        "| --- | ---: |",
    ]
    pattern_labels = {
        "false_negative": "Missed required tag",
        "false_positive": "Unexpected canonical tag",
        "unmapped_prediction": "Prediction outside the taxonomy",
    }
    for pattern in results["error_patterns"]:
        lines.append(
            f"| {pattern_labels[pattern['error_type']]} | {pattern['count']} |"
        )

    lines.extend(
        [
            "",
            "## Per-job scores",
            "",
            "| JD | Title | TP | FP | FN | Precision | Recall | F1 |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for job in jobs:
        lines.append(
            f"| {_markdown_cell(job['jd_id'])} | {_markdown_cell(job['title'])} "
            f"| {job['tp']} | {job['fp']} | {job['fn']} "
            f"| {job['precision']:.3f} | {job['recall']:.3f} | {job['f1']:.3f} |"
        )
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with (output / "errors.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=("jd_id", "tag", "error_type"))
        writer.writeheader()
        writer.writerows(results["error_rows"])

