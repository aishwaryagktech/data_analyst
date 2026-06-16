# 🎓 Data Analyst Agent — Student Build Workbook & Capstone Guide

Welcome to the **Data Analyst Agent Capstone Project Workbook**! This step-by-step workbook is designed to guide students through building this premium, LangGraph-powered conversational data analyst agent **from scratch**.

Instead of copying completed code, this guide acts as a curriculum—explaining **what** each file must accomplish, **why** certain architectural choices are made, the precise **data models** and **parameter schemas**, and the **development exercises** required to write the code yourself.

---

## 🎯 Educational Goals & Architecture

By completing this project, you will master:
1. **Stateful Multi-Agent Workflows (LangGraph)**: Orchestrating an analytical pipeline containing a Supervisor, Data Loader, Python Analyst, Chart Generator, and Narrative Storyteller with conditional routing and dynamic retries.
2. **Persistent Python REPL Execution**: Creating sandboxed python execution contexts to dynamically load datasets, run Pandas/NumPy code, and capture standard outputs.
3. **Model Context Protocol (MCP)**: Constructing decoupled servers for local filesystems, sqlite database historical tracking, and Slack messaging pipelines.
4. **FastAPI Conversational Gateways**: Architecting asynchronous endpoints that handle multipart CSV file uploads, manage in-memory chat sessions, and serialize results without exponential token bloat.
5. **Streamlit Conversational UI**: Designing an interactive chat dashboard with a sidebar dataset schema inspector, inline chart previews, and collapsible expanders showing telemetry logs (Analysis Plans, Python code, and Console outputs) — all driven by `st.session_state` without a separate Node.js build step.

---

## 📂 Phase 1: Workspace & Directory Planning

Create the root folder for your project and construct the following layout.

### Directory Structure to Create:
```text
data-analyst-agent/
│
├── agent/                          # Root folder for our LangGraph agent logic
│   ├── __init__.py                 # Exports the compiled graph and AgentState
│   ├── state.py                    # Shared AgentState TypedDict contract
│   ├── llm.py                      # Dynamic LLM Provider configuration proxy
│   ├── nodes.py                    # The 5 nodes (supervisor, loader, analyst, etc.)
│   └── tools/                      # Sandbox REPL and chart tools
│       ├── __init__.py
│       └── repl.py                 # python_repl, save_chart, load_dataframe
│
├── mcp_servers/                    # Independent MCP server scripts
│   ├── filesystem_server.py        # SSE MCP: CSV read and chart write
│   ├── sqlite_server.py            # SSE MCP: Session history DB logger
│   └── slack_server.py             # SSE MCP: Slack delivery channel (optional)
│
├── streamlit_app.py                # Streamlit conversational UI (replaces React frontend)
├── app.py                          # FastAPI application routing gateway (optional REST API)
├── pyproject.toml                  # Python package dependency config
├── Dockerfile                      # Multi-stage production container
└── docker-compose.yml              # Standard stack composition orchestrator
```

---

## 📦 Phase 2: Building the Python Backend

### Step 1: Initialize Virtual Environment & Install Dependencies
First, create an isolated virtual environment to prevent package conflicts.

#### 🛠️ Instructions:
1. Navigate to the root directory `data-analyst-agent/`.
2. Initialize Python's virtual environment module:
   ```bash
   python -m venv venv
   ```
3. Activate the environment:
   * **Windows (PowerShell)**: `.\venv\Scripts\Activate.ps1`
   * **Linux/macOS**: `source venv/bin/activate`
4. Confirm `pyproject.toml` contains the key dependencies, then install the package in editable development mode:
   ```bash
   pip install -e ".[dev]"
   ```

---

### Step 2: Designing the Shared Agent State (`agent/state.py`)
In stateful orchestration, we require a central data structure to pass inputs, intermediate steps, and diagnostic details between active nodes in the graph. We use Python's **TypedDict** joined with **Annotated** list reducers to construct the graph state.

#### 💡 Concepts:
* **TypedDict State**: A typed dictionary representing the structural keys that every LangGraph node has access to.
* **Message Reducers**: When multiple nodes append new messages to conversation logs, LangGraph uses `operator.add` to dynamically merge lists instead of overwriting them.

