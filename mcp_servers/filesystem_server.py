"""
Filesystem MCP Server
=====================
Exposes read/write operations on the data/ and outputs/ directories
so the LangGraph agent can load CSVs and retrieve chart PNGs via MCP.

Run standalone:
    python mcp_servers/filesystem_server.py

Then reference in mcp_config.json as:
    { "url": "http://localhost:8001/sse", "name": "filesystem-mcp" }
"""

import os
import base64
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent, ImageContent
from starlette.applications import Starlette
from starlette.routing import Route
import uvicorn

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
OUTPUT_DIR = Path(os.getenv("CHART_OUTPUT_DIR", "outputs/charts"))

server = Server("filesystem-mcp")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="read_csv",
            description="Read a CSV file from the data/ directory and return its contents.",
            inputSchema={
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "CSV filename (e.g. sales.csv)"}
                },
                "required": ["filename"],
            },
        ),
        Tool(
            name="list_files",
            description="List available CSV files in the data/ directory.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="read_chart",
            description="Return a chart PNG as a base64-encoded image.",
            inputSchema={
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "PNG filename in outputs/charts/"}
                },
                "required": ["filename"],
            },
        ),
        Tool(
            name="list_charts",
            description="List generated chart PNG files in the outputs/charts/ directory.",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    if name == "list_files":
        files = [f.name for f in DATA_DIR.glob("*.csv")]
        return [TextContent(type="text", text="\n".join(files) or "No CSV files found.")]

    if name == "read_csv":
        path = DATA_DIR / arguments["filename"]
        if not path.exists():
            return [TextContent(type="text", text=f"File not found: {arguments['filename']}")]
        return [TextContent(type="text", text=path.read_text())]

    if name == "list_charts":
        files = [f.name for f in OUTPUT_DIR.glob("*.png")]
        return [TextContent(type="text", text="\n".join(files) or "No charts generated yet.")]

    if name == "read_chart":
        path = OUTPUT_DIR / arguments["filename"]
        if not path.exists():
            return [TextContent(type="text", text=f"Chart not found: {arguments['filename']}")]
        encoded = base64.b64encode(path.read_bytes()).decode()
        return [ImageContent(type="image", data=encoded, mimeType="image/png")]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


# ── Starlette app with SSE transport ──────────────────────────────────────
sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())

app = Starlette(routes=[Route("/sse", endpoint=handle_sse)])

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
