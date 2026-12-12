"""The solver against problems whose answers are known by hand.

Small problems bind two nutrients and leave the other seventeen with bounds that never bind, so
the optimum is a vertex we can compute on paper.
"""

from __future__ import annotations

import numpy as np
import pytest

from stigler import (
    OptimizationError,
    OptimizationRequest,
    TooManyFoodsError,
    example_request,
    optimize_diet,
)
from stigler.core.nutrients import NUTRIENT_KEYS
from stigler.core.solver import _within, nutrient_matrix

LOOSE = 1e9  # a ceiling that never binds


def request(
    foods: list[dict[str, float | str]], bounds: dict[str, tuple[float, float]]
) -> OptimizationRequest:
    """Foods with zero for every unnamed nutrient; bounds [0, LOOSE] unless named."""
    full_foods = [{f"{k}_per_100g": 0.0 for k in NUTRIENT_KEYS} | food for food in foods]
    constraints: dict[str, float] = {}
    for key in NUTRIENT_KEYS:
        low, high = bounds.get(key, (0.0, LOOSE))
        constraints[f"min_{key}"] = low
        constraints[f"max_{key}"] = high
    return OptimizationRequest.model_validate({"foods": full_foods, "constraints": constraints})


# A: 100 kcal, 10 g protein, costs 1.  B: 100 kcal, 30 g protein, costs 2.
# Need >= 600 kcal and >= 120 g protein:  a + b >= 6,  a + 3b >= 12.
# Vertices: (12, 0) costs 12, (0, 6) costs 12, (3, 3) costs 9. The optimum is (3, 3).
TWO_FOODS = [
    {"name": "A", "cost_per_100g": 1.0, "calories_per_100g": 100, "protein_per_100g": 10},
    {"name": "B", "cost_per_100g": 2.0, "calories_per_100g": 100, "protein_per_100g": 30},
]
TWO_BOUNDS = {"calories": (600.0, 5000.0), "protein": (120.0, 1000.0)}


def test_two_food_vertex_known_answer() -> None:
    """Scenario: The solver returns the hand-computed vertex of a two-food problem."""
    result = optimize_diet(request(TWO_FOODS, TWO_BOUNDS))
    assert result.status == "optimal"
    assert result.total_cost == pytest.approx(9.0)
    grams = {f.food_name: f.quantity_grams for f in result.optimal_quantities}
    assert grams == pytest.approx({"A": 300.0, "B": 300.0})
    assert result.nutritional_summary.total_calories == pytest.approx(600.0)
    assert result.nutritional_summary.total_protein == pytest.approx(120.0)
    assert all(result.constraint_satisfaction.model_dump().values())


def test_cheaper_dominant_food_is_used_alone() -> None:
    """Scenario: A food that is cheaper per unit of the only binding nutrient wins outright."""
    foods = [
        {"name": "Cheap", "cost_per_100g": 1.0, "protein_per_100g": 20},
        {"name": "Dear", "cost_per_100g": 5.0, "protein_per_100g": 25},
    ]
    result = optimize_diet(request(foods, {"protein": (100.0, 1000.0)}))
    assert [f.food_name for f in result.optimal_quantities] == ["Cheap"]
    assert result.optimal_quantities[0].quantity_100g == pytest.approx(5.0)
    assert result.total_cost == pytest.approx(5.0)


def test_upper_bound_forces_a_costlier_mix() -> None:
    """Scenario: A ceiling on one nutrient changes the optimal mix.

    Salty: 2 protein, 1000 sodium, cost 1. Plain: 2 protein, 0 sodium, cost 2. Need 20 protein,
    at most 5000 sodium: s <= 5, s + p >= 10, so s = 5, p = 5, cost 15 (not 10 with s = 10).
    """
    foods = [
        {"name": "Salty", "cost_per_100g": 1.0, "protein_per_100g": 2, "sodium_per_100g": 1000},
        {"name": "Plain", "cost_per_100g": 2.0, "protein_per_100g": 2},
    ]
    bounds = {"protein": (20.0, 1000.0), "sodium": (0.0, 5000.0)}
    result = optimize_diet(request(foods, bounds))
    assert result.total_cost == pytest.approx(15.0)
    assert result.nutritional_summary.total_sodium == pytest.approx(5000.0)


