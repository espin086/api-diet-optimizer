"""Request and result models. Field names are the HTTP contract of ``POST /optimize``.

Every food value is per 100 g; every constraint is per day. Units are those of
:data:`stigler.core.nutrients.NUTRIENTS` (USDA FoodData Central conventions).
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from stigler.core.nutrients import NUTRIENT_KEYS

Amount = Annotated[float, Field(ge=0)]
Upper = Annotated[float, Field(gt=0)]

_FOOD_EXAMPLE: dict[str, Any] = {
    "name": "Chicken Breast (Skinless)",
    "cost_per_100g": 3.20,
    "calories_per_100g": 165,
    "carbs_per_100g": 0,
    "protein_per_100g": 31,
    "fat_per_100g": 3.6,
    "vitamin_a_per_100g": 9,
    "vitamin_c_per_100g": 0,
    "vitamin_d_per_100g": 0.1,
    "vitamin_b12_per_100g": 0.3,
    "folate_per_100g": 4,
    "vitamin_e_per_100g": 0.3,
    "vitamin_k_per_100g": 0.3,
    "calcium_per_100g": 15,
    "iron_per_100g": 1.0,
    "magnesium_per_100g": 29,
    "potassium_per_100g": 256,
    "zinc_per_100g": 1.0,
    "sodium_per_100g": 74,
    "cholesterol_per_100g": 85,
    "fiber_per_100g": 0,
}


class Food(BaseModel):
    """A food with its price and nutrient content per 100 g."""

    model_config = ConfigDict(json_schema_extra={"example": _FOOD_EXAMPLE})

    name: str = Field(description="Name of the food. Unique within a request, ignoring case.")
    cost_per_100g: float = Field(gt=0, description="Price per 100 g, in any one currency.")
    calories_per_100g: Amount = Field(description="Energy per 100 g (kcal).")
    carbs_per_100g: Amount = Field(description="Carbohydrate per 100 g (g).")
    protein_per_100g: Amount = Field(description="Protein per 100 g (g).")
    fat_per_100g: Amount = Field(description="Fat per 100 g (g).")
    vitamin_a_per_100g: Amount = Field(description="Vitamin A per 100 g (mcg RAE, not mg).")
    vitamin_c_per_100g: Amount = Field(description="Vitamin C per 100 g (mg).")
    vitamin_d_per_100g: Amount = Field(description="Vitamin D per 100 g (mcg; 1 mcg = 40 IU).")
    vitamin_b12_per_100g: Amount = Field(description="Vitamin B12 per 100 g (mcg).")
    folate_per_100g: Amount = Field(description="Folate per 100 g (mcg DFE).")
    vitamin_e_per_100g: Amount = Field(description="Vitamin E per 100 g (mg alpha-tocopherol).")
    vitamin_k_per_100g: Amount = Field(description="Vitamin K per 100 g (mcg).")
    calcium_per_100g: Amount = Field(description="Calcium per 100 g (mg).")
    iron_per_100g: Amount = Field(description="Iron per 100 g (mg).")
    magnesium_per_100g: Amount = Field(description="Magnesium per 100 g (mg).")
    potassium_per_100g: Amount = Field(description="Potassium per 100 g (mg).")
    zinc_per_100g: Amount = Field(description="Zinc per 100 g (mg).")
    sodium_per_100g: Amount = Field(description="Sodium per 100 g (mg).")
    cholesterol_per_100g: Amount = Field(description="Cholesterol per 100 g (mg).")
    fiber_per_100g: Amount = Field(description="Dietary fiber per 100 g (g).")

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Food name cannot be empty")
        return value.strip()

    def per_100g(self, key: str) -> float:
        """Amount of nutrient ``key`` in 100 g of this food."""
        return float(getattr(self, f"{key}_per_100g"))


class NutritionalConstraints(BaseModel):
    """Daily lower and upper bound for every nutrient, in the catalog's units.

    Reference values: the Dietary Reference Intakes (RDA or AI for the floor, UL for the
    ceiling) of the National Academies; see ``docs/MODEL.md``.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "min_calories": 1800,
                "max_calories": 2200,
                "min_protein": 56,
                "max_protein": 180,
                "min_carbs": 130,
                "max_carbs": 300,
                "min_fat": 44,
                "max_fat": 78,
                "min_vitamin_a": 900,
                "max_vitamin_a": 3000,
                "min_vitamin_c": 90,
                "max_vitamin_c": 2000,
                "min_vitamin_d": 15,
                "max_vitamin_d": 100,
                "min_vitamin_b12": 2.4,
                "max_vitamin_b12": 1000,
                "min_folate": 400,
                "max_folate": 1000,
                "min_vitamin_e": 15,
                "max_vitamin_e": 1000,
                "min_vitamin_k": 120,
                "max_vitamin_k": 10000,
                "min_calcium": 1000,
                "max_calcium": 2500,
                "min_iron": 8,
                "max_iron": 45,
                "min_magnesium": 400,
                "max_magnesium": 1000,
                "min_potassium": 3400,
                "max_potassium": 10000,
                "min_zinc": 11,
                "max_zinc": 40,
                "min_sodium": 1500,
                "max_sodium": 2300,
                "min_cholesterol": 0,
                "max_cholesterol": 300,
                "min_fiber": 30,
                "max_fiber": 70,
            }
        }
    )

    min_calories: Amount = Field(description="Minimum daily energy (kcal).")
    max_calories: Upper = Field(description="Maximum daily energy (kcal).")
    min_protein: Amount = Field(description="Minimum daily protein (g).")
    max_protein: Upper = Field(description="Maximum daily protein (g).")
    min_carbs: Amount = Field(description="Minimum daily carbohydrate (g).")
    max_carbs: Upper = Field(description="Maximum daily carbohydrate (g).")
    min_fat: Amount = Field(description="Minimum daily fat (g).")
    max_fat: Upper = Field(description="Maximum daily fat (g).")
    min_vitamin_a: Amount = Field(description="Minimum daily vitamin A (mcg RAE).")
    max_vitamin_a: Upper = Field(description="Maximum daily vitamin A (mcg RAE). UL 3000.")
    min_vitamin_c: Amount = Field(description="Minimum daily vitamin C (mg).")
    max_vitamin_c: Upper = Field(description="Maximum daily vitamin C (mg). UL 2000.")
    min_vitamin_d: Amount = Field(description="Minimum daily vitamin D (mcg).")
    max_vitamin_d: Upper = Field(description="Maximum daily vitamin D (mcg). UL 100.")
    min_vitamin_b12: Amount = Field(description="Minimum daily vitamin B12 (mcg).")
    max_vitamin_b12: Upper = Field(description="Maximum daily vitamin B12 (mcg). No UL.")
    min_folate: Amount = Field(description="Minimum daily folate (mcg DFE).")
    max_folate: Upper = Field(description="Maximum daily folate (mcg DFE).")
    min_vitamin_e: Amount = Field(description="Minimum daily vitamin E (mg).")
    max_vitamin_e: Upper = Field(description="Maximum daily vitamin E (mg). UL 1000.")
    min_vitamin_k: Amount = Field(description="Minimum daily vitamin K (mcg).")
    max_vitamin_k: Upper = Field(description="Maximum daily vitamin K (mcg). No UL.")
    min_calcium: Amount = Field(description="Minimum daily calcium (mg).")
    max_calcium: Upper = Field(description="Maximum daily calcium (mg). UL 2500.")
    min_iron: Amount = Field(description="Minimum daily iron (mg).")
    max_iron: Upper = Field(description="Maximum daily iron (mg). UL 45.")
    min_magnesium: Amount = Field(description="Minimum daily magnesium (mg).")
    max_magnesium: Upper = Field(description="Maximum daily magnesium (mg).")
    min_potassium: Amount = Field(description="Minimum daily potassium (mg).")
    max_potassium: Upper = Field(description="Maximum daily potassium (mg).")
    min_zinc: Amount = Field(description="Minimum daily zinc (mg).")
    max_zinc: Upper = Field(description="Maximum daily zinc (mg). UL 40.")
    min_sodium: Amount = Field(description="Minimum daily sodium (mg).")
    max_sodium: Upper = Field(description="Maximum daily sodium (mg).")
    min_cholesterol: Amount = Field(description="Minimum daily cholesterol (mg).")
    max_cholesterol: Upper = Field(description="Maximum daily cholesterol (mg).")
    min_fiber: Amount = Field(description="Minimum daily fiber (g).")
    max_fiber: Upper = Field(description="Maximum daily fiber (g).")

    @model_validator(mode="after")
    def _max_above_min(self) -> NutritionalConstraints:
        for key in NUTRIENT_KEYS:
            if self.upper(key) <= self.lower(key):
                raise ValueError(f"max_{key} must be greater than min_{key}")
        return self

    def lower(self, key: str) -> float:
        """Daily floor for nutrient ``key``."""
        return float(getattr(self, f"min_{key}"))

    def upper(self, key: str) -> float:
        """Daily ceiling for nutrient ``key``."""
        return float(getattr(self, f"max_{key}"))


