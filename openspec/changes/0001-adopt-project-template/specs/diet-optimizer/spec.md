# diet-optimizer: spec delta (0001)

## ADDED Requirements

### Requirement: Cheapest diet within every bound

Given foods with positive prices and per-100 g nutrient values, and a daily floor and ceiling for
each of 19 nutrients, the library SHALL return the minimum-cost non-negative amounts of the foods
whose nutrient totals lie within every bound.

#### Scenario: The solver returns the hand-computed vertex of a two-food problem
- **WHEN** foods A (100 kcal, 10 g protein, cost 1) and B (100 kcal, 30 g protein, cost 2) must give
  at least 600 kcal and 120 g protein
- **THEN** the result SHALL be optimal with 300 g of each and a cost of 9

#### Scenario: A food that is cheaper per unit of the only binding nutrient wins outright
- **WHEN** one food gives protein more cheaply than the other and protein is the only floor
- **THEN** the diet SHALL use only the cheaper food

#### Scenario: A ceiling on one nutrient changes the optimal mix
- **WHEN** the cheapest food alone would exceed a nutrient ceiling
- **THEN** the diet SHALL mix in a dearer food so the total sits on the ceiling

#### Scenario: The built-in example has a diet that meets all 19 bounds
- **WHEN** the built-in example is solved
- **THEN** the status SHALL be optimal, every bound flag SHALL be true, and the totals SHALL equal
  the nutrient matrix times the reported amounts

### Requirement: Infeasibility is an answer

When no mix of the foods meets every bound, the library SHALL return status `infeasible` with no
foods, zero totals and every bound flag false, and SHALL NOT raise.

#### Scenario: A floor no food can reach returns status infeasible with zero totals
- **WHEN** a nutrient floor is positive and no food contains that nutrient
- **THEN** the status SHALL be `infeasible`

#### Scenario: Bounds that each look reachable but cannot hold together are infeasible
- **WHEN** meeting one nutrient's floor forces another past its ceiling
- **THEN** the status SHALL be `infeasible`

### Requirement: Requests are validated before solving

The library SHALL refuse a request whose bounds or foods cannot describe a bounded diet problem.

#### Scenario: A ceiling at or below its floor is refused, naming the nutrient
- **WHEN** `max_<nutrient>` is not greater than `min_<nutrient>`
- **THEN** validation SHALL fail with a message naming both fields

#### Scenario: Two foods with the same name in different case are refused
- **WHEN** two food names are equal ignoring case
- **THEN** validation SHALL fail

#### Scenario: A free food or a negative amount is refused (it would make the LP unbounded)
- **WHEN** a price is zero or negative, or a nutrient amount is negative
- **THEN** validation SHALL fail

#### Scenario: More foods than the limit is refused before solving
- **WHEN** a request has more foods than the configured limit
- **THEN** the library SHALL raise `TooManyFoodsError`, a `ValueError`

#### Scenario: A solver that stops without an answer raises OptimizationError
- **WHEN** the solver stops on a time limit or numerical trouble
- **THEN** the library SHALL raise `OptimizationError` with the solver's message

#### Scenario: The unbounded status, impossible with positive prices, is still mapped
- **WHEN** the solver reports unbounded
- **THEN** the result SHALL have status `unbounded`

### Requirement: One nutrient catalog with units

The library SHALL expose the 19 nutrients in solver order with the unit each value uses, and the
models SHALL have one field per nutrient derived from the same keys.

#### Scenario: The catalog lists every nutrient once, with its unit
- **WHEN** the catalog is listed
- **THEN** it SHALL have 19 entries, vitamin A in mcg RAE, vitamin D in mcg and calcium in mg
