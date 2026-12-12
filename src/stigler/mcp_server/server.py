"""MCP adapter over the official SDK. One tool per public callable; no logic here.

Run with ``stigler mcp`` (stdio). Set-up for Claude Code, Claude Desktop and Codex: ``docs/MCP.md``.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from stigler import (
    Nutrient,
    OptimizationError,
    OptimizationRequest,
    OptimizationResult,
    __version__,
    example_request,
    list_nutrients,
    optimize_diet,
    settings,
    telemetry,
)

INSTRUCTIONS = """\
stigler finds the cheapest mix of foods whose daily nutrient totals all fall within bounds.
Call list_nutrients first: food values are per 100 g and bounds are per day, and units differ
(vitamins A, D, B12, folate and K in micrograms; vitamin E and minerals in milligrams). Call
example_request for a complete request to adapt. A result with status 'infeasible' means no mix
of the given foods meets every bound: widen a bound or add foods. Not medical advice."""


def _bad_input_is_a_tool_error(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap a callable so bad input and solver failures reach the client as tool errors."""

    @functools.wraps(fn)
    def tool(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except (ValueError, OptimizationError) as exc:
            raise ToolError(str(exc)) from exc

    return tool


def _traced(fn: Callable[..., Any], name: str) -> Callable[..., Any]:
    """Wrap a callable in one ``mcp.<name>`` span. Arguments are never attributes."""

    @functools.wraps(fn)
    def tool(*args: Any, **kwargs: Any) -> Any:
        with telemetry.span(f"mcp.{name}", {"surface": "mcp", "mcp.tool": name}):
            return fn(*args, **kwargs)

    return tool


def _register(server: MCPServer, fn: Callable[..., Any], name: str) -> None:
    """Add ``fn`` as tool ``name``, described by its docstring, traced and error-mapped."""
    server.add_tool(
        _bad_input_is_a_tool_error(_traced(fn, name)), name=name, description=fn.__doc__
    )


def build_server(config: settings.Settings | None = None) -> MCPServer:
    """Build the server. Nothing runs until the caller starts a transport."""
    limits = config or settings.load()
    server = MCPServer("stigler", version=__version__, instructions=INSTRUCTIONS)
    telemetry.setup()

    def optimize(request: OptimizationRequest) -> OptimizationResult:
        """Find the cheapest daily diet from the given foods that meets every nutrient bound."""
        return optimize_diet(request, limits.time_limit, limits.max_foods)

    def nutrients() -> list[Nutrient]:
        """List the nutrients, in solver order, with the unit each value must use."""
        return list_nutrients()

    def example() -> OptimizationRequest:
        """Return a complete, feasible example request to adapt."""
        return example_request()

    _register(server, optimize, "optimize_diet")
    _register(server, nutrients, "list_nutrients")
    _register(server, example, "example_request")
    return server
