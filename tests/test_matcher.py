from evaluator.matcher import resolve_tags


def test_resolves_exact_synonym_fuzzy_and_unknown_tags():
    jobs = [
        {
            "jd_id": "JD-1",
            "title": "Engineer",
            "description": "",
            "predicted_tags": ["python", "Node", "Pythn", "Leadership"],
        }
    ]
    taxonomy = {
        "skills": ["Python", "Node.js", "PostgreSQL"],
        "synonyms": {"Node": "Node.js"},
        "optional_markers": ["bonus"],
    }

    resolved = resolve_tags(jobs, taxonomy)

    assert [detail["canonical"] for detail in resolved[0]["resolution_details"]] == [
        "Python",
        "Node.js",
        "Python",
        None,
    ]
    assert [detail["method"] for detail in resolved[0]["resolution_details"]] == [
        "exact",
        "synonym",
        "fuzzy",
        "unmatched",
    ]


def test_ambiguous_fuzzy_match_is_left_unmatched():
    jobs = [
        {
            "jd_id": "JD-1",
            "title": "Engineer",
            "description": "",
            "predicted_tags": ["abcdefghil"],
        }
    ]
    taxonomy = {
        "skills": ["abcdefghij", "abcdefghik"],
        "synonyms": {},
        "optional_markers": [],
    }

    resolved = resolve_tags(jobs, taxonomy)

    assert resolved[0]["resolution_details"][0]["canonical"] is None

