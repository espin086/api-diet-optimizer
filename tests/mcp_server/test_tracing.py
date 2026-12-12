"""One span per MCP tool call."""

from __future__ import annotations

import anyio
from mcp import Client

from stigler import example_request
from stigler.mcp_server.server import build_server
from stigler.settings import Settings

REQUEST = example_request().model_dump()


def _call(tool: str, arguments: dict[str, object], max_foods: int = 1000) -> bool:
    async def go() -> bool:
        async with Client(build_server(Settings(max_foods=max_foods))) as client:
            return (await client.call_tool(tool, arguments)).is_error

    return anyio.run(go)


def test_tool_call_emits_one_span(spans: object) -> None:
    assert _call("list_nutrients", {}) is False
    (done,) = spans.get_finished_spans()  # type: ignore[attr-defined]
    assert done.name == "mcp.list_nutrients"
    assert dict(done.attributes or {}) == {"surface": "mcp", "mcp.tool": "list_nutrients"}


def test_failed_tool_call_is_an_error_span(spans: object) -> None:
    # A valid request the library refuses: 17 foods against a limit of 1.
    assert _call("optimize_diet", {"request": REQUEST}, max_foods=1) is True
    (done,) = spans.get_finished_spans()  # type: ignore[attr-defined]
    assert done.status.status_code.name == "ERROR"
    assert [e.name for e in done.events] == ["exception"]