class OptimizationRequest(BaseModel):
    """Foods to choose from and the bounds the daily diet must meet."""

    foods: list[Food] = Field(min_length=1, description="Foods available, at least one.")
    constraints: NutritionalConstraints = Field(description="Daily nutrient bounds.")

    @field_validator("foods")
    @classmethod
    def _names_unique(cls, foods: list[Food]) -> list[Food]:
        names = [food.name.lower() for food in foods]
        if len(names) != len(set(names)):
            raise ValueError("Food names must be unique (case-insensitive)")
        return foods


class OptimalFood(BaseModel):
    """How much of one food the optimal diet uses."""

    food_name: str = Field(description="Name of the food.")
    quantity_100g: float = Field(ge=0, description="Amount in 100 g units.")
    quantity_grams: float = Field(ge=0, description="Amount in grams.")
    cost: float = Field(ge=0, description="Cost of this amount.")


class NutritionalSummary(BaseModel):
    """Daily total of each nutrient in the optimal diet, in the catalog's units."""

    total_calories: float = Field(ge=0, description="kcal")
    total_protein: float = Field(ge=0, description="g")
    total_carbs: float = Field(ge=0, description="g")
    total_fat: float = Field(ge=0, description="g")
    total_vitamin_a: float = Field(ge=0, description="mcg RAE")
    total_vitamin_c: float = Field(ge=0, description="mg")
    total_vitamin_d: float = Field(ge=0, description="mcg")
    total_vitamin_b12: float = Field(ge=0, description="mcg")
    total_folate: float = Field(ge=0, description="mcg DFE")
    total_vitamin_e: float = Field(ge=0, description="mg")
    total_vitamin_k: float = Field(ge=0, description="mcg")
    total_calcium: float = Field(ge=0, description="mg")
    total_iron: float = Field(ge=0, description="mg")
    total_magnesium: float = Field(ge=0, description="mg")
    total_potassium: float = Field(ge=0, description="mg")
    total_zinc: float = Field(ge=0, description="mg")
    total_sodium: float = Field(ge=0, description="mg")
    total_cholesterol: float = Field(ge=0, description="mg")
    total_fiber: float = Field(ge=0, description="g")


