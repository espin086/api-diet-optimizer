"""MCP adapter tests over the SDK's in-process client. No network, no subprocess."""

from __future__ import annotations

import json
from typing import Any

import anyio
from mcp import Client
from mcp_types import TextContent

from stigler import example_request, list_nutrients, optimize_diet
from stigler.mcp_server.server import build_server
from stigler.settings import Settings

TOOLS = {"optimize_diet", "list_nutrients", "example_request"}


def _call(tool: str, arguments: dict[str, Any], config: Settings | None = None) -> tuple[bool, Any]:
    """Call one tool; return whether it errored and its structured (or text) content."""

    async def go() -> tuple[bool, Any]:
        async with Client(build_server(config or Settings())) as client:
            result = await client.call_tool(tool, arguments)
            if result.structured_content is not None:
                return result.is_error, result.structured_content
            block = result.content[0]
            assert isinstance(block, TextContent)
            return result.is_error, block.text

    return anyio.run(go)


def test_tools_are_listed_with_descriptions_and_instructions() -> None:
    """Scenario: An MCP client sees the three tools and how to use them."""

    async def go() -> tuple[dict[str, str | None], str | None]:
        async with Client(build_server(Settings())) as client:
            listed = await client.list_tools()
            return {t.name: t.description for t in listed.tools}, client.instructions

    tools, instructions = anyio.run(go)
    assert set(tools) == TOOLS
    assert all(tools.values())
    assert instructions is not None
    assert "list_nutrients" in instructions


def test_optimize_tool_matches_library() -> None:
    """Scenario: The optimize_diet tool returns the library's result."""
    is_error, content = _call("optimize_diet", {"request": example_request().model_dump()})
    assert not is_error
    expected = optimize_diet(example_request()).model_dump()
    assert content == expected or json.loads(content) == expected


def test_catalog_and_example_tools_match_library() -> None:
    _, nutrients = _call("list_nutrients", {})
    keys = [n["key"] for n in nutrients["result"]]
    assert keys == [n.key for n in list_nutrients()]
    _, example = _call("example_request", {})
    assert example == example_request().model_dump()


def test_limit_is_a_tool_error_and_the_server_keeps_running() -> None:
    """Scenario: A refused request is a tool error, not a crash."""
    is_error, text = _call(
        "optimize_diet", {"request": example_request().model_dump()}, Settings(max_foods=1)
    )
    assert is_error
    assert "Too many foods" in str(text)


def test_invalid_arguments_are_a_tool_error() -> None:
    is_error, _ = _call("optimize_diet", {"request": {"foods": []}})
    assert is_error
