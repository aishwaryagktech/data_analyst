"""
Streamlit frontend for the Data Analyst Agent.

Replaces the React/Vite frontend.  Calls the LangGraph agent graph
directly — no FastAPI server required.

Run:
    streamlit run streamlit_app.py
"""

import os
import uuid
import shutil
from pathlib import Path

import streamlit as st
from langchain_core.messages import HumanMessage

from agent import graph, AgentState
from agent.tools.repl import load_dataframe

# ── constants ─────────────────────────────────────────────────────────────
DATA_DIR = Path(os.getenv("DATA_DIR", "data/uploads"))
CHART_DIR = Path(os.getenv("CHART_OUTPUT_DIR", "outputs/charts"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

SUGGESTIONS = [
    "Give me a summary of this dataset.",
    "What are the top 5 rows sorted by the largest numeric column?",
    "Show the distribution of values in each column.",
    "Plot a bar chart comparing the key numeric columns.",
]

# ── page config ───────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Data Analyst Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── custom CSS — dark premium theme ───────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Google Font ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ── App background ── */
    .stApp {
        background: #020817;
        color: #e2e8f0;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: #0a0f1e !important;
        border-right: 1px solid #1e293b !important;
    }
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] .stMarkdown li,
    [data-testid="stSidebar"] label {
        color: #94a3b8 !important;
        font-size: 0.8rem;
    }

    /* ── Hide Streamlit chrome ── */
    #MainMenu, footer, header { visibility: hidden; }

    /* ── Chat messages ── */
    [data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
    }

    /* ── User bubble ── */
    [data-testid="stChatMessage"][data-testid*="user"] > div {
        background: #2563eb !important;
        border-radius: 1.25rem 1.25rem 0 1.25rem !important;
        padding: 0.75rem 1.25rem !important;
        color: #ffffff !important;
    }

    /* ── File uploader ── */
    [data-testid="stFileUploader"] {
        border: 2px dashed #1e293b;
        border-radius: 1rem;
        padding: 1.5rem;
        background: #0f172a;
        transition: border-color 0.2s;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: #3b82f6;
    }

    /* ── Text input / chat input ── */
    [data-testid="stChatInput"] textarea {
        background: #0f172a !important;
        color: #e2e8f0 !important;
        border: 1px solid #1e293b !important;
        border-radius: 0.75rem !important;
        font-size: 0.875rem !important;
    }
    [data-testid="stChatInput"] textarea:focus {
        border-color: #3b82f6 !important;
        box-shadow: 0 0 0 3px rgba(59,130,246,0.15) !important;
    }

    /* ── Buttons ── */
    .stButton > button {
        background: #1e293b !important;
        color: #94a3b8 !important;
        border: 1px solid #334155 !important;
        border-radius: 9999px !important;
        font-size: 0.75rem !important;
        font-weight: 600 !important;
        transition: all 0.2s !important;
    }
    .stButton > button:hover {
        background: #2563eb !important;
        color: #ffffff !important;
        border-color: #2563eb !important;
    }

    /* ── Expander ── */
    [data-testid="stExpander"] {
        background: #0f172a !important;
        border: 1px solid #1e293b !important;
        border-radius: 0.75rem !important;
    }
    [data-testid="stExpander"] summary {
        color: #64748b !important;
        font-size: 0.75rem !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* ── Image caption ── */
    .stImage caption {
        color: #475569 !important;
        font-size: 0.7rem !important;
    }

    /* ── Column schema badge ── */
    .dtype-badge {
        display: inline-block;
        background: #1e293b;
        color: #94a3b8;
        padding: 1px 6px;
        border-radius: 4px;
        font-size: 0.68rem;
        font-weight: 700;
        text-transform: uppercase;
        font-family: monospace;
    }

    /* ── Divider ── */
    hr { border-color: #1e293b !important; }

    /* ── Alert / info boxes ── */
    [data-testid="stAlert"] {
        border-radius: 0.75rem !important;
        font-size: 0.8rem !important;
    }

    /* ── Spinner ── */
    [data-testid="stSpinner"] { color: #3b82f6 !important; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width: 5px; height: 5px; }
    ::-webkit-scrollbar-track { background: #0a0f1e; }
    ::-webkit-scrollbar-thumb { background: #1e293b; border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: #334155; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── session state init ─────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "session_id": None,
        "csv_path": None,
        "dataframe_summary": "",
        "column_info": {},
        "filename": None,
        "graph_messages": [],   # list[BaseMessage] — agent conversation history
        "chat_history": [],     # list[dict] — display messages
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ── helpers ───────────────────────────────────────────────────────────────

def reset_session():
    """Clear all session state and rerun."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    _init_state()
    st.rerun()


def run_agent(query: str) -> dict:
    """Invoke the LangGraph agent and return a structured result dict.

    Intentionally starts each call with only the fresh user message so that
    intermediate node messages from prior turns do NOT leak into the LLM
    context of every node — which was causing the agent to echo / conflate
    previous answers.
    """
    initial_state: AgentState = {
        "messages": [HumanMessage(content=query)],   # ← only current turn
        "csv_path": st.session_state.csv_path,
        "dataframe_summary": st.session_state.dataframe_summary,
        "column_info": st.session_state.column_info,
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

    result: AgentState = graph.invoke(initial_state)

    return {
        "content": result.get("final_report", ""),
        "plan": result.get("analysis_plan", ""),
        "code": result.get("analysis_code", ""),
        "output": result.get("analysis_result", ""),
        "charts": [Path(p).name for p in result.get("chart_paths", [])],
        "chart_types": result.get("chart_types", []),
        "error": result.get("error"),
    }

# ── sidebar ───────────────────────────────────────────────────────────────
with st.sidebar:
    # Branding
    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.25rem;">
            <div style="width:32px;height:32px;background:#2563eb;border-radius:10px;
                        display:flex;align-items:center;justify-content:center;font-size:1rem;">
                📊
            </div>
            <div>
                <div style="font-weight:800;font-size:0.95rem;color:#f1f5f9;
                            letter-spacing:-0.02em;">Data Analyst Agent</div>
                <div style="font-size:0.65rem;color:#3b82f6;font-weight:700;
                            text-transform:uppercase;letter-spacing:0.08em;">Conversational</div>
            </div>
        </div>
        <hr style="margin:0.75rem 0;"/>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.filename:
        # Active dataset label
        st.markdown(
            f"""
            <div style="margin-bottom:0.5rem;">
                <div style="font-size:0.65rem;font-weight:700;color:#475569;
                            text-transform:uppercase;letter-spacing:0.08em;
                            margin-bottom:0.3rem;">Active Dataset</div>
                <div style="font-size:0.82rem;font-weight:600;color:#e2e8f0;
                            word-break:break-all;">🗃️ {st.session_state.filename}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Column schema
        col_info = st.session_state.column_info or {}
        if col_info:
            st.markdown(
                f"""
                <div style="font-size:0.65rem;font-weight:700;color:#475569;
                            text-transform:uppercase;letter-spacing:0.08em;
                            margin:0.75rem 0 0.4rem;">
                    📋 Schema — {len(col_info)} columns
                </div>
                """,
                unsafe_allow_html=True,
            )
            for col_name, col_meta in col_info.items():
                dtype = col_meta.get("dtype", col_meta) if isinstance(col_meta, dict) else str(col_meta)
                st.markdown(
                    f"""
                    <div style="display:flex;justify-content:space-between;align-items:center;
                                padding:5px 8px;margin-bottom:3px;border-radius:8px;
                                background:#0f172a;border:1px solid #1e293b;">
                        <span style="font-family:monospace;font-size:0.72rem;
                                     color:#cbd5e1;font-weight:600;">{col_name}</span>
                        <span class="dtype-badge">{dtype}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("<hr style='margin:1rem 0;'/>", unsafe_allow_html=True)

        if st.button("🗑️  New Session", use_container_width=True):
            reset_session()
    else:
        st.markdown(
            """
            <div style="font-size:0.78rem;color:#475569;line-height:1.6;margin-top:0.5rem;">
                Upload a <strong style="color:#94a3b8;">CSV file</strong> to start a
                conversational analysis session.<br/><br/>
                You can ask questions in plain English and the agent will write
                Python code, run it, and explain the results.
            </div>
            """,
            unsafe_allow_html=True,
        )

# ── main content ──────────────────────────────────────────────────────────

if not st.session_state.session_id:
    # ── Upload view ──────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="text-align:center;padding:3rem 1rem 1.5rem;">
            <div style="display:inline-flex;align-items:center;gap:0.5rem;
                        font-size:0.7rem;font-weight:700;text-transform:uppercase;
                        letter-spacing:0.1em;color:#3b82f6;
                        background:rgba(59,130,246,0.08);border:1px solid rgba(59,130,246,0.2);
                        padding:5px 14px;border-radius:999px;margin-bottom:1.25rem;">
                ✨ Data Conversational Agent
            </div>
            <h1 style="font-size:2.5rem;font-weight:800;color:#f1f5f9;
                       letter-spacing:-0.03em;line-height:1.15;margin-bottom:0.9rem;">
                Chat with your data.<br/>Discover hidden insights.
            </h1>
            <p style="font-size:1rem;color:#64748b;max-width:480px;
                      margin:0 auto 2rem;line-height:1.65;">
                Upload any CSV dataset to start an interactive chat session.
                Ask questions, request visualizations, and let the agent reveal
                trends in plain English.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        uploaded = st.file_uploader(
            "Drop your CSV file here or click to browse",
            type=["csv"],
            help="Only CSV files are supported.",
        )

        if uploaded is not None:
            if not uploaded.name.endswith(".csv"):
                st.error("Only CSV files are supported.")
            else:
                with st.spinner("Uploading and profiling your dataset…"):
                    csv_path = DATA_DIR / uploaded.name
                    with open(csv_path, "wb") as f:
                        shutil.copyfileobj(uploaded, f)

                    try:
                        _df, summary, col_info = load_dataframe(str(csv_path))
                    except Exception as exc:
                        st.error(f"Failed to profile CSV: {exc}")
                        st.stop()

                # Persist to session state
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.csv_path = str(csv_path)
                st.session_state.dataframe_summary = summary
                st.session_state.column_info = col_info
                st.session_state.filename = uploaded.name
                st.session_state.graph_messages = []
                st.session_state.chat_history = [
                    {
                        "role": "assistant",
                        "content": (
                            f"👋 **Welcome!** I've uploaded and profiled your dataset: `{uploaded.name}`.\n\n"
                            "I've loaded it as a Pandas DataFrame `df`. "
                            "What would you like to analyze or visualize today?"
                        ),
                        "charts": [],
                        "chart_types": [],
                        "plan": None,
                        "code": None,
                        "output": None,
                        "error": None,
                    }
                ]
                st.rerun()

else:
    # ── Chat view ────────────────────────────────────────────────────────

    # Render all past messages
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "📊"):
            # Safe fallback: support both "content" and legacy "report" key
            st.markdown(msg.get("content") or msg.get("report", ""))

            if msg["role"] == "assistant":
                # Charts
                charts = msg.get("charts") or []
                chart_types = msg.get("chart_types") or []
                if charts:
                    cols = st.columns(min(len(charts), 2))
                    for i, chart_name in enumerate(charts):
                        chart_path = CHART_DIR / chart_name
                        if chart_path.exists():
                            label = chart_types[i] if i < len(chart_types) else "Visualisation"
                            with cols[i % 2]:
                                st.markdown(
                                    f"""
                                    <div style="font-size:0.65rem;font-weight:700;
                                                text-transform:uppercase;letter-spacing:0.08em;
                                                color:#3b82f6;margin-bottom:0.4rem;
                                                display:flex;align-items:center;gap:0.4rem;">
                                        <span style="display:inline-block;width:6px;height:6px;
                                                     border-radius:50%;background:#3b82f6;"></span>
                                        {label}
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )
                                st.image(str(chart_path), width="stretch")

                # Technical details
                plan = msg.get("plan")
                code = msg.get("code")
                output = msg.get("output")
                error = msg.get("error")

                if plan:
                    with st.expander("📋 Analysis Plan"):
                        st.markdown(plan)
                if code:
                    with st.expander("🐍 Python Code"):
                        st.code(code, language="python")
                if output:
                    with st.expander("🖥️ Console Output"):
                        st.code(output, language="text")
                if error:
                    st.error(f"**Execution Error:** {error}")

    # ── Suggestion chips (shown only after first assistant welcome msg) ──
    if len(st.session_state.chat_history) == 1:
        st.markdown(
            "<div style='margin:0.75rem 0 0.25rem;font-size:0.72rem;"
            "color:#475569;font-weight:600;text-transform:uppercase;"
            "letter-spacing:0.06em;'>Try asking:</div>",
            unsafe_allow_html=True,
        )
        cols = st.columns(len(SUGGESTIONS))
        for i, suggestion in enumerate(SUGGESTIONS):
            with cols[i]:
                if st.button(suggestion, key=f"suggestion_{i}"):
                    # Inject as user input and trigger agent
                    st.session_state._pending_query = suggestion
                    st.rerun()

    # ── Handle pending suggestion click ─────────────────────────────────
    if st.session_state.get("_pending_query"):
        pending = st.session_state._pending_query
        st.session_state._pending_query = None

        # Add user message to display history
        st.session_state.chat_history.append(
            {"role": "user", "content": pending, "charts": [], "chart_types": [],
             "plan": None, "code": None, "output": None, "error": None}
        )

        with st.spinner("Writing code, executing queries, and analysing outcomes…"):
            try:
                result = run_agent(pending)
            except Exception as exc:
                result = {
                    "content": f"❌ **Error**: {exc}",
                    "plan": None, "code": None, "output": None,
                    "charts": [], "chart_types": [], "error": str(exc),
                }

        st.session_state.chat_history.append(
            {"role": "assistant", **result}
        )
        st.rerun()

    # ── Chat input ───────────────────────────────────────────────────────
    user_input = st.chat_input(
        "Ask a question about your dataset (e.g., plot category sales in a bar chart)…"
    )

    if user_input:
        # Add user bubble
        st.session_state.chat_history.append(
            {"role": "user", "content": user_input, "charts": [], "chart_types": [],
             "plan": None, "code": None, "output": None, "error": None}
        )

        with st.spinner("Writing code, executing queries, and analysing outcomes…"):
            try:
                result = run_agent(user_input)
            except Exception as exc:
                result = {
                    "content": f"❌ **Error**: {exc}",
                    "plan": None, "code": None, "output": None,
                    "charts": [], "chart_types": [], "error": str(exc),
                }

        st.session_state.chat_history.append(
            {"role": "assistant", **result}
        )
        st.rerun()
