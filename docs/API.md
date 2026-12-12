# HTTP API

`stigler serve` runs the API (loopback by default; `--host 0.0.0.0` in a container). Interactive
docs are at `/docs` (Swagger UI) and `/redoc`, and the schema at `/openapi.json`, all generated from
the same models the library uses. The shapes of `POST /optimize` and `GET /health` are unchanged
from the original api-diet-optimizer service.

## Endpoints

| Method and path | Body | Returns |
|---|---|---|
| `POST /optimize` | `OptimizationRequest` | `OptimizationResult` |
| `GET /example` | | A complete, feasible `OptimizationRequest` |
| `GET /nutrients` | | The nutrient catalog: `key`, `label`, `unit`, in solver order |
| `GET /health` | | `{"status": "healthy", "version": "...", "message": "..."}` |
| `GET /healthz` | | `{"status": "ok"}` |
| `GET /version` | | `{"version": "..."}` |
| `GET /` | | Name, version and endpoint list |

## Request

```json
{
  "foods": [
    {
      "name": "Rolled oats",
      "cost_per_100g": 0.40,
      "calories_per_100g": 379,
      "protein_per_100g": 13.2,
      "carbs_per_100g": 67.7,
      "fat_per_100g": 6.5,
      "vitamin_a_per_100g": 0,
      "...": "one <nutrient>_per_100g field for each of the 19 nutrients"
    }
  ],
  "constraints": {
    "min_calories": 2000,
    "max_calories": 2600,
    "...": "a min_<nutrient> and max_<nutrient> for each of the 19 nutrients"
  }
}
```

Rules, each refused with 422 when broken:

- At least one food; names are unique ignoring case and not blank.
- `cost_per_100g` is greater than 0; every nutrient amount is 0 or more.
- Every nutrient field is present on every food, and every `min_`/`max_` pair is present.
- Each `max_<nutrient>` is greater than its `min_<nutrient>`, and greater than 0.

Units are in [MODEL.md](MODEL.md#units). The ones people get wrong: vitamin A is mcg RAE, vitamins D,
B12, folate and K are mcg, vitamin E and the minerals are mg.

The 19 nutrient keys, in solver order: `calories`, `protein`, `carbs`, `fat`, `vitamin_a`,
`vitamin_c`, `vitamin_d`, `vitamin_b12`, `folate`, `vitamin_e`, `vitamin_k`, `calcium`, `iron`,
`magnesium`, `potassium`, `zinc`, `sodium`, `cholesterol`, `fiber`.

## Result

```json
{
  "status": "optimal",
  "total_cost": 4.72,
  "optimal_quantities": [
    {"food_name": "Rolled oats", "quantity_100g": 2.1695, "quantity_grams": 216.95, "cost": 0.87}
  ],
  "nutritional_summary": {"total_calories": 2000.0, "...": "total_<nutrient> for all 19"},
  "constraint_satisfaction": {"calories_within_bounds": true, "...": "<nutrient>_within_bounds for all 19"}
}
```

- `status`: `optimal`, or `infeasible` when no mix of the foods meets every bound. `unbounded`
  cannot occur with positive prices and is kept for older clients.
- `optimal_quantities`: foods with a non-zero amount, in request order. Grams and costs are rounded
  to 2 decimals, `quantity_100g` to 4.
- An infeasible result has no foods, zero totals and every `_within_bounds` false.

## Errors

| Status | Body | When |
|---|---|---|
| 422 | FastAPI validation detail | The request breaks a rule above |
| 400 | `{"error": "optimization_error", "message": "...", "details": null}` | More foods than `STIGLER_MAX_FOODS`, or the solver stopped (time limit, numerical trouble) |
| 500 | `{"detail": "internal error"}` | A bug. No traceback or internal detail is returned |

## Example

```bash
curl -s http://127.0.0.1:8000/example > request.json
curl -s -X POST http://127.0.0.1:8000/optimize -H 'content-type: application/json' -d @request.json
```
