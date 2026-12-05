from evaluator.scorer import score_all


def test_scores_required_tags_and_ignores_optional_tags():
    resolved = [
        {
            "jd_id": "JD-1",
            "title": "Engineer",
            "resolution_details": [
                {"raw_tag": "Python", "canonical": "Python", "method": "exact"},
                {"raw_tag": "Docker", "canonical": "Docker", "method": "exact"},
                {"raw_tag": "Leadership", "canonical": None, "method": "unmatched"},
            ],
        }
    ]
    ground_truth = [
        {
            "jd_id": "JD-1",
            "required_tags": ["Python", "SQL"],
            "optional_tags": ["Docker"],
        }
    ]

    results = score_all(resolved, ground_truth)
    job = results["jobs"][0]

    assert (job["tp"], job["fp"], job["fn"]) == (1, 1, 1)
    assert job["ignored_optional_tags"] == ["Docker"]
    assert job["precision"] == 0.5
    assert job["recall"] == 0.5
    assert job["f1"] == 0.5
    assert {row["error_type"] for row in results["error_rows"]} == {
        "false_negative",
        "unmapped_prediction",
    }


def test_macro_average_weights_each_job_equally():
    resolved = [
        {
            "jd_id": "JD-1",
            "title": "One",
            "resolution_details": [
                {"raw_tag": "Python", "canonical": "Python", "method": "exact"}
            ],
        },
        {"jd_id": "JD-2", "title": "Two", "resolution_details": []},
    ]
    ground_truth = [
        {"jd_id": "JD-1", "required_tags": ["Python"], "optional_tags": []},
        {"jd_id": "JD-2", "required_tags": ["SQL"], "optional_tags": []},
    ]

    results = score_all(resolved, ground_truth)

    assert results["macro"] == {"precision": 0.5, "recall": 0.5, "f1": 0.5}

