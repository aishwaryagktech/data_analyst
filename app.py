"""
FastAPI REST backend for the Data Analyst Agent.

Endpoints:
    POST /api/analyze          – Upload CSV + query → full analysis
    GET  /api/charts/{filename} – Serve a generated chart PNG
    GET  /api/history          – List past sessions (via SQLite MCP)
    GET  /api/health           – Health check

Run:
    uvicorn app:app --host 0.0.0.0 --port 8000 --reload
"""

import os
import uuid
import shutil
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from agent import graph, AgentState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory session store for conversational chatbot
# session_id -> {
#     "csv_path": str,
#     "dataframe_summary": str,
#     "column_info": dict,
#     "filename": str,
#     "graph_messages": List[BaseMessage]
# }
SESSIONS = {}


class ChatRequest(BaseModel):
    session_id: str
    query: str

# ── directories ───────────────────────────────────────────────────────────
DATA_DIR = Path(os.getenv("DATA_DIR", "data/uploads"))
CHART_DIR = Path(os.getenv("CHART_OUTPUT_DIR", "outputs/charts"))
FRONTEND_DIR = Path("frontend/dist")

DATA_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

# ── FastAPI app ───────────────────────────────────────────────────────────
app = FastAPI(
    title="Data Analyst Agent API",
    version="1.0.0",
    description="LangGraph + MCP powered data analysis agent",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── API routes ────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a CSV file and profile it to initialize a chat session.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    # Save uploaded file
    csv_path = DATA_DIR / file.filename
    with csv_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    logger.info("Uploaded and profiling: %s", file.filename)

    try:
        from agent.tools.repl import load_dataframe
        _df, summary, col_info = load_dataframe(str(csv_path))
    except Exception as exc:
        logger.exception("Failed to profile CSV")
        raise HTTPException(status_code=500, detail=f"Failed to profile CSV: {str(exc)}")

    # Generate a new chat session ID
    session_id = str(uuid.uuid4())
    SESSIONS[session_id] = {
        "csv_path": str(csv_path),
        "dataframe_summary": summary,
        "column_info": col_info,
        "filename": file.filename,
        "graph_messages": []
    }

    return {
        "session_id": session_id,
        "filename": file.filename,
        "summary": summary,
        "column_info": col_info
    }


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Send a question about the active CSV file in a session.
    Keeps conversation history context.
    """
    session_id = request.session_id
    query = request.query

    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found or expired.")

    session = SESSIONS[session_id]
    logger.info("Chat query for session %s: %s", session_id, query)

    # Append new query to session's messages
    new_message = HumanMessage(content=query)
    messages = session["graph_messages"] + [new_message]

    initial_state: AgentState = {
        "messages": messages,
        "csv_path": session["csv_path"],
        "dataframe_summary": session["dataframe_summary"],
        "column_info": session["column_info"],
        "user_query": query,
        "analysis_plan": "",
        "analysis_code": "",
        "analysis_result": "",
        "chart_paths": [],
        "chart_types": [],
        "final_report": "",
        "error": None,
        "next": "data_loader",
        "iteration": 0,
    }

    try:
        result: AgentState = graph.invoke(initial_state)
    except Exception as exc:
        logger.exception("Graph execution failed")
        raise HTTPException(status_code=500, detail=str(exc))

    # Update session messages using ONLY the clean conversation turn (User query + Final report).
    # This prevents the exponential token growth caused by intermediate prompts accumulating in session history.
    session["graph_messages"] = session["graph_messages"] + [
        HumanMessage(content=query),
        AIMessage(content=result.get("final_report", ""))
    ]

    # Convert absolute chart paths to just filenames for the frontend
    chart_filenames = [Path(p).name for p in result.get("chart_paths", [])]

    return {
        "report":          result.get("final_report", ""),
        "analysis_result": result.get("analysis_result", ""),
        "analysis_code":   result.get("analysis_code", ""),
        "plan":            result.get("analysis_plan", ""),
        "charts":          chart_filenames,
        "chart_types":     result.get("chart_types", []),
        "error":           result.get("error"),
        "session_id":      session_id,
        "csv_filename":    session["filename"],
    }


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    query: str = Form(...),
):
    """
    Upload a CSV file and a natural-language query.
    Returns the analysis report, chart filenames, and raw results.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    # Save uploaded file
    csv_path = DATA_DIR / file.filename
    with csv_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    logger.info("Received query: %s | file: %s", query, file.filename)

    # Build initial state
    initial_state: AgentState = {
        "messages": [HumanMessage(content=query)],
        "csv_path": str(csv_path),
        "dataframe_summary": "",
        "column_info": {},
        "user_query": query,
        "analysis_plan": "",
        "analysis_code": "",
        "analysis_result": "",
        "chart_paths": [],
        "chart_types": [],
        "final_report": "",
        "error": None,
        "next": "data_loader",
        "iteration": 0,
    }

    try:
        result: AgentState = graph.invoke(initial_state)
    except Exception as exc:
        logger.exception("Graph execution failed")
        raise HTTPException(status_code=500, detail=str(exc))

    # Convert absolute chart paths to just filenames for the frontend
    chart_filenames = [Path(p).name for p in result.get("chart_paths", [])]

    return {
        "report":          result.get("final_report", ""),
        "analysis_result": result.get("analysis_result", ""),
        "analysis_code":   result.get("analysis_code", ""),
        "plan":            result.get("analysis_plan", ""),
        "charts":          chart_filenames,
        "chart_types":     result.get("chart_types", []),
        "error":           result.get("error"),
        "csv_filename":    file.filename,
    }


@app.get("/api/charts/{filename}")
async def get_chart(filename: str):
    """Serve a generated chart PNG."""
    path = CHART_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Chart not found.")
    return FileResponse(path, media_type="image/png")


@app.get("/api/sample-datasets")
async def sample_datasets():
    """List bundled sample CSV files."""
    sample_dir = Path("data/sample")
    files = [f.name for f in sample_dir.glob("*.csv")] if sample_dir.exists() else []
    return {"datasets": files}


# ── Serve React frontend (production build) ───────────────────────────────
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        index = FRONTEND_DIR / "index.html"
        return FileResponse(index)
