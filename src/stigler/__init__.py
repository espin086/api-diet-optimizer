"""stigler: the cheapest diet that meets your nutrient targets, by linear programming.

The package root is the public Python API. Everything in ``__all__`` is supported; the CLI,
HTTP, MCP and terminal UI adapters call these names and nothing deeper.

>>> import stigler
>>> result = stigler.optimize_diet(stigler.example_request())
>>> result.status
'optimal'
"""

from stigler.__about__ import __version__
from stigler.core.examples import example_request
from stigler.core.models import (
    ConstraintSatisfaction,
    Food,
    NutritionalConstraints,
    NutritionalSummary,
    OptimalFood,
    OptimizationRequest,
    OptimizationResult,
)
from stigler.core.nutrients import Nutrient, list_nutrients
from stigler.core.solver import OptimizationError, TooManyFoodsError, optimize_diet

__all__ = [
    "ConstraintSatisfaction",
    "Food",
    "Nutrient",
    "NutritionalConstraints",
    "NutritionalSummary",
    "OptimalFood",
    "OptimizationError",
    "OptimizationRequest",
    "OptimizationResult",
    "TooManyFoodsError",
    "__version__",
    "example_request",
    "list_nutrients",
    "optimize_diet",
]
