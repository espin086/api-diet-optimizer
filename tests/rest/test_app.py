"""HTTP adapter tests. Behaviour lives in the library; these check wiring only."""

from __future__ import annotations

import subprocess
import sys

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from stigler import (
    OptimizationError,
    __version__,
    example_request,
    list_nutrients,
    optimize_diet,
)
from stigler.rest.app import create_app
from stigler.settings import Settings


def _client(config: Settings | None = None) -> TestClient:
    return TestClient(create_app(config or Settings()), raise_server_exceptions=False)


def test_healthz_and_version() -> None:
    client = _client()
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    version = client.get("/version")
    assert version.status_code == 200
    assert version.json() == {"version": __version__}


BODY = example_request().model_dump()


def test_optimize_matches_library() -> None:
    """Scenario: POST /optimize returns the library's result."""
    response = _client().post("/optimize", json=BODY)
    assert response.status_code == 200
    assert response.json() == optimize_diet(example_request()).model_dump()


def test_infeasible_is_200_with_status() -> None:
    """Scenario: An infeasible request is a 200 with status infeasible, as before."""
    body = example_request().model_dump()
    body["constraints"]["min_vitamin_d"] = 99
    body["constraints"]["max_calories"] = 2001
    response = _client().post("/optimize", json=body)
    assert response.status_code == 200
    assert response.json()["status"] == "infeasible"


def test_invalid_request_is_422() -> None:
    body = example_request().model_dump()
    body["constraints"]["max_iron"] = 1
    response = _client().post("/optimize", json=body)
    assert response.status_code == 422
    assert "max_iron must be greater than min_iron" in response.text


def test_too_many_foods_is_400_with_the_original_error_shape() -> None:
    """Scenario: The food limit answers 400 with error, message and details."""
    response = _client(Settings(max_foods=1)).post("/optimize", json=BODY)
    assert response.status_code == 400
    assert response.json() == {
        "error": "optimization_error",
        "message": "Too many foods: 17 > 1",
        "details": None,
    }


def test_solver_failure_is_400(monkeypatch: pytest.MonkeyPatch) -> None:
    def stopped(*_args: object) -> None:
        raise OptimizationError("Solver stopped without an answer: time limit")

    monkeypatch.setattr("stigler.rest.app.optimize_diet", stopped)
    response = _client().post("/optimize", json=BODY)
    assert response.status_code == 400
    assert response.json()["error"] == "optimization_error"


def test_value_error_from_the_library_is_422(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object) -> None:
        raise ValueError("refused")

    monkeypatch.setattr("stigler.rest.app.optimize_diet", refuse)
    response = _client().post("/optimize", json=BODY)
    assert response.status_code == 422
    assert response.json() == {"detail": "refused"}


def test_health_keeps_the_original_shape() -> None:
    """Scenario: GET /health answers with status healthy and the version."""
    response = _client().get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["version"] == __version__


def test_catalog_example_and_root() -> None:
    client = _client()
    assert [n["key"] for n in client.get("/nutrients").json()] == [n.key for n in list_nutrients()]
    assert client.get("/example").json() == BODY
    root = client.get("/").json()
    assert root["docs_url"] == "/docs"
    assert root["endpoints"]["optimize"] == "/optimize"


def test_cors_origins_come_from_settings() -> None:
    client = _client(Settings(cors_origins=("https://app.example",)))
    ok = client.options(
        "/optimize",
        headers={"Origin": "https://app.example", "Access-Control-Request-Method": "POST"},
    )
    assert ok.headers["access-control-allow-origin"] == "https://app.example"
    other = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_unexpected_error_is_500_without_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object) -> None:
        raise RuntimeError("secret detail")

    monkeypatch.setattr("stigler.rest.app.optimize_diet", boom)
    response = _client().post("/optimize", json=BODY)
    assert response.status_code == 500
    assert response.json() == {"detail": "internal error"}
    assert "secret detail" not in response.text


def test_import_creates_no_app_or_socket() -> None:
    code = (
        "import socket\n"
        "def deny(*a, **k):\n    raise AssertionError('socket opened')\n"
        "socket.socket.connect = deny\nsocket.socket.bind = deny\n"
        "import stigler.rest.app as m\n"
        "from fastapi import FastAPI\n"
        "assert not [v for v in vars(m).values() if isinstance(v, FastAPI)]\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert isinstance(create_app(), FastAPI)
