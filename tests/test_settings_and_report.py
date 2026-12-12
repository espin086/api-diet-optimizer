"""Settings parsing and the shared report layout."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from stigler import example_request, list_nutrients, optimize_diet, report, settings
from stigler.core.nutrients import NUTRIENT_KEYS


def test_defaults_when_nothing_is_set() -> None:
    config = settings.load({})
    assert config == settings.Settings(time_limit=30.0, max_foods=1000, cors_origins=("*",))


def test_values_are_read_from_the_environment() -> None:
    config = settings.load(
        {
            "STIGLER_TIME_LIMIT": "5",
            "STIGLER_MAX_FOODS": "50",
            "STIGLER_CORS_ORIGINS": "https://a.example, https://b.example",
        }
    )
    assert config.time_limit == 5.0
    assert config.max_foods == 50
    assert config.cors_origins == ("https://a.example", "https://b.example")


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("STIGLER_TIME_LIMIT", "soon", "must be a number"),
        ("STIGLER_MAX_FOODS", "0", "must be positive"),
        ("STIGLER_MAX_FOODS", "2.5", "must be a number"),
    ],
)
def test_bad_values_name_the_variable(name: str, value: str, message: str) -> None:
    with pytest.raises(ValueError, match=f"{name} {message}"):
        settings.load({name: value})


def test_load_reads_the_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STIGLER_MAX_FOODS", "7")
    assert settings.load().max_foods == 7


def test_read_request_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    example = example_request()
    assert report.read_request("") == example
    path = tmp_path / "request.json"
    path.write_text(example.model_dump_json())
    assert report.read_request(str(path)) == example
    monkeypatch.setattr("sys.stdin", io.StringIO(example.model_dump_json()))
    assert report.read_request("-") == example


def test_read_request_errors_are_value_errors(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no such file"):
        report.read_request(str(tmp_path / "missing.json"))
    with pytest.raises(ValueError, match="not valid JSON"):
        report.parse_request("{")
    with pytest.raises(ValueError, match="foods"):
        report.parse_request("{}")


def test_report_rows_cover_every_food_and_nutrient() -> None:
    request = example_request()
    result = optimize_diet(request)
    assert len(report.food_rows(result)) == len(result.optimal_quantities)
    rows = report.nutrient_rows(result, request)
    assert len(rows) == len(NUTRIENT_KEYS)
    assert {row[-1] for row in rows} == {"yes"}
    text = report.text_report(result, request)
    assert text.startswith("Optimal:")
    assert "Vitamin D" in text


def test_infeasible_report_says_what_to_do() -> None:
    request = example_request()
    payload = request.model_dump()
    payload["constraints"]["min_vitamin_d"] = 99
    payload["constraints"]["max_calories"] = 2001
    result = optimize_diet(type(request).model_validate(payload))
    assert result.status == "infeasible"
    assert "Widen a bound or add foods" in report.text_report(result, request)


def test_catalog_renderings() -> None:
    catalog = list_nutrients()
    assert [n["key"] for n in json.loads(report.catalog_json(catalog))] == list(NUTRIENT_KEYS)
    assert "mcg RAE" in report.catalog_text(catalog)
    assert report.nutrient_catalog_table(catalog).row_count == len(NUTRIENT_KEYS)
