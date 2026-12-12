# syntax=docker/dockerfile:1.7
# Multi-stage: install the locked dependencies and the project into a virtualenv with uv,
# copy only that virtualenv into a slim runtime stage, run as a non-root user.
# The CLI is the entrypoint and the HTTP API is the default command.

ARG PYTHON_VERSION=3.12

FROM python:${PYTHON_VERSION}-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=0 \
    UV_LINK_MODE=copy
WORKDIR /src
# Dependencies first, so a source-only change reuses this layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-editable --all-extras --no-install-project
COPY README.md LICENSE ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable --all-extras

FROM python:${PYTHON_VERSION}-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"
# Apply Debian security patches so Trivy's fixable CRITICAL/HIGH list is empty.
# hadolint ignore=DL3005
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --create-home app
COPY --from=build /opt/venv /opt/venv
USER 10001:10001
WORKDIR /home/app
EXPOSE 8000
ENTRYPOINT ["stigler"]
# The image's job in production is the HTTP API: the Helm chart in helm/diet-optimizer runs it
# with no args and probes /health on 8000. `docker run <image> --version` still smoke-tests.
CMD ["serve", "--host", "0.0.0.0", "--port", "8000"]

LABEL org.opencontainers.image.source="https://github.com/espin086/api-diet-optimizer" \
      org.opencontainers.image.licenses="MIT"
