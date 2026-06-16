"""
LangGraph nodes for the Data Analyst Agent.

Node execution order (default path):
    supervisor → data_loader → analyst → chart_gen → narrator → END

The supervisor may also route directly to END if the query is trivial.
The analyst node retries up to MAX_RETRIES times on REPL errors.
"""

import os
import json
import logging
from typing import Any

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from .state import AgentState
from .tools.repl import python_repl, save_chart, load_dataframe

logger = logging.getLogger(__name__)

MAX_RETRIES = 3


def clean_code_block(content: str, lang: str = "python") -> str:
    """Safely cleans markdown code block formatting without buggy character-set stripping."""
    content = content.strip()
    prefix = f"```{lang}"
    if content.startswith(prefix):
        content = content[len(prefix):]
    elif content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]
    return content.strip()

# ---------------------------------------------------------------------------
# Shared LLM instance (dynamically configured via PROVIDER env var)
# ---------------------------------------------------------------------------
from .llm import llm


# ---------------------------------------------------------------------------
# 1. SUPERVISOR NODE
# ---------------------------------------------------------------------------
def supervisor(state: AgentState) -> AgentState:
    """
    Receives the user query, creates an analysis plan, and routes to data_loader
    (or END for conversational replies that need no data).
    """
    logger.info("[supervisor] planning analysis for: %s", state.get("user_query"))

    system = SystemMessage(content="""You are a senior data analyst supervisor.
Your job:
1. Read the user's question and the CSV path provided.
2. Write a concise step-by-step analysis plan (max 6 steps).
3. Decide routing: output JSON {"next": "data_loader"} always unless the user
   asks a purely conversational question (then {"next": "END"}).

Respond ONLY with valid JSON:
{
  "plan": "<numbered steps>",
  "next": "data_loader" | "END"
}""")

    human = HumanMessage(content=(
        f"User query: {state['user_query']}\n"
        f"CSV file: {state.get('csv_path', 'not provided')}"
    ))

    history = state.get("messages", [])[:-1]
    response = llm.invoke([system] + history + [human])
    try:
        data = json.loads(response.content)
    except json.JSONDecodeError:
        data = {"plan": response.content, "next": "data_loader"}

    return {
        **state,
        "analysis_plan": data.get("plan", ""),
        "next": data.get("next", "data_loader"),
        "messages": state["messages"] + [human, response],
        "iteration": 0,
    }


# ---------------------------------------------------------------------------
# 2. DATA LOADER NODE
# ---------------------------------------------------------------------------
def data_loader(state: AgentState) -> AgentState:
    """
    Reads the CSV, profiles it, and populates dataframe_summary + column_info.
    """
    csv_path = state.get("csv_path", "")
    logger.info("[data_loader] loading %s", csv_path)

    if not csv_path:
        return {**state, "error": "No CSV path provided.", "next": "END"}

    try:
        _df, summary, col_info = load_dataframe(csv_path)
        return {
            **state,
            "dataframe_summary": summary,
            "column_info": col_info,
            "error": None,
        }
    except Exception as exc:
        logger.exception("[data_loader] failed")
        return {**state, "error": str(exc), "next": "END"}


# ---------------------------------------------------------------------------
# 3. ANALYST NODE  (Python REPL)
# ---------------------------------------------------------------------------
def analyst(state: AgentState) -> AgentState:
    """
    Generates pandas analysis code, executes it in the Python REPL,
    and retries up to MAX_RETRIES times on errors.
    """
    logger.info("[analyst] generating code (iteration %d)", state.get("iteration", 0))

    system = SystemMessage(content="""You are an expert Python data analyst.
Given a DataFrame summary and a user query, write clean pandas/numpy code
that answers the question. The DataFrame is already loaded as `df` in scope.
Also pd, np, plt, sns are imported.

Rules:
- Use print() to surface results (the REPL captures stdout).
- Do NOT call plt.show() or plt.savefig().
- Keep code concise – no comments needed.
- On retry, fix the previous error shown to you.

Respond with ONLY the raw Python code – no markdown fences.""")

    error_hint = ""
    if state.get("error") and state.get("iteration", 0) > 0:
        error_hint = f"\nPrevious error to fix:\n{state['error']}\n"

    human = HumanMessage(content=(
        f"User query: {state['user_query']}\n\n"
        f"Analysis plan:\n{state.get('analysis_plan', '')}\n\n"
        f"DataFrame summary:\n{state.get('dataframe_summary', '')}\n"
        f"{error_hint}"
    ))

    history = state.get("messages", [])[:-1]
    response = llm.invoke([system] + history + [human])
    code = clean_code_block(response.content, "python")

    result = python_repl.invoke({"code": code})

    if result.startswith("ERROR:"):
        iteration = state.get("iteration", 0) + 1
        if iteration >= MAX_RETRIES:
            return {
                **state,
                "analysis_code": code,
                "analysis_result": result,
                "error": result,
                "messages": state["messages"] + [human, response],
            }
        return {
            **state,
            "analysis_code": code,
            "analysis_result": result,
            "error": result,
            "iteration": iteration,
            "messages": state["messages"] + [human, response],
        }

    return {
        **state,
        "analysis_code": code,
        "analysis_result": result,
        "error": None,
        "messages": state["messages"] + [human, response],
    }


