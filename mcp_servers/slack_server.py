"""
Slack MCP Server
================
Posts analysis reports and chart images to a Slack channel.

Requires env vars:
    SLACK_BOT_TOKEN   – xoxb-... token with chat:write + files:write scopes
    SLACK_CHANNEL_ID  – C0123456789

Run standalone:
    python mcp_servers/slack_server.py
"""

import os
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route
import uvicorn

try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False

server = Server("slack-mcp")
SLACK_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_CHANNEL = os.getenv("SLACK_CHANNEL_ID", "")


def get_client() -> "WebClient":
    if not SLACK_AVAILABLE:
        raise RuntimeError("slack_sdk not installed. Run: pip install slack_sdk")
    if not SLACK_TOKEN:
        raise RuntimeError("SLACK_BOT_TOKEN env var not set.")
    return WebClient(token=SLACK_TOKEN)


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="post_report",
            description="Post a plain-text analysis report to the configured Slack channel.",
            inputSchema={
                "type": "object",
                "properties": {
                    "report":   {"type": "string", "description": "The analysis report text."},
                    "title":    {"type": "string", "description": "Optional message title/header."},
                    "channel":  {"type": "string", "description": "Override channel ID (optional)."},
                },
                "required": ["report"],
            },
        ),
        Tool(
            name="post_chart",
            description="Upload a chart PNG to Slack with an optional caption.",
            inputSchema={
                "type": "object",
                "properties": {
                    "chart_path": {"type": "string", "description": "Absolute path to PNG file."},
                    "caption":    {"type": "string", "description": "Caption for the image."},
                    "channel":    {"type": "string", "description": "Override channel ID (optional)."},
                },
                "required": ["chart_path"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    channel = arguments.get("channel") or SLACK_CHANNEL

    if name == "post_report":
        try:
            client = get_client()
            title = arguments.get("title", "📊 Data Analysis Report")
            text = f"*{title}*\n\n{arguments['report']}"
            resp = client.chat_postMessage(channel=channel, text=text, mrkdwn=True)
            return [TextContent(type="text", text=f"Message posted. ts={resp['ts']}")]
        except Exception as exc:
            return [TextContent(type="text", text=f"Slack error: {exc}")]

    if name == "post_chart":
        try:
            client = get_client()
            path = Path(arguments["chart_path"])
            if not path.exists():
                return [TextContent(type="text", text=f"File not found: {path}")]
            resp = client.files_upload_v2(
                channel=channel,
                file=str(path),
                filename=path.name,
                title=arguments.get("caption", path.stem),
            )
            return [TextContent(type="text", text=f"Chart uploaded. file_id={resp['file']['id']}")]
        except Exception as exc:
            return [TextContent(type="text", text=f"Slack error: {exc}")]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())

app = Starlette(routes=[Route("/sse", endpoint=handle_sse)])

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)
