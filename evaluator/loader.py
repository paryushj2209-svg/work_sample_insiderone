"""Read and validate evaluator inputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DataValidationError(ValueError):
    """Raised when an input file does not match the evaluator's data contract."""


def _read_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as exc:
        if path.name == "ground_truth.json":
            message = (
                f"Missing {path}. Copy ground_truth.template.json to ground_truth.json "
                "and fill in the human-labeled required_tags and optional_tags."
            )
            raise FileNotFoundError(message) from exc
        raise FileNotFoundError(f"Missing required input file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise DataValidationError(
            f"Invalid JSON in {path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def _require_string(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DataValidationError(f"{where} must be a non-empty string")
    return value.strip()


def _validate_string_list(value: Any, where: str) -> list[str]:
    if not isinstance(value, list):
        raise DataValidationError(f"{where} must be a list of strings")
    return [_require_string(item, f"{where}[{index}]") for index, item in enumerate(value)]


def _validate_jds(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise DataValidationError("job_descriptions.json must contain a JSON array")
    if not value:
        raise DataValidationError("job_descriptions.json must contain at least one job")

    jobs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(value):
        where = f"job_descriptions.json[{index}]"
        if not isinstance(item, dict):
            raise DataValidationError(f"{where} must be an object")
        jd_id = _require_string(item.get("jd_id"), f"{where}.jd_id")
        if jd_id in seen_ids:
            raise DataValidationError(f"Duplicate jd_id {jd_id!r} in job_descriptions.json")
        seen_ids.add(jd_id)
        job = dict(item)
        job["jd_id"] = jd_id
        job["title"] = _require_string(item.get("title"), f"{where}.title")
        job["description"] = _require_string(item.get("description"), f"{where}.description")
        job["predicted_tags"] = _validate_string_list(
            item.get("predicted_tags"), f"{where}.predicted_tags"
        )
        jobs.append(job)
    return jobs


def _validate_taxonomy(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise DataValidationError("skill_taxonomy.json must contain a JSON object")

    skills = _validate_string_list(value.get("skills"), "skill_taxonomy.json.skills")
    if not skills:
        raise DataValidationError("skill_taxonomy.json.skills must not be empty")

    skill_keys = [skill.casefold() for skill in skills]
    if len(skill_keys) != len(set(skill_keys)):
        raise DataValidationError("skill_taxonomy.json.skills contains duplicate skills")
    canonical_by_key = {skill.casefold(): skill for skill in skills}

    synonyms = value.get("synonyms", {})
    if not isinstance(synonyms, dict):
        raise DataValidationError("skill_taxonomy.json.synonyms must be an object")
    cleaned_synonyms: dict[str, str] = {}
    alias_keys: set[str] = set()
    for alias, target in synonyms.items():
        alias = _require_string(alias, "skill_taxonomy.json.synonyms key")
        target = _require_string(target, f"skill_taxonomy.json.synonyms[{alias!r}]")
        key = alias.casefold()
        if key in alias_keys:
            raise DataValidationError(f"Duplicate synonym alias {alias!r}")
        if key in canonical_by_key and canonical_by_key[key] != target:
            raise DataValidationError(
                f"Synonym alias {alias!r} conflicts with a canonical skill"
            )
        canonical = canonical_by_key.get(target.casefold())
        if canonical is None:
            raise DataValidationError(
                f"Synonym target {target!r} is not listed in skill_taxonomy.json.skills"
            )
        alias_keys.add(key)
        cleaned_synonyms[alias] = canonical

    optional_markers = _validate_string_list(
        value.get("optional_markers", []), "skill_taxonomy.json.optional_markers"
    )
    return {
        **value,
        "skills": skills,
        "synonyms": cleaned_synonyms,
        "optional_markers": optional_markers,
    }


def _validate_ground_truth(value: Any, jobs: list[dict[str, Any]], taxonomy: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise DataValidationError("ground_truth.json must contain a JSON array")

    canonical_by_key = {skill.casefold(): skill for skill in taxonomy["skills"]}
    cleaned: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    unlabeled_ids: list[str] = []
    for index, item in enumerate(value):
        where = f"ground_truth.json[{index}]"
        if not isinstance(item, dict):
            raise DataValidationError(f"{where} must be an object")
        jd_id = _require_string(item.get("jd_id"), f"{where}.jd_id")
        if jd_id in seen_ids:
            raise DataValidationError(f"Duplicate jd_id {jd_id!r} in ground_truth.json")
        seen_ids.add(jd_id)

        tags_by_field: dict[str, list[str]] = {}
        for field in ("required_tags", "optional_tags"):
            values = _validate_string_list(item.get(field), f"{where}.{field}")
            canonical_tags: list[str] = []
            for tag in values:
                canonical = canonical_by_key.get(tag.casefold())
                if canonical is None:
                    raise DataValidationError(
                        f"{where}.{field} contains {tag!r}, which is not a canonical skill. "
                        "Ground-truth tags must use names from skill_taxonomy.json."
                    )
                canonical_tags.append(canonical)
            if len(canonical_tags) != len(set(canonical_tags)):
                raise DataValidationError(f"{where}.{field} contains duplicate skills")
            tags_by_field[field] = canonical_tags

        overlap = set(tags_by_field["required_tags"]) & set(tags_by_field["optional_tags"])
        if overlap:
            raise DataValidationError(
                f"{where} lists skills as both required and optional: {', '.join(sorted(overlap))}"
            )
        if not tags_by_field["required_tags"] and not tags_by_field["optional_tags"]:
            unlabeled_ids.append(jd_id)
        cleaned.append({"jd_id": jd_id, **tags_by_field})

    if unlabeled_ids:
        raise DataValidationError(
            "ground_truth.json has no labels for: " + ", ".join(sorted(unlabeled_ids))
        )

    expected_ids = {job["jd_id"] for job in jobs}
    missing = sorted(expected_ids - seen_ids)
    extra = sorted(seen_ids - expected_ids)
    if missing or extra:
        details = []
        if missing:
            details.append(f"missing job ids: {', '.join(missing)}")
        if extra:
            details.append(f"unknown job ids: {', '.join(extra)}")
        raise DataValidationError("ground_truth.json must label every job (" + "; ".join(details) + ")")
    return cleaned


def load_all(data_dir: str | Path) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    """Load and validate all three input files from ``data_dir``."""
    directory = Path(data_dir)
    jobs = _validate_jds(_read_json(directory / "job_descriptions.json"))
    taxonomy = _validate_taxonomy(_read_json(directory / "skill_taxonomy.json"))
    ground_truth = _validate_ground_truth(
        _read_json(directory / "ground_truth.json"), jobs, taxonomy
    )
    return jobs, taxonomy, ground_truth

