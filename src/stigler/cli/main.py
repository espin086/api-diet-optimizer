"""Command-line entry point. Parses arguments, calls the package root, prints the answer."""

from __future__ import annotations

import importlib
from enum import StrEnum
from types import ModuleType

import typer
from rich.console import Console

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

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Find the cheapest diet that meets daily nutrient bounds, by linear programming.",
)
console = Console()
INFEASIBLE_EXIT = 5


class OutputFormat(StrEnum):
    """How a command prints data."""

    table = "table"
    json = "json"


FORMAT_OPTION = typer.Option(OutputFormat.table, "--format", help="table or json.")


def _version_callback(value: bool) -> None:
    if value:
        # Plain print: machine-readable, no Rich number colouring under FORCE_COLOR.
        typer.echo(__version__)
        raise typer.Exit


def _need(extra: str, module: str) -> ModuleType:
    """Import an optional module or exit 3 with the install line for uv and pip."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        spec = f"stigler[{extra}]"
        typer.echo(
            f"This command needs the '{extra}' extra. Install it with:\n"
            f'  uv tool install "{spec}"\n  pip install "{spec}"',
            err=True,
        )
        raise typer.Exit(code=3) from exc


def _settings() -> settings.Settings:
    """Load settings or exit 3 naming the variable that is wrong."""
    try:
        return settings.load()
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=3) from exc


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Print the version and exit.",
    ),
) -> None:
    """stigler: the cheapest diet that meets your nutrient bounds."""
    telemetry.setup()


@app.command()
def optimize(
    source: str = typer.Argument(
        "", help="Request JSON file, or - for standard input. Omit for the built-in example."
    ),
    output: OutputFormat = FORMAT_OPTION,
) -> None:
    """Solve a diet problem. Exit 5 when no mix of the foods meets every bound."""
    config = _settings()
    try:
        with telemetry.span("cli.optimize", {"surface": "cli", "cli.command": "optimize"}):
            request = report.read_request(source)
            result = optimize_diet(request, config.time_limit, config.max_foods)
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    except OptimizationError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    _print(result.model_dump_json(indent=2), report.rich_report(result, request), output)
    if result.status != "optimal":
        raise typer.Exit(code=INFEASIBLE_EXIT)


@app.command()
def nutrients(
    output: OutputFormat = FORMAT_OPTION,
) -> None:
    """List the nutrients, in solver order, with the unit each value must use."""
    catalog = list_nutrients()
    payload = report.catalog_json(catalog)
    _print(payload, report.nutrient_catalog_table(catalog), output)


@app.command()
def example() -> None:
    """Print the built-in example request as JSON, to copy and edit."""
    typer.echo(example_request().model_dump_json(indent=2))


def _print(json_text: str, table: object, output: OutputFormat) -> None:
    if output is OutputFormat.json:
        typer.echo(json_text)
    else:
        console.print(table)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Interface to bind. Loopback by default."),
    port: int = typer.Option(8000, help="Port to listen on."),
) -> None:
    """Run the HTTP API with uvicorn (needs the api extra)."""
    uvicorn = _need("api", "uvicorn")
    rest = _need("api", "stigler.rest.app")
    uvicorn.run(rest.create_app(_settings()), host=host, port=port)


@app.command()
def mcp() -> None:
    """Run the MCP server over stdio (needs the mcp extra)."""
    server = _need("mcp", "stigler.mcp_server.server")
    server.build_server(_settings()).run("stdio")


@app.command()
def tui(
    light: bool = typer.Option(False, "--light", help="Start in the light theme."),
) -> None:
    """Open the terminal UI (needs the tui extra)."""
    screen = _need("tui", "stigler.tui.app")
    screen.build_app(light=light, config=_settings()).run()


if __name__ == "__main__":
    app()
