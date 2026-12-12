"""The terminal UI calls the public API, shows its answer and survives bad input."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from textual.pilot import Pilot
from textual.widgets import Input, Static

from stigler import example_request, list_nutrients, optimize_diet, report, telemetry
from stigler.tui.app import HelpScreen, TuiApp, build_app
from stigler.tui.theme import DARK, LIGHT


def _drive(steps: Callable[[TuiApp, Pilot[None]], Awaitable[None]], *, light: bool = False) -> None:
    """Run ``steps`` against a headless app. Plain asyncio: no test plugin needed."""

    async def go() -> None:
        app = build_app(light=light)
        async with app.run_test(size=(100, 32)) as pilot:
            await steps(app, pilot)

    asyncio.run(go())


async def _submit(app: TuiApp, pilot: Pilot[None], text: str) -> Static:
    app.query_one("#source", Input).value = text
    await pilot.press("enter")
    await pilot.pause()
    await app.workers.wait_for_complete()
    await pilot.pause()
    return app.query_one("#result", Static)


def test_enter_on_an_empty_field_solves_the_example() -> None:
    """Scenario: Enter with no file solves the built-in example and shows the diet."""
    request = example_request()
    expected = report.text_report(optimize_diet(request), request)

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        result = await _submit(app, pilot, "")
        assert str(result.render()) == expected
        assert result.has_class("-ok")
        assert result.border_title == "Optimal"

    _drive(steps)


def test_a_request_file_is_solved(tmp_path: Path) -> None:
    """Scenario: A named request file is read and solved."""
    path = tmp_path / "request.json"
    path.write_text(example_request().model_dump_json())

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        app.query_one("#source", Input).value = str(path)
        await pilot.click("#solve")
        await pilot.pause()
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert str(app.query_one("#result", Static).render()).startswith("Optimal:")

    _drive(steps)


def test_infeasible_request_is_shown_in_the_error_state(tmp_path: Path) -> None:
    payload = example_request().model_dump()
    payload["constraints"]["min_vitamin_d"] = 99
    payload["constraints"]["max_calories"] = 2001
    path = tmp_path / "request.json"
    path.write_text(json.dumps(payload))

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        result = await _submit(app, pilot, str(path))
        assert result.has_class("-error")
        assert result.border_title == "Infeasible"

    _drive(steps)


def test_bad_input_is_shown_as_an_error_and_the_app_keeps_running(tmp_path: Path) -> None:
    """Scenario: Invalid input is an error state, not a crash."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        result = await _submit(app, pilot, str(tmp_path / "missing.json"))
        assert "no such file" in str(result.render())
        assert result.has_class("-error")
        assert result.border_title == "Error"
        result = await _submit(app, pilot, "")
        assert result.has_class("-ok")
        assert not result.has_class("-error")

    _drive(steps)


def test_text_that_looks_like_markup_is_shown_as_typed() -> None:
    """Scenario: Text that looks like markup is shown as typed."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        result = await _submit(app, pilot, "[bold]x[/nope]")
        assert "[bold]x[/nope]" in str(result.render())

    _drive(steps)


def test_ctrl_n_shows_the_nutrient_catalog() -> None:
    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        await pilot.press("ctrl+n")
        await pilot.pause()
        result = app.query_one("#result", Static)
        assert str(result.render()) == report.catalog_text(list_nutrients())
        assert result.border_title == "Nutrients"

    _drive(steps)


def test_clear_resets_the_field_and_the_result() -> None:
    """Scenario: Clear returns the screen to its first state."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        await _submit(app, pilot, "")
        await pilot.press("ctrl+l")
        await pilot.pause()
        result = app.query_one("#result", Static)
        assert app.query_one("#source", Input).value == ""
        assert not result.has_class("-ok")
        assert app.focused is app.query_one("#source", Input)

    _drive(steps)


def test_the_app_starts_in_the_standard_dark_theme_and_toggles() -> None:
    """Scenario: One key switches between the two standard themes."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        assert app.theme == DARK
        await pilot.press("ctrl+t")
        assert app.theme == LIGHT
        await pilot.press("ctrl+t")
        assert app.theme == DARK

    _drive(steps)


def test_light_flag_starts_in_the_light_theme() -> None:
    """Scenario: The light theme can be chosen at start."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        assert app.theme == LIGHT

    _drive(steps, light=True)


def test_help_opens_as_a_modal_and_escape_closes_it() -> None:
    """Scenario: Help is a modal screen."""

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        await pilot.press("f1")
        await pilot.pause()
        assert isinstance(app.screen, HelpScreen)
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, HelpScreen)

    _drive(steps)


def test_every_binding_in_the_footer_has_a_description() -> None:
    """Scenario: Every key the app binds is discoverable."""
    assert all(binding.description for binding in TuiApp.BINDINGS)  # type: ignore[union-attr]


def test_a_solve_is_one_tui_span_without_the_input(monkeypatch: pytest.MonkeyPatch) -> None:
    """Scenario: An action is traced and its input is not recorded."""
    seen: list[tuple[str, dict[str, object]]] = []
    real = telemetry.span

    def spy(name: str, attributes: dict[str, object] | None = None, **kwargs: object):  # type: ignore[no-untyped-def]
        seen.append((name, dict(attributes or {})))
        return real(name, attributes, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(telemetry, "span", spy)

    async def steps(app: TuiApp, pilot: Pilot[None]) -> None:
        await _submit(app, pilot, "")

    _drive(steps)
    assert seen == [("tui.optimize", {"surface": "tui", "tui.action": "optimize"})]
    assert telemetry.allowed(seen[0][1]) == seen[0][1]
