<p align="center">
  <img src="docs/assets/banner.svg" alt="stigler: the cheapest diet that meets every nutrient target, solved exactly" width="100%">
</p>

**Give stigler a list of foods with prices and a daily floor and ceiling for 19 nutrients, and it returns the cheapest mix that meets every bound, or tells you that no mix can.**

[![CI](https://github.com/espin086/api-diet-optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/espin086/api-diet-optimizer/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fespin086%2Fapi-diet-optimizer%2Fbadges%2Fcoverage.json)](https://github.com/espin086/api-diet-optimizer/actions/workflows/ci.yml)
[![CodeQL](https://github.com/espin086/api-diet-optimizer/actions/workflows/codeql.yml/badge.svg)](https://github.com/espin086/api-diet-optimizer/actions/workflows/codeql.yml)
[![License](https://img.shields.io/github/license/espin086/api-diet-optimizer)](https://github.com/espin086/api-diet-optimizer/blob/main/LICENSE)

> Educational and research tool. It is not medical or dietary advice. Nutrient needs depend on
> age, sex, pregnancy, health and medication; talk to a physician or registered dietitian before
> changing what you eat.

## Why it matters

Meeting nutrient targets on a budget is a linear program: costs and nutrient totals are both linear
in the amount of each food. George Stigler posed it in 1945 and could only guess the answer by hand;
the exact optimum took nine clerks 120 days with the then-new simplex method. Today it takes
milliseconds, but planners, students and researchers still end up rebuilding the same model in a
spreadsheet or a notebook, with units (micrograms or milligrams?) as the usual source of error.
stigler is that model, tested against known answers, with the units checked and documented, and
reachable from a script, a terminal, an HTTP client or an AI assistant.

## What you can do with it

| You want to | stigler gives you |
|---|---|
| Price the cheapest adequate diet from foods you can buy | The optimal grams of each food, the daily cost and every nutrient total next to its bounds |
| Know when your targets cannot all be met | Status `infeasible` instead of a misleading near-answer, so you know to widen a bound or add a food |
| Avoid unit mistakes | A nutrient catalog with the unit of every value, and validation that refuses a ceiling below its floor |
| Call it from a service | An HTTP API (`POST /optimize`) with OpenAPI docs, already deployed on GKE through Helm and Argo CD |
| Ask Claude or another assistant to plan a budget diet | An MCP server with three tools: `optimize_diet`, `list_nutrients` and `example_request` |
| Teach or study linear programming | A short, cited write-up of the model in [docs/MODEL.md](docs/MODEL.md) and a library you can import |

## See it in action

The built-in example: 17 common foods against the Dietary Reference Intakes of an adult man.

```text
$ stigler optimize
Optimal: 4.72 per day, 7 foods, 1,674 g in total.
Diet
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━┓
┃ Food                          ┃   Grams ┃ Cost ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━┩
│ Milk, 2%, vitamin D fortified │ 1,250.0 │ 1.25 │
│ Rolled oats                   │   216.9 │ 0.87 │
│ Spinach                       │     3.0 │ 0.07 │
│ Broccoli                      │    94.5 │ 1.70 │
│ Carrots                       │    19.9 │ 0.04 │
│ Sunflower seeds               │    87.6 │ 0.79 │
│ Table salt                    │     2.4 │ 0.00 │
└───────────────────────────────┴─────────┴──────┘
```

Seven of 17 foods carry the whole diet, as linear programming theory predicts: an optimum sits at a
vertex of the feasible region, so it uses at most as many foods as there are binding bounds. Energy,
vitamins A, C, D and K, folate and sodium sit exactly on their floors. The same result in the
terminal UI:

![The terminal UI showing the optimal diet for the built-in example](docs/assets/tui-dark.svg)

## Get started

```bash
git clone https://github.com/espin086/api-diet-optimizer && cd api-diet-optimizer
make install                                  # uv environment from the lock file, git hooks
uv run stigler optimize                       # solve the built-in example
uv run stigler example > my-foods.json        # copy it, edit foods, prices and bounds
uv run stigler optimize my-foods.json --format json
```

[QUICKSTART](QUICKSTART.md) goes from a fresh clone to the HTTP API and the MCP server.

## How it works

With `n` foods and 19 nutrients, let `c` be the price of 100 g of each food, `A` the 19 by `n`
matrix of nutrient content per 100 g, and `l` and `u` the daily floors and ceilings. stigler solves

```text
minimize  cᵀx   subject to   l ≤ A x ≤ u,   x ≥ 0
```

with the HiGHS solver through SciPy, where `x` is the number of 100 g units of each food. The model,
its units and its references are in [docs/MODEL.md](docs/MODEL.md). The solver lives in pure
functions in `src/stigler/core/`; the command line, the HTTP API, the MCP server and the terminal UI
are thin adapters over the same public API, so every surface returns the same answer.

**Built with**
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-000000?logo=modelcontextprotocol&logoColor=white)
![Typer](https://img.shields.io/badge/Typer-000000?logo=typer&logoColor=white)
![Textual](https://img.shields.io/badge/Textual-3F4FD9)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-425CC7?logo=opentelemetry&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-D7FF64?logo=ruff&logoColor=black)
![pre-commit](https://img.shields.io/badge/pre--commit-FAB040?logo=pre-commit&logoColor=black)
![OpenSpec](https://img.shields.io/badge/OpenSpec-444444)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

## Status and roadmap

In use: the HTTP API runs on GKE (see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)). Version 0.2.0 moved
the project onto [project-template](https://github.com/espin086/project-template) and kept the
`POST /optimize` and `GET /health` contracts unchanged. Next:

- **Installable in Claude** ([#11](https://github.com/espin086/api-diet-optimizer/issues/11)): a
  one-step install of the MCP server in Claude Desktop and Claude Code, asking for any API key
  securely at install time.
- **Shadow prices**: report the dual value of each binding bound, the cost of one more unit of that
  nutrient, which tells you which target drives the price.

## For developers

### Every surface, with a command that proves it

Run from a checkout after `make install`.

| Surface | What it is | Prove it |
|---|---|---|
| Library | `optimize_diet`, `list_nutrients`, `example_request` and the models, at `import stigler` | `uv run python -c "import stigler as s; print(s.optimize_diet(s.example_request()).total_cost)"` |
| CLI | `optimize`, `nutrients`, `example`, `serve`, `mcp`, `tui` | `uv run stigler optimize` |
| HTTP API | FastAPI, docs at `/docs`, loopback by default | `uv run stigler serve`, then `curl -s http://127.0.0.1:8000/health` |
| MCP server | Three tools over stdio ([docs/MCP.md](docs/MCP.md)) | `uv run pytest tests/mcp_server -q` |
| Terminal UI | Textual app with a dark and a light theme ([docs/TUI.md](docs/TUI.md)) | `uv run stigler tui` |
| Tracing | OpenTelemetry spans and metrics, off until an endpoint is set | [docs/OBSERVABILITY.md](docs/OBSERVABILITY.md) |
| Quality gate | lint, strict types, tests with an 85% coverage floor, OpenSpec validation | `make check` |

### HTTP API

| Method and path | Does |
|---|---|
| `POST /optimize` | Solve a request; the body is an `OptimizationRequest` (see `GET /example`) |
| `GET /example` | A complete, feasible request to edit |
| `GET /nutrients` | The 19 nutrients, in solver order, with units |
| `GET /health`, `GET /healthz` | Health probes (the Helm chart uses `/health`) |
| `GET /version`, `GET /` | Version and service information |

Status codes: 200 with `status` `optimal` or `infeasible`; 422 for a request that fails validation;
400 with `{"error": "optimization_error", ...}` when the request has too many foods or the solver
stops without an answer. Request and response fields are documented in [docs/API.md](docs/API.md).

### Settings

| Variable | Default | Meaning |
|---|---|---|
| `STIGLER_TIME_LIMIT` | `30` | Seconds the solver may run per request |
| `STIGLER_MAX_FOODS` | `1000` | Largest number of foods in one request |
| `STIGLER_CORS_ORIGINS` | `*` | Comma-separated origins the HTTP API allows |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | unset | Turns on tracing and metrics ([docs/OBSERVABILITY.md](docs/OBSERVABILITY.md)) |

### Install

The adapters are optional extras: `api` for `serve`, `mcp` for `mcp`, `tui` for `tui`, `all` for
all three. Without an extra the command exits 3 and prints the install line.

| Path | Command | Works |
|---|---|---|
| uv tool, from GitHub | `uv tool install "stigler[all] @ git+https://github.com/espin086/api-diet-optimizer"` | now |
| uvx, no install | `uvx --from "stigler[mcp] @ git+https://github.com/espin086/api-diet-optimizer" stigler mcp` | now |
| pip, from GitHub | `pip install "stigler[all] @ git+https://github.com/espin086/api-diet-optimizer"` | now |
| Docker, built locally | `docker build -t stigler . && docker run --rm -p 8000:8000 stigler` | now |
| uv tool or pip, from PyPI | `uv tool install "stigler[all]"` | after the first PyPI release |
| Homebrew | `brew install espin086/tap/stigler` | after a release with `BREW_TAP` set |
| Docker, from a registry | `docker run --rm espin086/stigler --version` | after a release with registry secrets set |

### Layout

```text
src/stigler/      core/ (nutrients, models, solver, example: pure)  cli/ rest/ mcp_server/ tui/ (adapters)
                  report.py (shared layout)  settings.py (environment)  telemetry.py  __about__.py
tests/            core known answers, every adapter, architecture rules, packaging, release and gates
helm/             the chart Argo CD deploys (path is watched by the live Application; do not move)
deploy/           terraform/, crossplane/, argocd/ for the GKE environment (docs/DEPLOYMENT.md)
openspec/         change folders: what each change promises and the tests that prove it
docs/             MODEL, API, DEPLOYMENT, MCP, TUI, OBSERVABILITY, RELEASING, runbooks/
.claude/ .codex/  agent rules, hooks and skills shared with project-template (docs/HARNESS.md)
```

### How work flows

Issue, then a branch named for it, then an OpenSpec change folder, then code with tests, then
`make check`, a local self-review and one pull request that closes the issue. The details are in
[CONTRIBUTING.md](CONTRIBUTING.md); [docs/HARNESS.md](docs/HARNESS.md) explains the hooks that
enforce it. A weekly pull request from `template-sync.yml` brings in improvements from
project-template, and `.templatesyncignore` keeps this project's own files out of it.

### Read next

[QUICKSTART](QUICKSTART.md), [MODEL](docs/MODEL.md), [API](docs/API.md),
[DEPLOYMENT](docs/DEPLOYMENT.md), [MCP](docs/MCP.md), [runbooks](docs/runbooks/README.md),
[CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md).

## License

[MIT](LICENSE)
