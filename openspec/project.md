# stigler

## What this is

The diet problem as a linear program: the cheapest mix of foods whose daily totals of 19 nutrients
each fall between a floor and a ceiling. Built from
[project-template](https://github.com/espin086/project-template); repository
`espin086/api-diet-optimizer`, package and command `stigler`. The HTTP API runs on GKE.

## Where things live

| Thing | Path |
|---|---|
| Model, units, references | `docs/MODEL.md` |
| Nutrient catalog, models, solver, built-in example (pure) | `src/stigler/core/` |
| Public API | `src/stigler/__init__.py` |
| Adapters | `src/stigler/{cli,rest,mcp_server,tui}/`; shared layout in `report.py`; environment in `settings.py` |
| Specs and changes | `openspec/` |
| Agent harness | `AGENTS.md`, `.claude/`, `.codex/`, linked `.agents/` |
| Gates | `.github/workflows/{ci,pr-gates,claude-review,codeql}.yml` |
| Production deploy | `helm/diet-optimizer/` (watched by Argo CD), `deploy/`, `.github/workflows/deploy-gke.yml`, `docs/DEPLOYMENT.md` |
| Design memory | `context-lake/` (empty: the project has no lake pages) |

## The one architectural rule

Logic in `core/` is pure and tested against known answers: small linear programs whose optimal
vertex is computed by hand. Adapters hold no logic. `tests/architecture/` enforces it.

## Contracts that must not break

- `POST /optimize` request and response field names (`OptimizationRequest`, `OptimizationResult`).
- `GET /health` on port 8000 answering 200: the Helm chart's probes use it.
- The image runs the HTTP API with no arguments: the chart sets no command.
- The chart path `helm/diet-optimizer`: the live Argo CD Application watches it.

Contribution sequence: GitHub issue, OpenSpec change, implementation, one PR. See CONTRIBUTING.md.
