"""Request validation: the rules every surface relies on."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from stigler import (
    Food,
    NutritionalConstraints,
    OptimizationRequest,
    example_request,
    list_nutrients,
)
from stigler.core.nutrients import NUTRIENT_KEYS


def _payload() -> dict[str, Any]:
    return example_request().model_dump()


def test_catalog_has_nineteen_nutrients_with_units() -> None:
    """Scenario: The catalog lists every nutrient once, with its unit."""
    catalog = list_nutrients()
    assert [n.key for n in catalog] == list(NUTRIENT_KEYS)
    assert len(catalog) == 19
    units = {n.key: n.unit for n in catalog}
    assert units["vitamin_a"] == "mcg RAE"
    assert units["vitamin_d"] == "mcg"
    assert units["calcium"] == "mg"
    assert units["fiber"] == "g"


def test_every_catalog_nutrient_is_a_field_on_each_model() -> None:
    for key in NUTRIENT_KEYS:
        assert f"{key}_per_100g" in Food.model_fields
        assert f"min_{key}" in NutritionalConstraints.model_fields
        assert f"max_{key}" in NutritionalConstraints.model_fields
    assert len(Food.model_fields) == len(NUTRIENT_KEYS) + 2


def test_max_must_exceed_min() -> None:
    """Scenario: A ceiling at or below its floor is refused, naming the nutrient."""
    payload = _payload()
    payload["constraints"]["max_iron"] = payload["constraints"]["min_iron"]
    with pytest.raises(ValidationError, match="max_iron must be greater than min_iron"):
        OptimizationRequest.model_validate(payload)


def test_food_names_are_unique_ignoring_case() -> None:
    """Scenario: Two foods with the same name in different case are refused."""
    payload = _payload()
    payload["foods"][1]["name"] = payload["foods"][0]["name"].upper()
    with pytest.raises(ValidationError, match="unique"):
        OptimizationRequest.model_validate(payload)


def test_blank_food_name_is_refused_and_names_are_trimmed() -> None:
    payload = _payload()
    payload["foods"][0]["name"] = "   "
    with pytest.raises(ValidationError, match="cannot be empty"):
        OptimizationRequest.model_validate(payload)
    payload["foods"][0]["name"] = "  Oats  "
    assert OptimizationRequest.model_validate(payload).foods[0].name == "Oats"


@pytest.mark.parametrize(
    ("field", "value"),
    [("cost_per_100g", 0), ("cost_per_100g", -1), ("iron_per_100g", -0.1)],
)
def test_prices_are_positive_and_amounts_not_negative(field: str, value: float) -> None:
    """Scenario: A free food or a negative amount is refused (it would make the LP unbounded)."""
    payload = _payload()
    payload["foods"][0][field] = value
    with pytest.raises(ValidationError):
        OptimizationRequest.model_validate(payload)


def test_a_missing_nutrient_is_refused() -> None:
    payload = _payload()
    del payload["foods"][0]["zinc_per_100g"]
    with pytest.raises(ValidationError, match="zinc_per_100g"):
        OptimizationRequest.model_validate(payload)


def test_at_least_one_food() -> None:
    payload = _payload() | {"foods": []}
    with pytest.raises(ValidationError):
        OptimizationRequest.model_validate(payload)


def test_food_accessor_reads_the_named_nutrient() -> None:
    food = example_request().foods[0]
    assert food.per_100g("protein") == food.protein_per_100g


def test_schema_examples_are_valid() -> None:
    """The examples shown in the OpenAPI docs validate."""
    Food.model_validate(Food.model_config["json_schema_extra"]["example"])  # type: ignore[index]
    NutritionalConstraints.model_validate(
        NutritionalConstraints.model_config["json_schema_extra"]["example"]  # type: ignore[index]
    )
