"""
SQLite MCP Server
=================
Persists analysis sessions so users can replay, compare, and audit past runs.

Schema:
    sessions(id, csv_filename, user_query, plan, result, report, chart_paths, created_at)

Run standalone:
    python mcp_servers/sqlite_server.py
"""

import json
import sqlite3
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.routing import Route
import uvicorn

DB_PATH = Path(os.getenv("SQLITE_DB_PATH", "outputs/history.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

server = Server("sqlite-mcp")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            csv_file    TEXT,
            user_query  TEXT,
            plan        TEXT,
            result      TEXT,
            report      TEXT,
            chart_paths TEXT,
            created_at  TEXT
        )
    """)
    conn.commit()
    return conn


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="save_session",
            description="Persist an analysis session to the database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "csv_file":    {"type": "string"},
                    "user_query":  {"type": "string"},
                    "plan":        {"type": "string"},
                    "result":      {"type": "string"},
                    "report":      {"type": "string"},
                    "chart_paths": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["csv_file", "user_query", "report"],
            },
        ),
        Tool(
            name="list_sessions",
            description="List the 10 most recent analysis sessions.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="get_session",
            description="Retrieve a session by ID.",
            inputSchema={
                "type": "object",
                "properties": {"id": {"type": "integer"}},
                "required": ["id"],
            },
        ),
        Tool(
            name="search_sessions",
            description="Search sessions by keyword in query or report.",
            inputSchema={
                "type": "object",
                "properties": {"keyword": {"type": "string"}},
                "required": ["keyword"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    conn = get_conn()
    try:
        if name == "save_session":
            conn.execute(
                """INSERT INTO sessions
                   (csv_file, user_query, plan, result, report, chart_paths, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    arguments.get("csv_file", ""),
                    arguments.get("user_query", ""),
                    arguments.get("plan", ""),
                    arguments.get("result", ""),
                    arguments.get("report", ""),
                    json.dumps(arguments.get("chart_paths", [])),
                    datetime.utcnow().isoformat(),
                ),
            )
            conn.commit()
            return [TextContent(type="text", text="Session saved.")]

        if name == "list_sessions":
            rows = conn.execute(
                "SELECT id, csv_file, user_query, created_at FROM sessions ORDER BY id DESC LIMIT 10"
            ).fetchall()
            lines = [f"[{r['id']}] {r['csv_file']} | {r['user_query'][:60]} | {r['created_at']}" for r in rows]
            return [TextContent(type="text", text="\n".join(lines) or "No sessions yet.")]

        if name == "get_session":
            row = conn.execute("SELECT * FROM sessions WHERE id=?", (arguments["id"],)).fetchone()
            if not row:
                return [TextContent(type="text", text="Session not found.")]
            data = dict(row)
            data["chart_paths"] = json.loads(data["chart_paths"])
            return [TextContent(type="text", text=json.dumps(data, indent=2))]

        if name == "search_sessions":
            kw = f"%{arguments['keyword']}%"
            rows = conn.execute(
                "SELECT id, csv_file, user_query, created_at FROM sessions WHERE user_query LIKE ? OR report LIKE ? ORDER BY id DESC LIMIT 10",
                (kw, kw),
            ).fetchall()
            lines = [f"[{r['id']}] {r['csv_file']} | {r['user_query'][:60]} | {r['created_at']}" for r in rows]
            return [TextContent(type="text", text="\n".join(lines) or "No matches.")]

    finally:
        conn.close()

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


sse = SseServerTransport("/messages")

async def handle_sse(request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())

app = Starlette(routes=[Route("/sse", endpoint=handle_sse)])

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
