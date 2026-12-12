# The model

stigler solves the diet problem: choose amounts of foods so that each nutrient's daily total falls
between a floor and a ceiling, at the lowest cost. This page states the model, its units, what the
answer means and where the numbers come from. The code is `src/stigler/core/solver.py`.

## History

George Stigler posed the problem in 1945 for a moderately active man, with 77 foods and nine
nutrients from the National Research Council's 1943 allowances. Without an algorithm he searched by
hand and found a diet costing $39.93 a year at 1939 prices ([Stigler 1945][stigler]). In 1947 Jack
Laderman of the National Bureau of Standards solved it exactly with George Dantzig's new simplex
method. Nine clerks with desk calculators took 120 person-days and found $39.69, so Stigler's
guess was 24 cents a year too high ([Dantzig 1990][dantzig]; [NEOS Guide][neos]).
[Garille and Gass (2001)][garille] revisit it with modern data.

## Formulation

With `n` foods and `m = 19` nutrients:

| Symbol | Meaning | Field |
|---|---|---|
| `x ∈ ℝⁿ` | amount of each food, in 100 g units (the decision) | `optimal_quantities[].quantity_100g` |
| `c ∈ ℝⁿ` | price of 100 g of each food, `c > 0` | `foods[].cost_per_100g` |
| `A ∈ ℝᵐˣⁿ` | nutrient content per 100 g; row `j` is nutrient `j`, column `i` is food `i` | `foods[].<nutrient>_per_100g` |
| `l, u ∈ ℝᵐ` | daily floor and ceiling of each nutrient, `l < u` | `constraints.min_<nutrient>`, `max_<nutrient>` |

```text
minimize    cᵀx
subject to  l ≤ A x ≤ u
            x ≥ 0
```

SciPy's `linprog` takes only `≤` rows, so the two-sided bound is stacked as

```text
[ -A ]       [ -l ]
[  A ] x  ≤  [  u ]
```

and solved by HiGHS ([Huangfu and Hall 2018][highs]) through [`scipy.optimize.linprog`][scipy].

## What the answer means

**The optimum is a vertex.** The feasible set `{x ≥ 0 : l ≤ Ax ≤ u}` is a polyhedron and the
objective is linear, so if an optimum exists one is at a vertex, where `n` linearly independent
constraints hold with equality. Each food left out of the diet uses up one of those (`xᵢ = 0`), so at
most as many foods are used as there are binding nutrient bounds. That is why the built-in example
picks 7 of 17 foods: 10 foods at zero plus 7 nutrients exactly on their floor (energy, vitamins A,
C, D and K, folate and sodium) make the 17 binding constraints of a vertex. It is also why real optimal diets look monotonous: Stigler's
1939 answer used 9 foods for 9 nutrients.

**Infeasible is an answer.** When no `x ≥ 0` satisfies every bound, the result has status
`infeasible`, no foods and zero totals. It means the foods offered cannot meet the targets
together, for example a vitamin D floor no food can reach without exceeding the energy ceiling.
Widen a bound or add a food.

**Unbounded cannot happen.** Every price is positive (`cost_per_100g > 0` is validated) and `x ≥ 0`,
so `cᵀx ≥ 0`: the objective is bounded below. The `unbounded` status stays in the response schema
for compatibility with the original API.

**Bound checks use a small tolerance.** A solver returns floating-point vertices, so a total that
should equal its floor of 600 can come back as 599.9999999. Each `<nutrient>_within_bounds` flag
allows a relative slack of 10⁻⁶ of the bound; anything larger is reported as a violation.

**Ties.** When two diets cost the same, the solver returns one of them. The cost is unique; the
foods may not be.

## Units

Food values are per 100 g of food as eaten. Bounds are per day. Units follow
[USDA FoodData Central][fdc]:

| Nutrient | Unit | Note |
|---|---|---|
| Energy | kcal | |
| Protein, carbohydrate, fat, fiber | g | |
| Vitamin A | mcg RAE | retinol activity equivalents; not mg, not IU |
| Vitamin D | mcg | 1 mcg = 40 IU |
| Vitamin B12, vitamin K | mcg | |
| Folate | mcg DFE | dietary folate equivalents |
| Vitamin C, vitamin E | mg | vitamin E as alpha-tocopherol |
| Calcium, iron, magnesium, potassium, zinc, sodium, cholesterol | mg | |

`stigler nutrients` and `GET /nutrients` print the same table from the code.

## Choosing bounds

Floors usually come from the RDA or AI and ceilings from the Tolerable Upper Intake Level (UL) in
the Dietary Reference Intakes ([NIH ODS][dri]). Three cautions:

- Some ULs apply only to supplements or synthetic forms (magnesium, folic acid, niacin), not to
  nutrients in food. The built-in example uses a higher food ceiling for those and says so.
- Some nutrients have no UL (vitamin K, B12, potassium). A very large ceiling is then reasonable.
- Needs vary with age, sex, pregnancy, health and medication. The built-in example is for a man
  aged 31 to 50 and is illustrative.

## Known limits

- The model is linear: no minimum serving, no maximum per food, no variety or taste terms. Add a
  bound to a nutrient row, or split a food into two entries, to approximate these. Integer servings
  would make it a mixed-integer program.
- Prices and nutrient values are inputs. The built-in values are rounded from FoodData Central and
  illustrative US prices; they are not current market data.
- The result is not medical or dietary advice.

## References

- Stigler, G. J. (1945). The Cost of Subsistence. *Journal of Farm Economics*, 27(2), 303-314.
  [JSTOR 1231810][stigler]
- Dantzig, G. B. (1990). The Diet Problem. *Interfaces*, 20(4), 43-47.
  [doi:10.1287/inte.20.4.43][dantzig]
- Garille, S. G., and Gass, S. I. (2001). Stigler's Diet Problem Revisited. *Operations Research*,
  49(1), 1-13. [doi:10.1287/opre.49.1.1.11187][garille]
- Huangfu, Q., and Hall, J. A. J. (2018). Parallelizing the dual revised simplex method.
  *Mathematical Programming Computation*, 10, 119-142. [doi:10.1007/s12532-017-0130-5][highs]
- [NEOS Guide: the diet problem][neos]
- [USDA FoodData Central][fdc]
- [NIH Office of Dietary Supplements: Nutrient Recommendations and Databases (DRI tables)][dri]

[stigler]: https://www.jstor.org/stable/1231810
[dantzig]: https://doi.org/10.1287/inte.20.4.43
[garille]: https://doi.org/10.1287/opre.49.1.1.11187
[highs]: https://doi.org/10.1007/s12532-017-0130-5
[scipy]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html
[neos]: https://neos-guide.org/case-studies/om/the-diet-problem/
[fdc]: https://fdc.nal.usda.gov/
[dri]: https://ods.od.nih.gov/HealthInformation/nutrientrecommendations.aspx