#### ✍️ Exercises:
Write the state model in `agent/state.py` according to these specifications:

#### 1. Define `AgentState` (TypedDict)
Create a dictionary-based class detailing the following keys:
* `messages` (`Annotated[List[BaseMessage], operator.add]`): The rolling thread of conversational messages.
* `csv_path` (`str`): The server-relative path to the uploaded CSV file.
* `dataframe_summary` (`str`): A multi-line profiled description of rows, columns, unique values, and summary stats.
* `column_info` (`Dict[str, Any]`): An inspection map linking column names to their data types, null counts, and quick sample lists.
* `user_query` (`str`): The primary natural language question submitted by the user.
* `analysis_plan` (`str`): The step-by-step analytical checklist created by the supervisor.
* `analysis_code` (`str`): The Python Pandas/NumPy script generated by the analyst.
* `analysis_result` (`str`): The standard output (stdout) captured from running the analysis code.
* `chart_paths` (`List[str]`): List of absolute paths targeting generated visualization PNG files.
* `chart_types` (`List[str]`): Categorical labels (e.g. `bar`, `line`, `scatter`) identifying chart structures.
* `final_report` (`str`): The user-friendly plain-English markdown report.
* `error` (`Optional[str]`): String representing tracebacks or warnings encountered during tool execution.
* `next` (`str`): Routing token used by supervisor node to orchestrate the next hop (`"data_loader"` or `"END"`).
* `iteration` (`int`): Integer tracker counting analyst execution retries (maximum of 3).

---

### Step 3: Implementing the REPL Execution Sandbox (`agent/tools/repl.py`)
A core skill in agentic AI is giving LLMs the ability to write and run code dynamically on real datasets. You will write a sandboxed execution environment that executes generated Python code blocks and extracts outputs safely.

#### 💡 Concepts:
* **Persistent Globals (`_REPL_GLOBALS`)**: Standard Python `exec()` wipes local variables after running. To share the loaded DataFrame across consecutive user questions, we preserve imports (`pd`, `np`, `plt`, `sns`) and loaded data structures in a persistent global dictionary.
* **Standard Output Redirection**: Using `io.StringIO` and `sys.stdout` lets us trap everything printed inside the LLM code block, returning the evaluation logs back to the agent.
* **Agg Graphic Backend**: By configuring `matplotlib.use("Agg")`, we disable GUI window popups so that visual plotting runs seamlessly inside background threads.

#### ✍️ Exercises:
Build the utilities and tools inside `agent/tools/repl.py`:
1. **Instantiate the Globals Context**: Setup `_REPL_GLOBALS` loaded with pre-imported libraries (`pandas as pd`, `numpy as np`, `matplotlib.pyplot as plt`, `seaborn as sns`).
2. **Implement `python_repl(code: str) -> str`**:
   * Wrap code execution inside `exec(code, _REPL_GLOBALS)`.
   * Capture all printed outputs via `sys.stdout` redirection.
   * Return a descriptive string on success (e.g., return execution message if stdout is empty) or a clean format-traceback string starting with `ERROR:` if code fails.
   * Decorate the function with LangChain's `@tool` wrapper.
3. **Implement `save_chart(code: str, filename: str) -> str`**:
   * Initialize a default canvas size (`plt.figure(figsize=(10, 6))`).
   * Execute the plotting commands inside the `_REPL_GLOBALS` scope.
   * Generate a unique filename using a `uuid` string if `filename` is omitted, and write a PNG to the configured `CHART_DIR`.
   * Ensure standard cleanup by calling `plt.close("all")` inside a `finally` block to prevent resource leaks.
   * Decorate with `@tool`.
4. **Implement `load_dataframe(csv_path: str) -> tuple`**:
   * Read the CSV via Pandas and attach it directly to `_REPL_GLOBALS["df"]`.
   * Programmatically capture a `df.info()` summary structure.
   * Construct a formatted `summary` string containing row shapes, column counts, missing values, descriptive numeric stats (`df.describe()`), and the head preview.
   * Build a detailed `column_info` dictionary mapping each column to its data types, uniqueness metrics, and non-null samples.