# ---------------------------------------------------------------------------
# 4. CHART GENERATOR NODE
# ---------------------------------------------------------------------------
def chart_gen(state: AgentState) -> AgentState:
    """
    Decides which charts to create and generates them via save_chart tool.
    Returns chart_paths list.
    """
    logger.info("[chart_gen] generating charts")

    system = SystemMessage(content="""You are a data visualisation expert.
Given the analysis results and DataFrame summary, decide what charts to create.
Generate up to 3 charts maximum.

For each chart, output a JSON array:
[
  {
    "code": "<matplotlib/seaborn plotting code – no plt.show() or plt.savefig()>",
    "filename": "<snake_case_name>",
    "type": "<bar|line|scatter|heatmap|histogram|box>"
  }
]

The DataFrame is available as `df`. pd, np, plt, sns are imported.
Respond ONLY with the JSON array.""")

    human = HumanMessage(content=(
        f"User query: {state['user_query']}\n\n"
        f"Analysis result:\n{state.get('analysis_result', '')}\n\n"
        f"DataFrame summary:\n{state.get('dataframe_summary', '')}"
    ))

    history = state.get("messages", [])[:-1]
    response = llm.invoke([system] + history + [human])
    chart_paths = []
    chart_types = []

    try:
        raw = clean_code_block(response.content, "json")
        charts = json.loads(raw)
        for ch in charts[:3]:
            path = save_chart.invoke({"code": ch["code"], "filename": ch.get("filename", "")})
            if not path.startswith("ERROR"):
                chart_paths.append(path)
                chart_types.append(ch.get("type", "chart"))
    except Exception:
        logger.exception("[chart_gen] chart generation failed")

    return {
        **state,
        "chart_paths": chart_paths,
        "chart_types": chart_types,
        "messages": state["messages"] + [human, response],
    }


# ---------------------------------------------------------------------------
# 5. NARRATOR NODE
# ---------------------------------------------------------------------------
def narrator(state: AgentState) -> AgentState:
    """
    Converts raw analysis results into a plain-English report that a
    non-technical stakeholder can read.
    """
    logger.info("[narrator] writing final report")

    system = SystemMessage(content="""You are a clear, friendly data storyteller.
Write a concise report (300-500 words) that:
1. Answers the user's original question directly.
2. Highlights the 3 most important findings with specific numbers.
3. Notes any anomalies or surprising patterns.
4. Ends with 2–3 actionable recommendations.

Use plain English. No jargon. Use bullet points for findings.
Do NOT mention code or technical implementation details.""")

    human = HumanMessage(content=(
        f"User question: {state['user_query']}\n\n"
        f"Analysis plan:\n{state.get('analysis_plan', '')}\n\n"
        f"Analysis results:\n{state.get('analysis_result', '')}\n\n"
        f"Charts generated: {', '.join(state.get('chart_types', [])) or 'none'}"
    ))

    history = state.get("messages", [])[:-1]
    response = llm.invoke([system] + history + [human])

    return {
        **state,
        "final_report": response.content,
        "messages": state["messages"] + [human, response],
    }


# ---------------------------------------------------------------------------
# ROUTING FUNCTION  (used by conditional edges in graph.py)
# ---------------------------------------------------------------------------
def route_analyst(state: AgentState) -> str:
    """Retry analyst node if there's an error and retries remain."""
    if state.get("error") and state.get("iteration", 0) < MAX_RETRIES:
        return "analyst"
    return "chart_gen"
