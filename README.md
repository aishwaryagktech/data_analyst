# 📊 Data Analyst Agent

> **Capstone Project** — A LangGraph-powered autonomous agent that reads CSV files, writes and executes Python analysis code via a REPL tool, generates charts, and explains findings in plain English. Served via a **Streamlit** conversational UI. Optionally integrates three MCP servers (filesystem, SQLite, Slack) and a FastAPI REST backend.

---

## Table of Contents
1. [Architecture](#architecture)
2. [Project Structure](#project-structure)
3. [Quick Start](#quick-start)
4. [Running Without Docker](#running-without-docker)
5. [Running With Docker](#running-with-docker)
6. [Environment Variables](#environment-variables)
7. [API Reference](#api-reference)
8. [How to Modify the Agent](#how-to-modify-the-agent)
9. [How to Modify the Frontend](#how-to-modify-the-frontend)
10. [Adding a New MCP Server](#adding-a-new-mcp-server)
11. [Running Tests](#running-tests)
12. [Bonus Challenges](#bonus-challenges)

---

## Architecture

```
User → Streamlit UI (streamlit_app.py)
              │
              │  graph.invoke()  ← direct Python call, no HTTP
              ▼
         LangGraph graph
       ┌──────────────┐
       │  Supervisor  │  ← plans analysis, routes graph
       └──────┬───────┘
              ▼
       ┌──────────────┐
       │ Data Loader  │  ← loads CSV, profiles schema
       └──────┬───────┘
              ▼
       ┌──────────────┐
       │   Analyst    │  ← generates + runs Python via REPL
       │  (REPL tool) │  ← retries up to 3× on error
       └──────┬───────┘
              ▼
       ┌──────────────┐
       │  Chart Gen   │  ← matplotlib/seaborn PNGs
       └──────┬───────┘
              ▼
       ┌──────────────┐
       │   Narrator   │  ← plain-English report
       └──────────────┘

Optional REST API (app.py / FastAPI — runs separately):
  POST /api/upload   — profile CSV, create session
  POST /api/chat     — conversational chat endpoint
  GET  /api/charts/  — serve generated chart PNGs

Optional MCP Servers (run alongside):
  • Filesystem MCP (port 8001) — CSV I/O, chart retrieval
  • SQLite MCP    (port 8002) — session history
  • Slack MCP     (port 8003) — report delivery (optional)
```

---

## Project Structure

```
data-analyst-agent/
├── agent/
│   ├── __init__.py           # exports `graph` and `AgentState`
│   ├── graph.py              # LangGraph state machine
│   ├── nodes.py              # all 5 nodes + routing function
│   ├── state.py              # AgentState TypedDict
│   └── tools/
│       ├── __init__.py
│       └── repl.py           # python_repl, save_chart, load_dataframe
│
├── mcp_servers/
│   ├── filesystem_server.py  # SSE MCP: CSV read, chart write
│   ├── sqlite_server.py      # SSE MCP: analysis history
│   └── slack_server.py       # SSE MCP: Slack delivery
│
├── tests/
│   └── test_agent.py         # unit + integration tests
│
├── data/
│   ├── uploads/              # user-uploaded CSVs (gitignored)
│   └── sample/
│       └── superstore_sales.csv
│
├── outputs/
│   └── charts/               # generated PNG charts (gitignored)
│
├── streamlit_app.py          # ✅ Streamlit conversational UI  ← START HERE
├── app.py                    # FastAPI REST backend (optional)
├── pyproject.toml            # Python deps + tool config
├── requirements.txt          # pip-compatible dependency list
├── Dockerfile                # multi-stage build
├── docker-compose.yml        # full-stack orchestration
├── .env.example              # copy to .env and fill in keys
└── .github/workflows/ci.yml  # GitHub Actions CI
```

---

## Quick Start

> **No Node.js required.** The entire UI is Python-only via Streamlit.

### Prerequisites
| Tool | Version |
|------|---------|
| Python | ≥ 3.11 |
| Docker (optional) | ≥ 24 |

### 1. Clone & configure

```bash
git clone https://github.com/your-org/data-analyst-agent.git
cd data-analyst-agent

cp .env.example .env
# Open .env and set your API key (see Environment Variables below)
```

### 2. Create & activate a virtual environment

```bash
# Create
python -m venv venv

# Activate — Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activate — macOS / Linux
source venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -e ".[dev]"
```

### 4. Run the app

```bash
streamlit run streamlit_app.py
```

Open **http://localhost:8501** in your browser, upload a CSV, and start chatting with your data. 🎉

---

## Running Without Docker

### Streamlit UI only (recommended)
The Streamlit app calls the LangGraph agent **directly** — no backend server needed.

```bash
streamlit run streamlit_app.py
```

### Optional: FastAPI REST backend
Only needed if you want to use the REST API separately (e.g., for external integrations).

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### Optional: MCP servers
Only needed if you add MCP tool calls inside the agent nodes.

```bash
# Filesystem MCP
python mcp_servers/filesystem_server.py

# SQLite MCP
python mcp_servers/sqlite_server.py

# Slack MCP (only if SLACK_BOT_TOKEN is set)
python mcp_servers/slack_server.py
```

---

## Running With Docker

```bash
# Build and start everything
docker-compose up --build

# Or run just the backend
docker-compose up backend

# Rebuild after code changes
docker-compose up --build backend
```

Services after `docker-compose up`:
| Service | URL |
|---------|-----|
| Streamlit UI | http://localhost:8501 |
| Backend API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
| Filesystem MCP | http://localhost:8001/sse |
| SQLite MCP | http://localhost:8002/sse |
| Slack MCP | http://localhost:8003/sse |

---

## Environment Variables

Copy `.env.example` to `.env` and fill in **at least one API key**:

```bash
cp .env.example .env
```

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | ✅ (if using Anthropic) | Anthropic API key |
| `GOOGLE_API_KEY` | ✅ (if using Gemini) | Google AI Studio API key |
| `OPENAI_API_KEY` | ✅ (if using OpenAI) | OpenAI API key |
| `PROVIDER` | No | LLM provider: `anthropic` (default), `gemini`, `openai`, `grok`, `openrouter` |
| `ANTHROPIC_MODEL` | No | Model ID (default: `claude-sonnet-4-5`) |
| `DATA_DIR` | No | Where uploaded CSVs are saved (default: `data/uploads`) |
| `CHART_OUTPUT_DIR` | No | Where chart PNGs are saved (default: `outputs/charts`) |
| `SQLITE_DB_PATH` | No | SQLite database path (default: `outputs/history.db`) |
| `SLACK_BOT_TOKEN` | No | Slack bot token (`xoxb-...`) for report delivery |
| `SLACK_CHANNEL_ID` | No | Target Slack channel ID |
| `BACKEND_PORT` | No | FastAPI backend port (default: 8000) |

> [!TIP]
> To switch LLM providers, set `PROVIDER=gemini` (and `GOOGLE_API_KEY`) in `.env`. No code changes needed.

---

## API Reference

> The FastAPI backend (`app.py`) is **optional**. The Streamlit UI does not use it.

### `POST /api/upload`
Profile a CSV and create a new chat session.

**Request** — `multipart/form-data`
```
file  (File)  CSV file
```

**Response**
```json
{
  "session_id":   "uuid-string",
  "filename":     "sales.csv",
  "summary":      "Shape: 100 rows × 8 columns...",
  "column_info":  { "Date": { "dtype": "object", ... }, ... }
}
```

### `POST /api/chat`
Send a follow-up question in an existing session.

**Request** — `application/json`
```json
{ "session_id": "uuid-string", "query": "Plot revenue by category" }
```

**Response**
```json
{
  "report":          "plain-English narrative",
  "analysis_result": "stdout from Python REPL",
  "analysis_code":   "generated pandas code",
  "plan":            "supervisor's step-by-step plan",
  "charts":          ["revenue_by_category.png"],
  "chart_types":     ["bar"],
  "error":           null,
  "session_id":      "uuid-string",
  "csv_filename":    "sales.csv"
}
```

### `GET /api/charts/{filename}`
Serves a generated chart PNG.

### `GET /api/health`
Health check → `{"status": "ok"}`.

Full interactive docs at **http://localhost:8000/docs**.

---

## How to Modify the Agent

### Change the LLM model or provider
In `.env`:
```
PROVIDER=gemini
GOOGLE_API_KEY=your-google-key

# Or stay on Anthropic but switch model:
PROVIDER=anthropic
ANTHROPIC_MODEL=claude-opus-4-5   # more capable, slower
```

### Add a new analysis step
1. Write a new node function in `agent/nodes.py`:
```python
def my_new_node(state: AgentState) -> AgentState:
    # do something with state
    return {**state, "some_field": "some_value"}
```

2. Register it in `agent/graph.py`:
```python
workflow.add_node("my_new_node", my_new_node)
workflow.add_edge("chart_gen", "my_new_node")   # insert after chart_gen
workflow.add_edge("my_new_node", "narrator")
```

3. Add any new fields to `AgentState` in `agent/state.py`.

### Add a new tool to the REPL
In `agent/tools/repl.py`, decorate with `@tool`:
```python
@tool
def my_tool(arg: str) -> str:
    """Describe what this tool does."""
    # implementation
    return result
```

Then import and call it inside any node in `nodes.py`.

### Change the chart output directory
In `.env`:
```
CHART_OUTPUT_DIR=outputs/my_charts
```

### Change retry count
In `agent/nodes.py`:
```python
MAX_RETRIES = 5   # was 3
```

### Change the narrator's tone
Edit the system prompt in the `narrator` function in `agent/nodes.py`.

---

## How to Modify the Frontend

The UI is a single Python file: `streamlit_app.py`.

### Change the color scheme
Edit the `<style>` block injected via `st.markdown(unsafe_allow_html=True)` near the top of `streamlit_app.py`. Key CSS variables:
```css
.stApp { background: #020817; }          /* main background */
/* change #2563eb → your brand colour throughout */
```

### Add a new expander section to assistant messages
In the chat rendering loop inside `streamlit_app.py`, add a new `st.expander` block after the existing ones:
```python
if msg.get("my_new_field"):
    with st.expander("🔍 My New Section"):
        st.markdown(msg["my_new_field"])
```

Then return `"my_new_field"` from `run_agent()`.

### Change the suggestion chips
Edit the `SUGGESTIONS` list near the top of `streamlit_app.py`:
```python
SUGGESTIONS = [
    "Your custom question 1",
    "Your custom question 2",
    ...
]
```

### Run on a different port
```bash
streamlit run streamlit_app.py --server.port 8502
```

---

## Adding a New MCP Server

1. Copy `mcp_servers/filesystem_server.py` as a template.
2. Add your tools inside `list_tools()` and `call_tool()`.
3. Start on a new port (e.g. 8004).
4. Add the service to `docker-compose.yml`.
5. To call it from agent nodes, use `httpx` or the `mcp` client SDK:
```python
import httpx
resp = httpx.post("http://localhost:8004/call", json={"tool": "my_tool", "args": {...}})
```

---

## Running Tests

```bash
# Unit tests only (no API key needed)
pytest tests/ -v -m "not integration"

# All tests including end-to-end (requires API key)
pytest tests/ -v

# Single test class
pytest tests/test_agent.py::TestPythonRepl -v

# With coverage
pip install pytest-cov
pytest tests/ --cov=agent --cov-report=term-missing
```

---

## Bonus Challenges

| Challenge | Hint |
|-----------|------|
| **Human-in-the-loop** | Use `langgraph.graph.interrupt_before=["narrator"]` to pause for user approval before posting to Slack |
| **Streaming responses** | Use `graph.astream()` and Streamlit's `st.write_stream()` for token-by-token output |
| **PostgreSQL MCP** | Add a new MCP server using `asyncpg` that exposes `run_query` and `list_tables` tools |
| **ReAct reflection** | After the analyst node, add a reflection node that critiques the results and optionally re-runs analysis |
| **Multi-CSV joins** | Extend `AgentState` with `csv_paths: List[str]` and update the data loader to support merging |
| **Caching** | Cache REPL results keyed by `(csv_hash, query_hash)` in the SQLite MCP server |
| **Deploy to Cloud** | Deploy on Streamlit Community Cloud — just push to GitHub and connect the repo |

---

## License
MIT — feel free to use, modify, and share for your capstone or production projects.