---

### Step 4: Coding the Multi-Provider Proxy & LangGraph Graph (`agent/llm.py`, `graph.py` & `nodes.py`)
This phase ties the agent state machine together. You will build a multi-model config selector, implement 5 discrete processing nodes, and compile a robust graph with routing states.

#### 💡 Concepts:
* **Lazy Loading LLM Proxy**: Creating a `LazyLLM` wrapper ensures that model objects are constructed *only* when first invoked, preventing startup exceptions if some environment variables are missing during initial imports.
* **Supervisor Planner Node**: Instead of immediately coding, the supervisor serves as the "brain"—interpreting questions, outlining a plan, and deciding if data profiling is necessary.
* **Analyst Retry Loop Node**: If code execution throws a Python error, the graph routes the error *back* to the analyst, instructing it to inspect the traceback and self-correct (up to 3 times).

```mermaid
flowchart TD
    START([START]) --> supervisor{Supervisor Node}
    supervisor -- next="END" --> END([END])
    supervisor -- next="data_loader" --> data_loader[Data Loader Node]
    data_loader --> analyst[Analyst Node]
    analyst --> route_analyst{route_analyst Edge}
    route_analyst -- "error (retries < 3)" --> analyst
    route_analyst -- "success or max retries" --> chart_gen[Chart Gen Node]
    chart_gen --> narrator[Narrator Node]
    narrator --> END
```

#### ✍️ Exercises:

#### 1. Implement `initialize_llm()` in `agent/llm.py`
* Read `PROVIDER` (or `LLM_PROVIDER`) from the environment, falling back to `"anthropic"`.
* Support `gemini`: Return `ChatGoogleGenerativeAI` targeting `gemini-2.5-flash`.
* Support `grok` / `xai`: Return `ChatOpenAI` configured with target base URL `https://api.x.ai/v1`.
* Support `openrouter`: Return `ChatOpenAI` targeting OpenRouter endpoints.
* Default: Return `ChatAnthropic` targeting `claude-sonnet-4-5`.

#### 2. Implement the `supervisor` Node (`agent/nodes.py`)
* **Inputs**: Receives `AgentState`.
* **Logic**: Formulate a dual-step system prompt demanding a plan and routing decision formatted strictly as a single JSON.
* **Response Handling**: Extract `"plan"` and `"next"`. If JSON parsing fails due to model formatting quirks, implement a robust fallback saving the raw text to the plan and defaulting routing to `"data_loader"`.

#### 3. Implement the `data_loader` Node (`agent/nodes.py`)
* **Inputs**: Receives `AgentState`.
* **Logic**: Locate the `csv_path`. Trigger `load_dataframe()`.
* **Outputs**: Returns the profiled `dataframe_summary` and `column_info`. If parsing fails, logs the error and routes the graph directly to `"END"`.

#### 4. Implement the `analyst` Node (`agent/nodes.py`)
* **Inputs**: Receives `AgentState` containing plan, schema summaries, and optional previous error tracebacks.
* **Logic**:
  1. Guide the LLM with a system prompt detailing sandboxed instructions (e.g., must use print(), no plt.show()).
  2. Append an `error_hint` detailing the previous traceback if the retry `iteration` count is greater than zero.
  3. Clean code markdown blocks safely using a helper utility `clean_code_block()`.
  4. Trigger `python_repl.invoke({"code": code})` to execute.
* **Outputs**: Save `analysis_code` and `analysis_result`. If stdout output starts with `ERROR:`, increment the state's `iteration` counter.

#### 5. Implement the `chart_gen` Node (`agent/nodes.py`)
* **Inputs**: Receives `AgentState`.
* **Logic**: Prompts the visual LLM to suggest up to 3 charts, returned as a JSON array specifying matplotlib/seaborn code, filename keys, and chart formats. Iterate through suggestions, invoke `save_chart.invoke()`, and capture success paths.
* **Outputs**: Returns updated `chart_paths` and `chart_types`.

