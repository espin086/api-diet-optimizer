"""Every setting, declared once. The only module besides ``telemetry`` that reads the environment.

| Variable                   | Default | Meaning                                            |
|----------------------------|---------|----------------------------------------------------|
| ``STIGLER_TIME_LIMIT``     | ``30``  | Seconds the solver may run per request.            |
| ``STIGLER_MAX_FOODS``      | ``1000``| Largest number of foods one request may carry.     |
| ``STIGLER_CORS_ORIGINS``   | ``*``   | Comma-separated origins the HTTP API allows.       |
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from stigler.core.solver import DEFAULT_MAX_FOODS, DEFAULT_TIME_LIMIT


@dataclass(frozen=True)
class Settings:
    """Values the adapters pass to the library. Read with :func:`load`."""

    time_limit: float = DEFAULT_TIME_LIMIT
    max_foods: int = DEFAULT_MAX_FOODS
    cors_origins: tuple[str, ...] = ("*",)


def load(environ: dict[str, str] | None = None) -> Settings:
    """Read settings from ``environ`` (the process environment by default).

    Raises ``ValueError`` naming the variable when a number does not parse or is not positive.
    """
    env = dict(os.environ) if environ is None else environ
    time_limit = _positive(env, "STIGLER_TIME_LIMIT", float, DEFAULT_TIME_LIMIT)
    max_foods = _positive(env, "STIGLER_MAX_FOODS", int, DEFAULT_MAX_FOODS)
    origins = tuple(o.strip() for o in env.get("STIGLER_CORS_ORIGINS", "*").split(",") if o.strip())
    return Settings(time_limit=float(time_limit), max_foods=int(max_foods), cors_origins=origins)


def _positive(
    env: dict[str, str], name: str, kind: type[float] | type[int], default: float
) -> float:
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = kind(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {raw!r}")
    return value
