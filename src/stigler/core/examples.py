"""A built-in example request: common foods against adult Dietary Reference Intakes.

Nutrient values are rounded approximations of USDA FoodData Central entries for the named foods
(chicken and salmon keep the original project's sample values); prices are illustrative US
grocery prices per 100 g. Check values against FoodData Central before relying on them. Bounds are the RDA or AI (floor) and the
tolerable upper intake level (ceiling) for a man aged 31 to 50, from the National Academies'
DRI tables, with 2,000 to 2,600 kcal of energy. The example exists to demonstrate and test the
optimizer; it is not dietary advice.
"""

from __future__ import annotations

from stigler.core.models import OptimizationRequest
from stigler.core.nutrients import NUTRIENT_KEYS

# Columns: name, cost per 100 g, then one value per nutrient in NUTRIENT_KEYS order:
# kcal, protein g, carbs g, fat g, vit A mcg, vit C mg, vit D mcg, B12 mcg, folate mcg,
# vit E mg, vit K mcg, Ca mg, Fe mg, Mg mg, K mg, Zn mg, Na mg, cholesterol mg, fiber g.
_FOODS: tuple[tuple[str, float, tuple[float, ...]], ...] = (
    ("Chicken breast", 3.20, (165, 31, 0, 3.6, 9, 0, 0.1, 0.3, 4, 0.3, 0.3, 15, 1.0, 29, 256, 1.0, 74, 85, 0)),
    ("Salmon fillet", 6.50, (208, 25.4, 0, 12.4, 58, 0, 14.2, 3.8, 25, 1.5, 0.5, 12, 0.8, 30, 490, 0.6, 59, 70, 0)),
    ("Eggs", 0.45, (143, 12.6, 0.7, 9.5, 160, 0, 2.0, 0.9, 47, 1.1, 0.3, 56, 1.8, 12, 138, 1.3, 142, 372, 0)),
    ("Milk, 2%, vitamin D fortified", 0.10, (50, 3.3, 4.8, 2.0, 55, 0.2, 1.2, 0.5, 5, 0.03, 0.2, 120, 0.03, 11, 150, 0.4, 41, 8, 0)),
    ("Greek yogurt, plain", 2.00, (97, 9, 3.6, 5, 27, 0, 0.1, 0.8, 7, 0.01, 0.2, 100, 0.1, 11, 141, 0.5, 35, 13, 0)),
    ("Lentils, cooked", 0.45, (116, 9, 20.1, 0.4, 0, 1.5, 0, 0, 181, 0.1, 1.7, 19, 3.3, 36, 369, 1.3, 2, 0, 7.9)),
    ("Rolled oats", 0.40, (379, 13.2, 67.7, 6.5, 0, 0, 0, 0, 32, 0.4, 2, 52, 4.3, 138, 362, 3.6, 6, 0, 10.1)),
    ("Brown rice, cooked", 1.10, (112, 2.3, 23.5, 0.8, 0, 0, 0, 0, 4, 0.03, 0.2, 10, 0.4, 39, 79, 0.6, 5, 0, 1.8)),
    ("Spinach", 2.40, (23, 2.9, 3.6, 0.4, 469, 28.1, 0, 0, 194, 2.0, 483, 99, 2.7, 79, 558, 0.5, 79, 0, 2.2)),
    ("Broccoli", 1.80, (34, 2.8, 6.6, 0.4, 31, 89.2, 0, 0, 63, 0.8, 101.6, 47, 0.7, 21, 316, 0.4, 33, 0, 2.6)),
    ("Carrots", 0.20, (41, 0.9, 9.6, 0.2, 835, 5.9, 0, 0, 19, 0.7, 13.2, 33, 0.3, 12, 320, 0.2, 69, 0, 2.8)),
    ("Sweet potato", 1.20, (86, 1.6, 20.1, 0.1, 709, 2.4, 0, 0, 11, 0.3, 1.8, 30, 0.6, 25, 337, 0.3, 55, 0, 3)),
    ("Banana", 0.25, (89, 1.1, 22.8, 0.3, 3, 8.7, 0, 0, 20, 0.1, 0.5, 5, 0.3, 27, 358, 0.2, 1, 0, 2.6)),
    ("Orange", 1.50, (47, 0.9, 11.8, 0.1, 11, 53.2, 0, 0, 30, 0.2, 0, 40, 0.1, 10, 181, 0.1, 0, 0, 2.4)),
    ("Sunflower seeds", 0.90, (584, 20.8, 20, 51.5, 3, 1.4, 0, 0, 227, 35.2, 0, 78, 5.3, 325, 645, 5.0, 9, 0, 8.6)),
    ("Almonds", 8.50, (579, 21.2, 21.6, 49.9, 0, 0, 0, 0, 44, 25.6, 0, 269, 3.7, 270, 733, 3.1, 1, 0, 12.5)),
    ("Table salt", 0.10, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 24, 0.3, 1, 8, 0.1, 38758, 0, 0)),
)  # fmt: skip

# Daily (floor, ceiling) per nutrient, in NUTRIENT_KEYS order.
_BOUNDS: tuple[tuple[float, float], ...] = (
    (2000, 2600),  # kcal
    (56, 200),  # protein g
    (130, 350),  # carbs g
    (44, 90),  # fat g
    (900, 3000),  # vitamin A mcg RAE
    (90, 2000),  # vitamin C mg
    (15, 100),  # vitamin D mcg
    (2.4, 1000),  # vitamin B12 mcg, no UL
    (400, 1500),  # folate mcg DFE; the 1,000 UL is for synthetic folic acid only
    (15, 1000),  # vitamin E mg
    (120, 10000),  # vitamin K mcg, no UL
    (1000, 2500),  # calcium mg
    (8, 45),  # iron mg
    (420, 1500),  # magnesium mg; the 350 UL is for supplements only
    (3400, 10000),  # potassium mg, no UL
    (11, 40),  # zinc mg
    (1500, 2300),  # sodium mg; 2,300 is the chronic-disease risk reduction intake
    (0, 300),  # cholesterol mg
    (30, 70),  # fiber g
)


def example_request() -> OptimizationRequest:
    """Return the built-in example: 17 common foods against adult male DRI bounds."""
    foods = [
        {"name": name, "cost_per_100g": cost}
        | {f"{key}_per_100g": value for key, value in zip(NUTRIENT_KEYS, values, strict=True)}
        for name, cost, values in _FOODS
    ]
    constraints: dict[str, float] = {}
    for key, (low, high) in zip(NUTRIENT_KEYS, _BOUNDS, strict=True):
        constraints[f"min_{key}"] = low
        constraints[f"max_{key}"] = high
    return OptimizationRequest.model_validate({"foods": foods, "constraints": constraints})