#### 6. Implement the `narrator` Node (`agent/nodes.py`)
* **Inputs**: Receives `AgentState`.
* **Logic**: Prompts a storyteller agent to synthesize clean, natural, jargon-free business prose based on the captured console calculations.
* **Outputs**: Populates `final_report`.

#### 7. Assemble the workflow Graph (`agent/graph.py`)
* Instantiate a `StateGraph(AgentState)`.
* Register all five nodes (`supervisor`, `data_loader`, `analyst`, `chart_gen`, `narrator`).
* Configure the entry point at `"supervisor"`.
* Declare `add_conditional_edges` on `"supervisor"` checking `s["next"]` to branch to `"data_loader"` or `END`.
* Define a conditional edge for `"analyst"` using a routing helper `route_analyst`:
  ```python
  def route_analyst(state: AgentState) -> str:
      if state.get("error") and state.get("iteration", 0) < MAX_RETRIES:
          return "analyst"
      return "chart_gen"
  ```
* Connect remaining linear transitions (`data_loader` -> `analyst`, `chart_gen` -> `narrator` -> `END`). Compile the graph!

---

### Step 5: Creating the FastAPI Gateway (`app.py`)
The web backend coordinates file uploads, maps active sessions in memory, and triggers our stateful LangGraph agent pipelines.

#### ✍️ Exercises:
Write the FastAPI routes in `app.py` according to these specifications:

#### 1. Setup Session Memory & Storage
* Declare a persistent dictionary `SESSIONS` to track session schemas in memory:
  ```python
  SESSIONS = {}  # session_id -> { csv_path, dataframe_summary, column_info, filename, graph_messages }
  ```
* Set up subdirectories for uploads and charts. Ensure they are dynamically created on startup.

#### 2. Implement `POST /api/upload`
* **Purpose**: Profiles a local CSV dataset to spin up a new chatbot session.
* **Payload**: Accepts a single `UploadFile` multipart file.
* **Logic**: Confirm file type is CSV, save to disk, call `load_dataframe()`, and register details to `SESSIONS[session_id]` with a unique uuid.
* **Response**: Return the `session_id`, database metadata, and structured columns so the frontend is fully populated on load.

#### 3. Implement `POST /api/chat` (Conversational Chatbot Endpoint)
* **Purpose**: Performs a conversational step over the loaded CSV dataset.
* **Payload**: JSON matching `ChatRequest` containing a valid `session_id` and a `query` string.
* **Logic**:
  1. Retrieve the session context from `SESSIONS`. Raise a `404` exception if missing.
  2. Assemble a clean `AgentState` containing historical messages, paths, and profiling keys.
  3. Trigger the LangGraph runtime: `graph.invoke(initial_state)`.
  4. Update `session["graph_messages"]` by appending the user query and the final report.
  > [!TIP]
  > **Token Budget Management**: Do not save the entire, messy LangGraph intermediate message log to the session history. Instead, save only the summarized conversational turns (User query and Final Narrator Report) to prevent prompt length from growing exponentially on each chat interaction.
* **Response**: Return the final report, raw code executions, step plan, chart filenames, and errors.

#### 4. Implement `GET /api/charts/{filename}`
* **Purpose**: Serves generated visualization graphics.
* **Payload**: Accepts a dynamic `filename` string parameter.
* **Response**: Returns a `FileResponse` pointing to the target PNG in chart storage.

---

## 🎨 Phase 3: Building the Streamlit Frontend

Instead of a separate Node.js/React build, the UI is a single Python file (`streamlit_app.py`) that calls the LangGraph agent **directly** — no FastAPI server needed.

### Step 1: Page Config & Session State Initialization

#### 💡 Concepts:
* **`st.session_state`**: Streamlit reruns the entire script on every user interaction. `st.session_state` is the persistent key-value store that survives reruns — it replaces React's `useState`.
* **`st.set_page_config()`**: Must be the very first Streamlit call; sets the browser tab title, icon, layout, and sidebar defaults.

#### ✍️ Exercises:
Set up `streamlit_app.py` with these specs:

