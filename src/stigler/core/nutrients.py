"""The nutrient catalog: one ordered list that the models, the solver and every surface share.

Units follow USDA FoodData Central and the Dietary Reference Intakes (DRI) of the National
Academies: grams for macronutrients and fiber, kcal for energy, micrograms for vitamins A (RAE),
D, B12, folate (DFE) and K, milligrams for the rest. A food's value is per 100 g; a constraint is
per day. The order here is the row order of the solver's nutrient matrix.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Nutrient(BaseModel):
    """One nutrient the optimizer can bound."""

    model_config = ConfigDict(frozen=True)

    key: str
    """Field stem: ``Food.<key>_per_100g``, ``min_<key>`` and ``max_<key>``."""
    label: str
    unit: str


NUTRIENTS: tuple[Nutrient, ...] = (
    Nutrient(key="calories", label="Energy", unit="kcal"),
    Nutrient(key="protein", label="Protein", unit="g"),
    Nutrient(key="carbs", label="Carbohydrate", unit="g"),
    Nutrient(key="fat", label="Fat", unit="g"),
    Nutrient(key="vitamin_a", label="Vitamin A", unit="mcg RAE"),
    Nutrient(key="vitamin_c", label="Vitamin C", unit="mg"),
    Nutrient(key="vitamin_d", label="Vitamin D", unit="mcg"),
    Nutrient(key="vitamin_b12", label="Vitamin B12", unit="mcg"),
    Nutrient(key="folate", label="Folate", unit="mcg DFE"),
    Nutrient(key="vitamin_e", label="Vitamin E", unit="mg"),
    Nutrient(key="vitamin_k", label="Vitamin K", unit="mcg"),
    Nutrient(key="calcium", label="Calcium", unit="mg"),
    Nutrient(key="iron", label="Iron", unit="mg"),
    Nutrient(key="magnesium", label="Magnesium", unit="mg"),
    Nutrient(key="potassium", label="Potassium", unit="mg"),
    Nutrient(key="zinc", label="Zinc", unit="mg"),
    Nutrient(key="sodium", label="Sodium", unit="mg"),
    Nutrient(key="cholesterol", label="Cholesterol", unit="mg"),
    Nutrient(key="fiber", label="Fiber", unit="g"),
)

NUTRIENT_KEYS: tuple[str, ...] = tuple(n.key for n in NUTRIENTS)


def list_nutrients() -> list[Nutrient]:
    """Return the nutrient catalog in solver order, with the unit each value must use."""
    return list(NUTRIENTS)
