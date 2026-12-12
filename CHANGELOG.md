# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-12

The project moves onto [project-template](https://github.com/espin086/project-template) and the
Python package is renamed `stigler`. The HTTP contract of `POST /optimize` and `GET /health` is
unchanged. The GKE deployment is replaced by a Docker Hub image (#10).

### Added

- `stigler` command line: `optimize` (a JSON file, standard input or the built-in example, with
  `--format table|json`; exits 5 when infeasible), `nutrients`, `example`, `serve`, `mcp`, `tui`.
- MCP server (`stigler mcp`) with the tools `optimize_diet`, `list_nutrients` and
  `example_request`, and setup instructions for Claude Code, Claude Desktop and Codex.
- Terminal UI (`stigler tui`) that solves a request file or the built-in example.
- Importable library: `optimize_diet`, `list_nutrients`, `example_request` and the request and
  result models at `import stigler`.
- HTTP endpoints `GET /example`, `GET /nutrients`, `GET /healthz` and `GET /version`.
- A built-in, feasible example: 17 foods with USDA FoodData Central values against adult Dietary
  Reference Intakes.
- Settings `STIGLER_TIME_LIMIT`, `STIGLER_MAX_FOODS` and `STIGLER_CORS_ORIGINS`.
- OpenTelemetry traces and metrics on every surface, off until an OTLP endpoint is set.
- Documentation: `docs/MODEL.md` (formulation, units, history, references), `docs/API.md`,
  and a rewritten README and QUICKSTART.
- Template tooling: uv with a committed lock, ruff, strict mypy, pre-commit, CI with a quickstart
  job, CodeQL, OpenSSF Scorecard, PR gates, release workflow, weekly template sync, and the Claude
  and Codex agent harness.

### Changed

- Packaging moves from Poetry to uv and hatchling; Python 3.11 or newer.
- The solver checks the solver's status code instead of parsing its message, and reports
  `infeasible` from the linear program itself rather than from a partial pre-check that missed
  five nutrients.
- `*_within_bounds` flags allow a relative tolerance of 1e-6, so a total that sits on its bound up
  to floating-point error is no longer reported as a violation.
- CORS no longer sends `Access-Control-Allow-Credentials`; allowed origins come from
  `STIGLER_CORS_ORIGINS` (default `*`, as before).
- The container runs as a non-root user from a multi-stage uv build; its default command is
  `stigler serve --host 0.0.0.0 --port 8000`.
- Delivery is a Docker Hub image instead of a GKE deployment: `docker-publish.yml` smoke-tests the
  image, then pushes `latest`, `sha-<commit>` and the version (once) for linux/amd64 and
  linux/arm64 on every merge to `main` that changes the package. It skips itself until the
  `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets are set.

### Fixed

- The test suite: 26 of 39 tests failed because their fixtures predated the added nutrients. The
  new suite has known-answer tests for the linear program and tests for every surface.
- The README credited Dantzig with posing the diet problem; Stigler posed it in 1945 and Laderman
  solved it with Dantzig's simplex method in 1947.

### Removed

- The GKE deployment: the Helm chart, Terraform, Crossplane and Argo CD files, the build-and-push
  workflow and `docs/DEPLOYMENT.md`. They remain in the history at commit `1d85b10`.
- `app/` (replaced by `src/stigler/`), `example_usage.py` (replaced by `stigler example` and
  `GET /example`), `PROMPT.md`, `NUTRIENT_UPDATE_SUMMARY.md`, the committed `openapi.json` (served
  live at `/openapi.json`), `docker-compose.yml` (now `compose.yaml`) and the Poetry files.

## [0.1.0] - 2026-02-17

The original api-diet-optimizer service, never tagged (date of its last commit): a FastAPI application that solves the diet problem over
19 nutrients with SciPy's HiGHS solver, deployed on GKE Autopilot with Helm, Argo CD, KEDA and
Crossplane.

[Unreleased]: https://github.com/espin086/api-diet-optimizer/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/espin086/api-diet-optimizer/compare/1d85b10...v0.2.0
[0.1.0]: https://github.com/espin086/api-diet-optimizer/tree/1d85b10
