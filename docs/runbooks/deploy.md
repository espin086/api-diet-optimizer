# Runbook: deploy

**Last exercised:** not yet exercised in this repository (inherited from project-template)

Scope: running the application locally or from the container image. There is no hosted
deployment. Merging to `main` publishes the image to Docker Hub
(`.github/workflows/docker-publish.yml`); anyone runs it with `docker run -p 8000:8000`.

## Symptom

A new version must run somewhere, or the HTTP adapter is not answering.

## Impact

Until it runs, nothing serves requests. Callers of `/health` and `/optimize` get a refused connection.

## Check

```bash
git log --oneline -3
stigler --version
make check
```

`make check` passes, and the version matches `src/stigler/__about__.py`.

## Fix

Local path:

1. `uv sync --locked --all-extras`
2. `stigler serve --port 8000`

Container path (needs Docker):

1. `make docker`
2. `docker compose up api`

## Verify

```bash
curl -s http://127.0.0.1:8000/healthz
```

Expected output: `{"status":"ok"}`.

## Escalate

Open an incident issue with the version, the `serve` log and the `curl` output.
See [incident](incident.md).
