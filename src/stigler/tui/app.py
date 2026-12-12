"""Terminal UI adapter over Textual. One control per public callable; no logic here.

Colors live in ``theme.py`` and layout in ``app.tcss``. Practices: ``docs/TUI.md``.
"""

from __future__ import annotations

from typing import ClassVar

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Footer, Header, Input, Label, Static

from stigler import (
    OptimizationError,
    __version__,
    example_request,
    list_nutrients,
    optimize_diet,
    report,
    settings,
    telemetry,
)
from stigler.tui.theme import DARK, HOUSE_DARK, HOUSE_LIGHT, LIGHT

PROMPT = "Press Enter to solve the built-in example, or name a request file first."

HELP = """\
Enter      Solve the request in the file named in the field
           (leave it empty for the built-in example)
Ctrl+N     Show the nutrient catalog and units
Ctrl+L     Clear the field and the result
Ctrl+T     Switch between the dark and light theme
Ctrl+P     Open the command palette
F1         Show this help
Ctrl+Q     Quit"""


class HelpScreen(ModalScreen[None]):
    """The key list, over the page. Escape closes it."""

    BINDINGS: ClassVar[list[BindingType]] = [Binding("escape,f1", "dismiss", "Close")]

    def compose(self) -> ComposeResult:
        yield Static(HELP, id="help", markup=False)

    def on_mount(self) -> None:
        panel = self.query_one("#help", Static)
        panel.border_title = "Keys"
        panel.border_subtitle = "Esc to close"


class Hero(Vertical):
    """The block that names the app. One per screen."""

    def compose(self) -> ComposeResult:
        yield Label(TuiApp.TITLE, id="hero-title")
        yield Label("The cheapest diet that meets every nutrient bound.", id="hero-tagline")


class TuiApp(App[None]):
    """The terminal screen: pick a request file, solve it, read the diet."""

    TITLE = "stigler"
    SUB_TITLE = f"v{__version__}"
    CSS_PATH = "app.tcss"
    AUTO_FOCUS = "#source"
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+l", "clear", "Clear"),
        Binding("ctrl+n", "nutrients", "Nutrients"),
        Binding("ctrl+t", "toggle_theme", "Theme"),
        Binding("f1", "help", "Help"),
    ]

    def __init__(self, config: settings.Settings | None = None) -> None:
        super().__init__()
        self.config = config or settings.Settings()
        self.register_theme(HOUSE_DARK)
        self.register_theme(HOUSE_LIGHT)
        self.theme = DARK

    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll(id="page"):
            yield Hero(id="hero")
            with Vertical(id="form", classes="card"):
                yield Label("Request file (JSON)", classes="field-label")
                yield Input(placeholder="Empty: the built-in example", id="source")
                with Horizontal(classes="actions"):
                    yield Button("Solve", id="solve", variant="primary")
                    yield Button("Clear", id="clear")
            yield Static(PROMPT, id="result", classes="card", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#form").border_title = "Request"
        self.query_one("#result").border_title = "Result"

    @on(Input.Submitted, "#source")
    @on(Button.Pressed, "#solve")
    def submit(self) -> None:
        """Hand the field's value to the worker. The event loop never waits on the solver."""
        self.run_solve(self.query_one("#source", Input).value)

    @work(thread=True, exclusive=True)
    def run_solve(self, source: str) -> None:
        """Call the public API off the event loop and post the answer back to it."""
        try:
            with telemetry.span("tui.optimize", {"surface": "tui", "tui.action": "optimize"}):
                request = report.read_request(source) if source.strip() else example_request()
                result = optimize_diet(request, self.config.time_limit, self.config.max_foods)
        except (ValueError, OptimizationError) as exc:
            self.call_from_thread(self.show_result, str(exc), "-error", "Error")
        else:
            state = "-ok" if result.status == "optimal" else "-error"
            text = report.text_report(result, request)
            self.call_from_thread(self.show_result, text, state, result.status.capitalize())

    def show_result(self, text: str, state: str, title: str) -> None:
        """Put one answer in the result card. ``state`` is the CSS class that colors it."""
        result = self.query_one("#result", Static)
        result.remove_class("-ok", "-error")
        result.add_class(state)
        result.border_title = title
        result.update(text)

    @on(Button.Pressed, "#clear")
    def action_clear(self) -> None:
        """Empty the field and reset the result card."""
        self.query_one("#source", Input).clear()
        self.query_one("#source", Input).focus()
        result = self.query_one("#result", Static)
        result.remove_class("-ok", "-error")
        result.border_title = "Result"
        result.update(PROMPT)

    def action_toggle_theme(self) -> None:
        """Switch between the two standard themes."""
        self.theme = LIGHT if self.theme == DARK else DARK

    def action_nutrients(self) -> None:
        """Show the nutrient catalog in the result card."""
        self.show_result(report.catalog_text(list_nutrients()), "-ok", "Nutrients")

    def action_help(self) -> None:
        """Open the key list."""
        self.push_screen(HelpScreen())


def build_app(*, light: bool = False, config: settings.Settings | None = None) -> TuiApp:
    """Build the app. Nothing runs until the caller calls ``run()``."""
    telemetry.setup()
    app = TuiApp(config)
    app.theme = LIGHT if light else DARK
    return app
