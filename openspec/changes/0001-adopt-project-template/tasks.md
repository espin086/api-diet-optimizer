# 0001: Tasks

## A. Library

- [x] **A1. Nutrient catalog and models**: `core/nutrients.py`, `core/models.py`;
      test: `tests/core/test_models.py`.
- [x] **A2. Solver**: `core/solver.py` with status-code handling, food limit and bound tolerance;
      test: `tests/core/test_solver.py` (hand-computed vertices, infeasible, limits).
- [x] **A3. Built-in example and public API**: `core/examples.py`, `__init__.py`;
      test: `tests/core/test_solver.py::test_example_is_optimal_and_meets_every_bound`,
      `tests/test_public_api.py`.
- [x] **A4. Settings and shared report layout**: `settings.py`, `report.py`;
      test: `tests/test_settings_and_report.py`.

## B. Adapters

- [x] **B1. CLI**: `optimize`, `nutrients`, `example`, `serve`, `mcp`, `tui`; test: `tests/test_cli.py`.
- [x] **B2. HTTP API** with the original `/optimize` and `/health` contract;
      test: `tests/rest/test_app.py`, `tests/rest/test_tracing.py`.
- [x] **B3. MCP server** with three tools; test: `tests/mcp_server/`.
- [x] **B4. Terminal UI**; test: `tests/tui/test_app.py`.
- [x] **B5. Architecture rules** with model and error exemptions; test: `tests/architecture/`.

## C. Repository and delivery

- [x] **C1. Template tooling** (uv lock, ruff, mypy, pre-commit, CI, gates, release, harness);
      test: `tests/architecture/test_deployment_files.py`, `tests/test_pr_gates.py`.
- [x] **C2. Docker Hub delivery**: image default command, `docker-publish.yml`, GKE files removed;
      test: `tests/architecture/test_deployment_files.py`, CI `docker` job, smoke test in the workflow.
- [x] **C3. Documentation**: README, QUICKSTART, MODEL, API, DEPLOYMENT, MCP, CHANGELOG;
      test: `tests/test_readme.py`, `tests/test_docs.py`, CI `quickstart` job.
- [x] **C4. Remove stale files**: `app/`, `example_usage.py`, `PROMPT.md`,
      `NUTRIENT_UPDATE_SUMMARY.md`, `openapi.json`, Poetry files.
