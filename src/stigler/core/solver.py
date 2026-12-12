"""The diet problem as a linear program, solved with HiGHS through SciPy.

Stigler (1945) posed it; Dantzig solved it with the simplex method in 1947. With ``n`` foods and
``m`` nutrients, let ``c`` in R^n be the price of 100 g of each food, ``A`` in R^(m x n) the
nutrient content per 100 g (row ``j`` is nutrient ``j``), and ``l, u`` in R^m the daily bounds.
The decision ``x`` in R^n is the number of 100 g units of each food. The program is

    minimize    c^T x
    subject to  l <= A x <= u,   x >= 0

written for ``scipy.optimize.linprog`` as ``A_ub = [-A; A]``, ``b_ub = [-l; u]``. The feasible
set is a polyhedron and the objective is linear, so an optimum, when one exists, sits at a vertex;
with every price positive and ``x >= 0`` the objective is bounded below by 0, so the program is
either infeasible or has an optimum. See ``docs/MODEL.md``.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import linprog

from stigler.core.models import (
    ConstraintSatisfaction,
    NutritionalSummary,
    OptimalFood,
    OptimizationRequest,
    OptimizationResult,
)
from stigler.core.nutrients import NUTRIENT_KEYS

DEFAULT_TIME_LIMIT = 30.0
"""Seconds HiGHS may run before giving up."""
DEFAULT_MAX_FOODS = 1000
"""Largest number of foods one request may carry."""
QUANTITY_EPSILON = 1e-6
"""Quantities below this many 100 g units are solver noise and are left out of the diet."""
BOUND_TOLERANCE = 1e-6
"""Relative slack when checking a total against its bound, to absorb floating-point error."""

_LINPROG_INFEASIBLE = 2
_LINPROG_UNBOUNDED = 3


class OptimizationError(Exception):
    """The solver stopped without an answer: time limit, iteration limit or numerical trouble."""


class TooManyFoodsError(ValueError):
    """A request carried more foods than the configured limit."""


def nutrient_matrix(request: OptimizationRequest) -> NDArray[np.float64]:
    """Return ``A``: rows are nutrients in catalog order, columns are foods in request order."""
    return np.array(
        [[food.per_100g(key) for food in request.foods] for key in NUTRIENT_KEYS],
        dtype=np.float64,
    )


def _within(total: float, lower: float, upper: float) -> bool:
    """``lower <= total <= upper`` up to :data:`BOUND_TOLERANCE`, relative to the bound."""
    low_slack = BOUND_TOLERANCE * max(1.0, abs(lower))
    high_slack = BOUND_TOLERANCE * max(1.0, abs(upper))
    return lower - low_slack <= total <= upper + high_slack


def _empty_result(status: str) -> OptimizationResult:
    """A result with no foods, zero totals and every bound marked unmet."""
    return OptimizationResult.model_validate(
        {
            "status": status,
            "total_cost": 0.0,
            "optimal_quantities": [],
            "nutritional_summary": {f"total_{key}": 0.0 for key in NUTRIENT_KEYS},
            "constraint_satisfaction": {f"{key}_within_bounds": False for key in NUTRIENT_KEYS},
        }
    )


def _result(request: OptimizationRequest, x: NDArray[np.float64]) -> OptimizationResult:
    """Build the optimal result from the solution vector ``x`` (100 g units per food)."""
    totals = nutrient_matrix(request) @ x
    bounds = request.constraints
    foods = [
        OptimalFood(
            food_name=food.name,
            quantity_100g=round(float(q), 4),
            quantity_grams=round(float(q) * 100, 2),
            cost=round(float(q) * food.cost_per_100g, 2),
        )
        for food, q in zip(request.foods, x, strict=True)
        if q > QUANTITY_EPSILON
    ]
    cost = float(np.dot([f.cost_per_100g for f in request.foods], x))
    return OptimizationResult(
        status="optimal",
        total_cost=round(cost, 2),
        optimal_quantities=foods,
        nutritional_summary=NutritionalSummary.model_validate(
            {f"total_{k}": round(float(t), 2) for k, t in zip(NUTRIENT_KEYS, totals, strict=True)}
        ),
        constraint_satisfaction=ConstraintSatisfaction.model_validate(
            {
                f"{k}_within_bounds": _within(float(t), bounds.lower(k), bounds.upper(k))
                for k, t in zip(NUTRIENT_KEYS, totals, strict=True)
            }
        ),
    )


def optimize_diet(
    request: OptimizationRequest,
    time_limit: float = DEFAULT_TIME_LIMIT,
    max_foods: int = DEFAULT_MAX_FOODS,
) -> OptimizationResult:
    """Find the cheapest daily diet from ``request.foods`` that meets every nutrient bound.

    Solves ``min c^T x  s.t.  l <= A x <= u, x >= 0`` (module docstring). Returns status
    ``optimal`` with quantities, totals and a per-nutrient bound check, or status ``infeasible``
    with zero totals when no mix of the foods meets every bound.

    Raises ``TooManyFoodsError`` (a ``ValueError``) when the request has more than ``max_foods``
    foods, and ``OptimizationError`` when the solver stops without an answer.
    """
    if len(request.foods) > max_foods:
        raise TooManyFoodsError(f"Too many foods: {len(request.foods)} > {max_foods}")
    a = nutrient_matrix(request)
    lower = np.array([request.constraints.lower(k) for k in NUTRIENT_KEYS])
    upper = np.array([request.constraints.upper(k) for k in NUTRIENT_KEYS])
    solution = linprog(
        c=np.array([food.cost_per_100g for food in request.foods]),
        A_ub=np.vstack([-a, a]),
        b_ub=np.concatenate([-lower, upper]),
        bounds=(0, None),
        method="highs",
        options={"time_limit": time_limit},
    )
    if solution.status == _LINPROG_INFEASIBLE:
        return _empty_result("infeasible")
    if solution.status == _LINPROG_UNBOUNDED:
        return _empty_result("unbounded")
    if not solution.success:
        raise OptimizationError(f"Solver stopped without an answer: {solution.message}")
    return _result(request, np.asarray(solution.x, dtype=np.float64))
