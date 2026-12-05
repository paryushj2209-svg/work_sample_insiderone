# Job Tag Evaluator

A small Python command-line project that compares model-predicted skill tags with human-labeled required and optional skills. It writes a Markdown summary and an errors CSV.

## Requirements

- Python 3.11+
- `rapidfuzz`

Install the runtime dependency and run the evaluator from this directory:

```sh
python -m pip install -r requirements.txt
python run_eval.py
```

To run the unit tests, install `pytest` separately and use `python -m pytest`.

## Input files

- `data/job_descriptions.json` contains the 50 jobs and their model tags converted from the supplied `job-descriptions-tagged.csv`.
- `data/skill_taxonomy.json` contains the 54 allowed skills, explicit aliases, and optional-language markers converted from the supplied `skill-list.csv` and project design.
- `data/ground_truth.template.json` has one blank label record for every job. Copy it to `data/ground_truth.json` and fill in the human labels before running:

```sh
cp data/ground_truth.template.json data/ground_truth.json
```

Use only canonical names from `skill_taxonomy.json` in both `required_tags` and `optional_tags`. Every job ID must appear exactly once. Do not put one skill in both lists. If `ground_truth.json` is missing, the loader gives this setup instruction; if IDs or tags are invalid, it stops with a data validation error.

The template is intentionally blank because no human-labeled ground truth was provided. The evaluator does not infer truth labels from the description or model output.

## Matching and scoring

The matcher checks canonical names and explicit synonyms first, then fuzzy-matches against the taxonomy at a 90/100 similarity threshold. Ties at the best score remain unmatched. Unmatched model predictions are retained and counted as false positives. Duplicate predictions that resolve to the same label count once.

Required labels determine true positives and false negatives. Optional labels are ignored whether the model predicts them or leaves them out. Precision, recall, and F1 use 0 when a denominator is zero. The report's headline metrics are macro-averages across jobs, so each job has equal weight.

## Outputs

After a successful run:

- `output/report.md` contains the macro metrics, error-pattern counts, and per-job scores.
- `output/errors.csv` contains `jd_id`, `tag`, and `error_type` rows for false negatives, false positives, and predictions outside the taxonomy.