class ConstraintSatisfaction(BaseModel):
    """Whether each nutrient total lies within its bounds."""

    calories_within_bounds: bool
    protein_within_bounds: bool
    carbs_within_bounds: bool
    fat_within_bounds: bool
    vitamin_a_within_bounds: bool
    vitamin_c_within_bounds: bool
    vitamin_d_within_bounds: bool
    vitamin_b12_within_bounds: bool
    folate_within_bounds: bool
    vitamin_e_within_bounds: bool
    vitamin_k_within_bounds: bool
    calcium_within_bounds: bool
    iron_within_bounds: bool
    magnesium_within_bounds: bool
    potassium_within_bounds: bool
    zinc_within_bounds: bool
    sodium_within_bounds: bool
    cholesterol_within_bounds: bool
    fiber_within_bounds: bool


class OptimizationResult(BaseModel):
    """The cheapest diet that meets every bound, or why there is none."""

    status: Literal["optimal", "infeasible", "unbounded"] = Field(
        description="`optimal`: a cheapest diet was found. `infeasible`: no mix of these foods "
        "meets every bound. `unbounded`: cannot occur with positive prices; kept for clients."
    )
    total_cost: float = Field(ge=0, description="Cost of the optimal diet; 0 when infeasible.")
    optimal_quantities: list[OptimalFood] = Field(
        description="Foods the diet uses, in request order."
    )
    nutritional_summary: NutritionalSummary
    constraint_satisfaction: ConstraintSatisfaction
