# 0001: Adopt project-template and rename the package to stigler

Issue: [#10](https://github.com/espin086/api-diet-optimizer/issues/10). Follow-up:
[#11](https://github.com/espin086/api-diet-optimizer/issues/11).

## Outcome

```bash
uv sync --locked --all-extras
uv run stigler optimize          # Optimal: 4.72 per day, 7 foods, 1,674 g in total.
uv run stigler serve             # POST /optimize and GET /health as before
uv run stigler mcp               # optimize_diet, list_nutrients, example_request
```

## Why

The service worked but was hard to trust or extend: 26 of 39 tests failed on `main` because their
fixtures predated added nutrients, the infeasibility pre-check skipped five nutrients, the README
misattributed the problem's history, and there was no lint, type check, release process or
review gate. The owner's other projects share project-template's structure, gates and agent
harness; this repository did not.

## What changes

- Package `stigler` in `src/stigler/`: pure `core/` (nutrient catalog, Pydantic models, HiGHS
  solver, built-in example), public API at the package root, adapters for CLI, HTTP, MCP and TUI.
- The HTTP contract of `POST /optimize` and `GET /health` is kept field for field; new read-only
  endpoints `GET /example`, `GET /nutrients`, `GET /healthz`, `GET /version`.
- Template tooling: uv lock, ruff, strict mypy, pre-commit, CI, CodeQL, PR gates, release,
  template sync, Claude and Codex harness.
- Delivery: the GKE deployment (Helm, Terraform, Crossplane, Argo CD, build-and-push workflow) is
  removed at the owner's request. `docker-publish.yml` publishes a multi-arch image to Docker Hub
  on merge to `main`; its default command serves the API on 0.0.0.0:8000.
- Documentation: README to the template's README standard, QUICKSTART tested in CI,
  `docs/MODEL.md`, `docs/API.md`, updated `docs/MCP.md` and `docs/RELEASING.md`.

## Decisions

- **Name.** `stigler`, after George Stigler, who posed the diet problem in 1945. Short, unclaimed
  on PyPI, and it says what the package solves to anyone who knows the field. Renaming the GitHub
  repository is a settings change left to the owner; URLs keep `api-diet-optimizer` until then.
- **Infeasible stays a 200.** The original API answered an infeasible request with 200 and
  `status: infeasible`; clients depend on that, so the library returns a result rather than
  raising. The CLI exits 5 for scripts.
- **Bound checks tolerate 1e-6 relative error.** Exact comparisons reported spurious violations at
  floating-point noise.
- **Models in `core/`.** Pydantic models are plain data with validation and no I/O, so they sit in
  `core/` and every adapter shares one schema.

## Non-goals

- Packaging the MCP server for one-step install in Claude, and secret handling: #11.
- Shadow prices (dual values), integer servings, food databases, or any change to the model.
- Renaming the GitHub repository, hosting the API, or tearing down the existing GKE cluster.
- PyPI publishing: `release.yml` stays off until `RELEASE_ENABLED` is set.

## Context lake

The project has no lake pages (`context-lake/` holds only `.gitkeep`). Local standards used:
`.claude/rules/layering.md`, `.claude/rules/testing.md`, `docs/README-STANDARD.md`.
