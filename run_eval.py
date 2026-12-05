"""Run the complete job-tag evaluation pipeline."""

from evaluator.loader import load_all
from evaluator.matcher import resolve_tags
from evaluator.reporter import write_report
from evaluator.scorer import score_all


def main() -> None:
    jds, taxonomy, ground_truth = load_all("data/")
    resolved = resolve_tags(jds, taxonomy)
    results = score_all(resolved, ground_truth)
    write_report(results, out_dir="output/")
    print("Done — see output/report.md")


if __name__ == "__main__":
    main()

