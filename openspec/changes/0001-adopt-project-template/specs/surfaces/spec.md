# surfaces: spec delta (0001)

## ADDED Requirements

### Requirement: The HTTP API keeps its contract

`POST /optimize` and `GET /health` SHALL keep the request and response shapes of the original
api-diet-optimizer service.

#### Scenario: POST /optimize returns the library's result
- **WHEN** a valid request is posted to `/optimize`
- **THEN** the response SHALL be 200 with the library's result

#### Scenario: An infeasible request is a 200 with status infeasible, as before
- **WHEN** the posted request is infeasible
- **THEN** the response SHALL be 200 with `status` `infeasible`

#### Scenario: The food limit answers 400 with error, message and details
- **WHEN** the request has more foods than `STIGLER_MAX_FOODS`
- **THEN** the response SHALL be 400 with `error` `optimization_error`, a `message` and `details`

#### Scenario: GET /health answers with status healthy and the version
- **WHEN** `/health` is requested
- **THEN** the response SHALL be 200 with `status` `healthy` and the package version

### Requirement: The CLI solves files, standard input and the example

The `stigler optimize` command SHALL solve a request from a file, standard input or the built-in
example, print a table or JSON, and use exit codes 2 for bad input and 5 for infeasible.

#### Scenario: The CLI solves the built-in example and prints the diet
- **WHEN** `stigler optimize` runs with no file
- **THEN** it SHALL print the optimal diet and exit 0

#### Scenario: --format json prints the same result the library returns
- **WHEN** `stigler optimize <file> --format json` runs
- **THEN** stdout SHALL be the library's result as JSON

#### Scenario: An infeasible request exits 5 and says how to fix it
- **WHEN** the request is infeasible
- **THEN** the command SHALL exit 5 and print that a bound must widen or a food be added

#### Scenario: STIGLER_MAX_FOODS limits the CLI too
- **WHEN** `STIGLER_MAX_FOODS` is below the number of foods
- **THEN** the command SHALL exit 2 naming the limit

### Requirement: The MCP server exposes the optimizer to assistants

The MCP server SHALL offer one tool per public operation, describe units to the assistant, and turn
refused input into tool errors.

#### Scenario: An MCP client sees the three tools and how to use them
- **WHEN** a client lists tools
- **THEN** it SHALL see `optimize_diet`, `list_nutrients` and `example_request` with descriptions,
  and the server's instructions SHALL tell it to check units first

#### Scenario: The optimize_diet tool returns the library's result
- **WHEN** the tool is called with a valid request
- **THEN** it SHALL return the library's result

#### Scenario: A refused request is a tool error, not a crash
- **WHEN** the library refuses the request
- **THEN** the call SHALL return a tool error and the server SHALL keep serving

### Requirement: The terminal UI solves a request without blocking

The terminal UI SHALL solve a named request file, or the built-in example when none is named, in a
worker, and SHALL show errors without exiting.

#### Scenario: Enter with no file solves the built-in example and shows the diet
- **WHEN** the field is empty and Enter is pressed
- **THEN** the result card SHALL show the example's diet in the success state

#### Scenario: A named request file is read and solved
- **WHEN** the field names a request file and Solve is pressed
- **THEN** the result card SHALL show that request's diet

#### Scenario: Invalid input is an error state, not a crash
- **WHEN** the file is missing or invalid
- **THEN** the result card SHALL show the error and the app SHALL keep running