def test_infeasible_when_no_food_supplies_a_nutrient() -> None:
    """Scenario: A floor no food can reach returns status infeasible with zero totals."""
    result = optimize_diet(request(TWO_FOODS, TWO_BOUNDS | {"fiber": (25.0, 70.0)}))
    assert result.status == "infeasible"
    assert result.total_cost == 0
    assert result.optimal_quantities == []
    assert not any(result.constraint_satisfaction.model_dump().values())
    assert not any(result.nutritional_summary.model_dump().values())


def test_infeasible_when_floor_and_ceiling_conflict_across_nutrients() -> None:
    """Scenario: Bounds that each look reachable but cannot hold together are infeasible.

    One food, 100 kcal and 10 g protein per 100 g: 120 g protein needs 1200 kcal > 1000.
    """
    foods = [{"name": "A", "cost_per_100g": 1.0, "calories_per_100g": 100, "protein_per_100g": 10}]
    bounds = {"calories": (0.0, 1000.0), "protein": (120.0, 1000.0)}
    assert optimize_diet(request(foods, bounds)).status == "infeasible"


def test_too_many_foods_is_refused() -> None:
    """Scenario: More foods than the limit is refused before solving."""
    with pytest.raises(TooManyFoodsError, match="Too many foods: 2 > 1"):
        optimize_diet(request(TWO_FOODS, TWO_BOUNDS), max_foods=1)
    assert issubclass(TooManyFoodsError, ValueError)


def test_solver_failure_raises_optimization_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: A solver that stops without an answer raises OptimizationError."""

    class Stopped:
        status, success, message, x = 1, False, "Time limit reached", None

    monkeypatch.setattr("stigler.core.solver.linprog", lambda **_: Stopped())
    with pytest.raises(OptimizationError, match="Time limit reached"):
        optimize_diet(request(TWO_FOODS, TWO_BOUNDS))


def test_unbounded_status_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: The unbounded status, impossible with positive prices, is still mapped."""

    class Unbounded:
        status, success, message, x = 3, False, "unbounded", None

    monkeypatch.setattr("stigler.core.solver.linprog", lambda **_: Unbounded())
    assert optimize_diet(request(TWO_FOODS, TWO_BOUNDS)).status == "unbounded"


def test_nutrient_matrix_shape_and_order() -> None:
    """Rows are nutrients in catalog order, columns are foods in request order."""
    a = nutrient_matrix(request(TWO_FOODS, TWO_BOUNDS))
    assert a.shape == (len(NUTRIENT_KEYS), 2)
    assert a[NUTRIENT_KEYS.index("protein")].tolist() == [10, 30]


def test_bound_check_tolerates_float_noise_only() -> None:
    assert _within(600.0 - 1e-7, 600.0, 700.0)
    assert not _within(599.0, 600.0, 700.0)
    assert not _within(700.1, 600.0, 700.0)


def test_example_is_optimal_and_meets_every_bound() -> None:
    """Scenario: The built-in example has a diet that meets all 19 bounds."""
    req = example_request()
    result = optimize_diet(req)
    assert result.status == "optimal"
    assert all(result.constraint_satisfaction.model_dump().values())
    # The optimum is a vertex: at most as many foods as binding constraints (19 nutrients).
    assert 0 < len(result.optimal_quantities) <= len(NUTRIENT_KEYS)
    # Totals equal A x for the reported quantities, up to rounding.
    x = np.zeros(len(req.foods))
    index = {f.name: i for i, f in enumerate(req.foods)}
    for food in result.optimal_quantities:
        x[index[food.food_name]] = food.quantity_100g
    totals = nutrient_matrix(req) @ x
    reported = result.nutritional_summary.model_dump()
    for key, total in zip(NUTRIENT_KEYS, totals, strict=True):
        assert reported[f"total_{key}"] == pytest.approx(total, rel=1e-3, abs=0.05)


def test_example_cost_is_the_true_minimum() -> None:
    """Cross-check: no food can be priced out of the optimum's support more cheaply.

    Raising the price of a food the optimum does not use leaves the cost unchanged (it is
    non-basic), the textbook sensitivity property of an LP vertex.
    """
    req = example_request()
    base = optimize_diet(req)
    used = {f.food_name for f in base.optimal_quantities}
    unused = next(f for f in req.foods if f.name not in used)
    dearer = req.model_copy(deep=True)
    for food in dearer.foods:
        if food.name == unused.name:
            food.cost_per_100g = unused.cost_per_100g * 10
    assert optimize_diet(dearer).total_cost == pytest.approx(base.total_cost)
