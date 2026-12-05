# Job Tag Evaluation

## The check

I compared the model’s tags for all 50 synthetic job descriptions with a reference label set using the supplied 54-skill taxonomy. Explicitly required, needed, or daily-use skills count as **required**. Skills described as “nice to have,” a “bonus,” or “a plus” count as **optional**. A predicted required skill is a true positive; an unrequested or out-of-taxonomy prediction is a false positive; an omitted required skill is a false negative. Optional skills are ignored whether predicted or missed. Known aliases map to canonical tags, for example `Node` → `Node.js`, `Excel` → `Microsoft Excel`, and `JS` → `JavaScript`.

## Run the evaluation

From the project root, use Python 3.11 or newer. Create and activate a virtual environment, install the dependency, and run the entry point:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_eval.py
```

Open `output/report.md` for the summary and `output/errors.csv` for individual errors.

## Results

Macro averages give each job equal weight: **86.7% precision, 85.1% recall, and 83.7% F1**. Pooled across the labels, there were **152 true positives, 28 false positives, and 25 false negatives**. Pooled precision was **84.4%** (152/180 scored predictions); pooled recall was **85.9%** (152/177 required skills), so **14.1% of required skills were missed**. Twenty predictions matched optional labels and were excluded from scoring.

## Three failure patterns

1. **Missed required skills :** JD010 omitted Interviewing and HR Operations; JD043 omitted REST APIs and PostgreSQL; JD046 omitted Figma and Design Systems.
2. **Unsupported tags that exist in the taxonomy :** JD007 predicted Kubernetes, JD018 predicted Blockchain, and JD044 predicted SAP, none requested in those descriptions.
3. **Tags outside the taxonomy :** JD003 predicted Leadership, JD008 predicted Time Management, and JD023 predicted Communication.

## First fix

Add a taxonomy-constrained, evidence-backed extraction step. Each emitted tag must map to a canonical skill and have supporting text; the step should identify optional wording and check for explicit required skills the model left out. This targets unsupported tags and omissions together. Evaluate it on a separately labeled holdout set using the same rubric. Compare macro and pooled precision, recall, F1, and all three error counts; require fewer errors without reducing required-skill recall.

## Codex assistance

Codex assisted with code writing and documentation; the project architecture and code structure were defined by the user.