"""FastAPI adapter. Import creates no app and opens no socket; call ``create_app()``.

``POST /optimize`` and ``GET /health`` keep the request and response shapes of the original
api-diet-optimizer service, so existing clients and the Helm chart's probes need no change.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from stigler import (
    Nutrient,
    OptimizationError,
    OptimizationRequest,
    OptimizationResult,
    TooManyFoodsError,
    __version__,
    example_request,
    list_nutrients,
    optimize_diet,
    settings,
    telemetry,
)

DESCRIPTION = """\
Finds the cheapest combination of foods whose daily totals of 19 nutrients each fall between a
floor and a ceiling: the diet problem of Stigler (1945), solved exactly as a linear program with
HiGHS.

Food values are **per 100 g** and bounds are **per day**. Units matter: vitamins A (mcg RAE),
D, B12, folate (mcg DFE) and K are in **micrograms**; vitamin E and the minerals in
**milligrams**; protein, carbohydrate, fat and fiber in **grams**. `GET /nutrients` lists them.

Start from `GET /example`, edit it, and send it to `POST /optimize`.

Educational tool, not medical or dietary advice.
"""


class HealthCheckResponse(BaseModel):
    """Reply of ``GET /health``."""

    status: str
    version: str
    message: str


def _error(code: int, kind: str, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=code, content={"error": kind, "message": str(exc), "details": None}
    )


def _solver_failed(_request: Request, exc: Exception) -> JSONResponse:
    return _error(400, "optimization_error", exc)


def _bad_input(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def _unexpected(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": "internal error"})


def _routes(config: settings.Settings) -> APIRouter:
    """Every endpoint. Separate from ``create_app`` to keep each function small."""
    router = APIRouter()

    @router.get("/", summary="Service information")
    def root() -> dict[str, Any]:
        """Name, version and the endpoints this service offers."""
        return {
            "name": "stigler",
            "version": __version__,
            "status": "running",
            "description": "Minimum-cost diet optimizer over 19 nutrients",
            "docs_url": "/docs",
            "endpoints": {
                "optimize": "/optimize",
                "example": "/example",
                "nutrients": "/nutrients",
                "health": "/health",
                "docs": "/docs",
                "redoc": "/redoc",
            },
        }

    @router.get("/health", summary="Health check", tags=["operations"])
    def health() -> HealthCheckResponse:
        """Readiness and liveness probe used by the Helm chart."""
        return HealthCheckResponse(status="healthy", version=__version__, message="stigler is up")

    @router.get("/healthz", summary="Liveness probe", tags=["operations"])
    def healthz() -> dict[str, str]:
        """Liveness probe with the template's shape."""
        return {"status": "ok"}

    @router.get("/version", summary="Package version", tags=["operations"])
    def version() -> dict[str, str]:
        """Return the package version."""
        return {"version": __version__}

    @router.get("/nutrients", summary="Nutrient catalog", tags=["optimization"])
    def nutrients() -> list[Nutrient]:
        """Every nutrient, in solver order, with the unit its values must use."""
        return list_nutrients()

    @router.get("/example", summary="Example request", tags=["optimization"])
    def example() -> OptimizationRequest:
        """A complete, feasible request: 17 common foods against adult DRI bounds."""
        return example_request()

    @router.post("/optimize", summary="Find the cheapest diet", tags=["optimization"])
    def optimize(body: OptimizationRequest) -> OptimizationResult:
        """Solve the diet problem. Status `infeasible` means no mix meets every bound."""
        return optimize_diet(body, config.time_limit, config.max_foods)

    return router


def create_app(config: settings.Settings | None = None) -> FastAPI:
    """Build the application. A factory, so tests need no server."""
    config = config or settings.load()
    app = FastAPI(title="stigler", version=__version__, description=DESCRIPTION)
    app.add_middleware(CORSMiddleware, allow_origins=list(config.cors_origins), allow_methods=["*"])
    app.add_exception_handler(TooManyFoodsError, _solver_failed)
    app.add_exception_handler(OptimizationError, _solver_failed)
    app.add_exception_handler(ValueError, _bad_input)
    app.add_exception_handler(Exception, _unexpected)
    app.include_router(_routes(config))
    telemetry.instrument_app(app)
    return app