#### 1. Configure the Page
Call `st.set_page_config()` with:
* `page_title` = `"Data Analyst Agent"`
* `page_icon` = `"📊"`
* `layout` = `"wide"` (enables full-width layout)
* `initial_sidebar_state` = `"expanded"`

#### 2. Define the Session State Schema
Create an `_init_state()` helper that populates the following keys **only if they are missing** (to survive reruns):
* `session_id` (`None`): UUID string once a file is uploaded.
* `csv_path` (`None`): Server-side path to the saved CSV.
* `dataframe_summary` (`""`): Schema + stats string from `load_dataframe()`.
* `column_info` (`{}`): Column metadata dict from `load_dataframe()`.
* `filename` (`None`): Original uploaded filename.
* `chat_history` (`[]`): List of display message dicts, each with keys: `role`, `content`, `charts`, `chart_types`, `plan`, `code`, `output`, `error`.

Call `_init_state()` at module level so it runs on every rerun.

---

### Step 2: The `run_agent()` Helper

#### 💡 Key Design Decision — No Conversation History Passed to the Graph
Each agent call starts with **only the current user `HumanMessage`** in the `messages` field:
```python
"messages": [HumanMessage(content=query)],  # ← current turn only
```
Do **not** accumulate and re-pass prior turn messages. The agent nodes use
`state.get("messages", [])[:-1]` as LLM history context inside every node — passing the full
prior history causes the LLM to echo or conflate previous answers across questions.
The agent already has `user_query`, `dataframe_summary`, and `column_info` in state to
answer each question correctly and independently.

#### ✍️ Exercises:
Implement `run_agent(query: str) -> dict` that:
1. Builds a clean `AgentState` with `messages = [HumanMessage(content=query)]` and populates `csv_path`, `dataframe_summary`, `column_info`, `user_query`, and resets all work fields.
2. Calls `graph.invoke(initial_state)` and captures the result.
3. Returns a dict with keys: `content` (final_report), `plan`, `code`, `output`, `charts` (filename list), `chart_types`, `error`.

> [!IMPORTANT]
> Use key `"content"` (not `"report"`) in the returned dict so that `chat_history` messages always have a `"content"` key that the renderer reads at `msg["content"]`.

---

### Step 3: The Sidebar

#### ✍️ Exercises:
Build a `with st.sidebar:` block that:
1. Renders the app logo and title using `st.markdown()` with `unsafe_allow_html=True`.
2. When `st.session_state.filename` is set:
   * Shows the active dataset name.
   * Iterates `st.session_state.column_info` and renders each column as a name + dtype badge row (inline HTML spans styled as monospace pills).
   * Shows a **"🗑️ New Session"** button that calls a `reset_session()` helper (clears all `st.session_state` keys and calls `st.rerun()`).
3. When no file is loaded, shows a short onboarding hint.

---

### Step 4: Upload View

#### 💡 Concepts:
* **`st.file_uploader()`**: Returns a `UploadedFile` object (or `None`). Streamlit automatically handles the multipart file transfer internally.
* **`shutil.copyfileobj()`**: Copies the file-like uploaded stream to a local path.

#### ✍️ Exercises:
When `st.session_state.session_id` is `None` (no active session), render:
1. A centred hero heading using `st.markdown()` with HTML.
2. Use `st.columns([1, 2, 1])` to centre a `st.file_uploader()` accepting only `["csv"]` files.
3. On successful upload:
   * Save the file to `DATA_DIR` via `shutil.copyfileobj()`.
   * Call `load_dataframe(str(csv_path))` inside `st.spinner("Profiling dataset…")`.
   * Populate `st.session_state` with `session_id`, `csv_path`, `dataframe_summary`, `column_info`, `filename`.
   * Initialise `chat_history` with a single welcome assistant message.
   * Call `st.rerun()` to switch to the chat view.

---

### Step 5: Chat View

#### 💡 Concepts:
* **`st.chat_message(role)`**: Renders a chat bubble context manager. Nest all content for that turn inside `with st.chat_message(...):` blocks.
* **`st.chat_input()`**: A sticky bottom text input that returns the submitted string (or `None`).
* **`st.expander()`**: A collapsible section — replaces React's accordion toggles.

