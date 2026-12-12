# Quickstart

From a fresh clone to a solved diet, the HTTP API and a trace. Each stage ends with the output you
should see. CI runs stages 1 to 3 on every pull request (`quickstart` job in
`.github/workflows/ci.yml`).

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).

## Stage 1: Install

```bash
git clone https://github.com/espin086/api-diet-optimizer
cd api-diet-optimizer
uv sync --locked --all-extras
uv run stigler --version
```

Expected output:

```text
0.2.0
```

## Stage 2: Solve a diet

Solve the built-in example (17 foods against adult Dietary Reference Intakes):

```bash
uv run stigler optimize
```

The first line of the output, followed by the diet and nutrient tables:

```text
Optimal: 4.72 per day, 7 foods, 1,674 g in total.
```

Then make it yours. Write the example to a file, change foods, prices or bounds, and solve it. Food
values are per 100 g and bounds are per day; `uv run stigler nutrients` lists the unit of each.

```bash
uv run stigler example > my-foods.json
uv run stigler optimize my-foods.json --format json
```

When no mix of your foods can meet every bound, the status is `infeasible` and the command exits 5.
Expected output of the JSON command, first lines:

```text
{
  "status": "optimal",
  "total_cost": 4.72,
```

## Stage 3: Serve the API

```bash
uv run stigler serve --port 8000
```

In another terminal, fetch the example and post it back to the optimizer:

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/example | curl -s -X POST http://127.0.0.1:8000/optimize -H 'content-type: application/json' -d @- | head -c 40
```

Interactive docs are at <http://127.0.0.1:8000/docs>. Expected output of the two `curl` lines:

```text
{"status":"healthy","version":"0.2.0","message":"stigler is up"}
{"status":"optimal","total_cost":4.72,"o
```

## Stage 4: See a trace

Needs Docker for the local Grafana stack, and the `otel` extra (installed by `--all-extras` in
stage 1). The full explanation is in [docs/OBSERVABILITY.md](docs/OBSERVABILITY.md).

```bash
docker compose --profile observability up -d lgtm
OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318 uv run stigler serve --port 8000
curl -s http://127.0.0.1:8000/healthz
```

Then open <http://127.0.0.1:3000>, go to Explore, choose the Tempo data source and find the span
`http.GET /healthz` for service `stigler`. Expected output of `curl`:

```text
{"status":"ok"}
```

## Next

- Use it from Claude Code, Claude Desktop or Codex: [docs/MCP.md](docs/MCP.md).
- The model and its sources: [docs/MODEL.md](docs/MODEL.md).
- Every request and response field: [docs/API.md](docs/API.md).
