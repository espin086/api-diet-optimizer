# Runbook: deploy

**Last exercised:** not yet exercised in this repository (inherited from project-template)

Scope: running the application locally or in the container image. Production runs on GKE and
deploys itself: merging to `main` runs `.github/workflows/deploy-gke.yml`, which pushes the image
and commits its tag to `helm/diet-optimizer/values-prod.yaml`, and Argo CD syncs the cluster. For
that path, the setup and the checks are in [DEPLOYMENT.md](../DEPLOYMENT.md).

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