#### ✍️ Exercises:
When `st.session_state.session_id` is set, render the chat view:

#### 1. Render Chat History
Loop over `st.session_state.chat_history` and for each message:
* Open `with st.chat_message(msg["role"], avatar=...):`
* Call `st.markdown(msg["content"])` to render the message text.
* For assistant messages:
  * If `msg["charts"]` is non-empty, lay out charts using `st.columns(min(len(charts), 2))` and display each with `st.image(str(chart_path), use_container_width=True)`.
  * Add `st.expander("📋 Analysis Plan")` wrapping `st.markdown(plan)` if plan is set.
  * Add `st.expander("🐍 Python Code")` wrapping `st.code(code, language="python")` if code is set.
  * Add `st.expander("🖥️ Console Output")` wrapping `st.code(output, language="text")` if output is set.
  * Show `st.error(...)` if `msg["error"]` is set.

#### 2. Suggestion Chips (First Message Only)
When `len(st.session_state.chat_history) == 1` (only the welcome message), render 4 suggestion buttons in `st.columns(4)`. When clicked, store the text in `st.session_state._pending_query` and call `st.rerun()`.

#### 3. Handle Pending Suggestion
At the top of the chat view, check `st.session_state.get("_pending_query")`. If set:
* Clear it.
* Append the user message to `chat_history`.
* Call `run_agent()` inside `st.spinner()`.
* Append the assistant result to `chat_history`.
* Call `st.rerun()`.

#### 4. Chat Input
Capture `user_input = st.chat_input("Ask a question…")`. If not `None`:
* Append user message to `chat_history`.
* Call `run_agent(user_input)` inside `st.spinner()`.
* Append assistant result to `chat_history`.
* Call `st.rerun()`.

---

### Step 6: Custom CSS (Dark Theme)
Inject a `<style>` block via `st.markdown("...", unsafe_allow_html=True)` after `st.set_page_config()`. Target these selectors:
* `.stApp` — dark obsidian background (`#020817`)
* `[data-testid="stSidebar"]` — slightly lighter dark panel with right border
* `[data-testid="stChatInput"] textarea` — dark background, blue focus ring
* `[data-testid="stExpander"]` — dark card style
* `.stButton > button` — pill-shaped dark buttons with blue hover
* Custom scrollbar styles via `::-webkit-scrollbar`

---

## 🏁 Phase 4: Spin Up, Verify, & Play!

Once all code modules are designed and implemented, verify the integration:

1. **Verify Backend Python Import Syntax**:
   Activate your Python virtual environment and run a quick import check to confirm no syntax or module import errors are present:
   ```bash
   python -c "from agent.graph import graph; print('LangGraph compiled successfully!')"
   ```
2. **Install dependencies** (if not already done):
   ```bash
   pip install -e ".[dev]"
   ```
3. **Start the Streamlit UI** (no separate backend server needed):
   ```bash
   streamlit run streamlit_app.py
   ```
4. **End-to-End Integration Check**:
   * Open a browser to `http://localhost:8501`.
   * Click **Browse files** and upload a sample dataset CSV (e.g., `test_sales_data.csv`).
   * Verify that the **sidebar** dynamically populates with the column names and their dtype badges.
   * Enter a query such as: `"Calculate monthly revenue and save a chart showing the trend."`
   * Watch the spinner pulse as the agent supervisor generates an analysis plan, profiles variables, writes Python code, runs executions, renders a Matplotlib graph, and narrates findings in markdown.
   * Expand the **🐍 Python Code** and **🖥️ Console Output** expanders to inspect generated Pandas syntax and raw stdout!
   * Click **New Session** in the sidebar to reset and try a different dataset.

> [!TIP]
> If you also want to expose a REST API (e.g. for external integrations), you can still run the FastAPI backend separately:
> ```bash
> uvicorn app:app --host 0.0.0.0 --port 8000 --reload
> ```
> The `streamlit_app.py` and `app.py` are fully independent — both call `graph.invoke()` directly.
