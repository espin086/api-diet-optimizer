"""CLI adapter tests. Behaviour lives in core; these check wiring only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from stigler import (
    OptimizationError,
    OptimizationRequest,
    __version__,
    example_request,
    list_nutrients,
    optimize_diet,
)
from stigler.cli.main import app

runner = CliRunner()


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_optimize_without_a_file_solves_the_example() -> None:
    """Scenario: The CLI solves the built-in example and prints the diet."""
    result = runner.invoke(app, ["optimize"])
    assert result.exit_code == 0, result.output
    assert result.stdout.startswith("Optimal:")
    assert "Rolled oats" in result.stdout


def test_optimize_json_matches_the_library(tmp_path: Path) -> None:
    """Scenario: --format json prints the same result the library returns."""
    path = tmp_path / "request.json"
    path.write_text(example_request().model_dump_json())
    result = runner.invoke(app, ["optimize", str(path), "--format", "json"])
    assert result.exit_code == 0
    assert json.loads(result.stdout) == optimize_diet(example_request()).model_dump()


def test_optimize_reads_standard_input() -> None:
    result = runner.invoke(app, ["optimize", "-"], input=example_request().model_dump_json())
    assert result.exit_code == 0
    assert "Optimal:" in result.stdout


def test_infeasible_exits_5(tmp_path: Path) -> None:
    """Scenario: An infeasible request exits 5 and says how to fix it."""
    payload = example_request().model_dump()
    payload["constraints"]["min_vitamin_d"] = 99
    payload["constraints"]["max_calories"] = 2001
    path = tmp_path / "request.json"
    path.write_text(json.dumps(payload))
    result = runner.invoke(app, ["optimize", str(path)])
    assert result.exit_code == 5
    assert "Infeasible" in result.stdout


@pytest.mark.parametrize("content", ["{", "{}"])
def test_bad_input_exits_2_without_traceback(tmp_path: Path, content: str) -> None:
    path = tmp_path / "request.json"
    path.write_text(content)
    result = runner.invoke(app, ["optimize", str(path)])
    assert result.exit_code == 2
    assert "error:" in result.output
    assert "Traceback" not in result.output


def test_missing_file_exits_2() -> None:
    result = runner.invoke(app, ["optimize", "no-such-file.json"])
    assert result.exit_code == 2
    assert "no such file" in result.output


def test_solver_failure_exits_1(monkeypatch: pytest.MonkeyPatch) -> None:
    def stopped(*_args: object) -> None:
        raise OptimizationError("Solver stopped without an answer: time limit")

    monkeypatch.setattr("stigler.cli.main.optimize_diet", stopped)
    result = runner.invoke(app, ["optimize"])
    assert result.exit_code == 1
    assert "time limit" in result.output


def test_settings_are_passed_to_the_solver(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: STIGLER_MAX_FOODS limits the CLI too."""
    monkeypatch.setenv("STIGLER_MAX_FOODS", "2")
    result = runner.invoke(app, ["optimize"])
    assert result.exit_code == 2
    assert "Too many foods: 17 > 2" in result.output


def test_bad_setting_exits_3(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STIGLER_TIME_LIMIT", "soon")
    result = runner.invoke(app, ["optimize"])
    assert result.exit_code == 3
    assert "STIGLER_TIME_LIMIT" in result.output


@pytest.mark.parametrize("fmt", ["table", "json"])
def test_nutrients_lists_the_catalog(fmt: str) -> None:
    result = runner.invoke(app, ["nutrients", "--format", fmt])
    assert result.exit_code == 0
    assert "mcg RAE" in result.stdout
    if fmt == "json":
        assert [n["key"] for n in json.loads(result.stdout)] == [n.key for n in list_nutrients()]


def test_example_prints_a_valid_request() -> None:
    result = runner.invoke(app, ["example"])
    assert result.exit_code == 0
    assert OptimizationRequest.model_validate_json(result.stdout) == example_request()


def test_serve_defaults_to_loopback(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []
    monkeypatch.setattr("uvicorn.run", lambda app, **kw: calls.append({"app": app, **kw}))
    result = runner.invoke(app, ["serve"])
    assert result.exit_code == 0
    assert calls[0]["host"] == "127.0.0.1"
    assert calls[0]["port"] == 8000


def test_serve_passes_host_and_port(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[dict[str, object]] = []
    monkeypatch.setattr("uvicorn.run", lambda app, **kw: calls.append(kw))
    result = runner.invoke(app, ["serve", "--host", "0.0.0.0", "--port", "9000"])  # noqa: S104
    assert result.exit_code == 0
    assert calls[0] == {"host": "0.0.0.0", "port": 9000}  # noqa: S104


def test_serve_without_api_extra_exits_3_with_install_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "uvicorn", None)
    result = runner.invoke(app, ["serve"])
    assert result.exit_code == 3
    assert 'uv tool install "stigler[api]"' in result.output
    assert 'pip install "stigler[api]"' in result.output


def test_mcp_without_extra_exits_3_with_install_line(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "stigler.mcp_server.server", None)
    result = runner.invoke(app, ["mcp"])
    assert result.exit_code == 3
    assert 'uv tool install "stigler[mcp]"' in result.output
    assert 'pip install "stigler[mcp]"' in result.output


def test_tui_without_extra_exits_3_with_install_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: The extra is missing."""
    monkeypatch.setitem(sys.modules, "stigler.tui.app", None)
    result = runner.invoke(app, ["tui"])
    assert result.exit_code == 3
    assert 'uv tool install "stigler[tui]"' in result.output
    assert 'pip install "stigler[tui]"' in result.output


@pytest.mark.parametrize(("args", "light"), [(["tui"], False), (["tui", "--light"], True)])
def test_tui_builds_the_app_in_the_chosen_theme_and_runs_it(
    monkeypatch: pytest.MonkeyPatch, args: list[str], light: bool
) -> None:
    """Scenario: The command opens the app."""
    from stigler.tui import app as screen
    from stigler.tui.theme import DARK, LIGHT

    started: list[str] = []
    monkeypatch.setattr(screen.TuiApp, "run", lambda self: started.append(self.theme))
    result = runner.invoke(app, args)
    assert result.exit_code == 0
    assert started == [LIGHT if light else DARK]
