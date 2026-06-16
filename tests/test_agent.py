"""
Tests for the Data Analyst Agent.

Run:
    pytest tests/ -v

Env required:
    ANTHROPIC_API_KEY  (set to a real key or use pytest-mock to stub the LLM)
"""

import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Make sure project root is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

SAMPLE_CSV = str(Path(__file__).parent.parent / "data/sample/superstore_sales.csv")


# ── Tool tests (no LLM required) ──────────────────────────────────────────

class TestPythonRepl:
    def test_basic_execution(self):
        from agent.tools.repl import python_repl
        result = python_repl.invoke({"code": "print(1 + 1)"})
        assert "2" in result

    def test_captures_error(self):
        from agent.tools.repl import python_repl
        result = python_repl.invoke({"code": "raise ValueError('boom')"})
        assert "ERROR" in result
        assert "boom" in result

    def test_persistent_namespace(self):
        from agent.tools.repl import python_repl
        python_repl.invoke({"code": "x = 42"})
        result = python_repl.invoke({"code": "print(x)"})
        assert "42" in result

    def test_pandas_available(self):
        from agent.tools.repl import python_repl
        result = python_repl.invoke({"code": "import pandas as pd; print(pd.__version__)"})
        assert "ERROR" not in result


class TestDataLoader:
    def test_load_sample_csv(self):
        from agent.tools.repl import load_dataframe
        df, summary, col_info = load_dataframe(SAMPLE_CSV)
        assert df.shape[0] > 0
        assert "Sales" in df.columns
        assert "Shape:" in summary
        assert "Sales" in col_info

    def test_missing_file_raises(self):
        from agent.tools.repl import load_dataframe
        with pytest.raises(Exception):
            load_dataframe("/nonexistent/file.csv")


# ── Node tests (LLM stubbed) ──────────────────────────────────────────────

def _mock_llm_response(content: str):
    mock = MagicMock()
    mock.content = content
    return mock


def _base_state():
    from langchain_core.messages import HumanMessage
    return {
        "messages": [HumanMessage(content="test")],
        "csv_path": SAMPLE_CSV,
        "dataframe_summary": "",
        "column_info": {},
        "user_query": "What are the top categories by sales?",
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


class TestSupervisorNode:
    def test_routes_to_data_loader(self):
        from agent.nodes import supervisor
        state = _base_state()
        plan_json = '{"plan": "Step 1: load data", "next": "data_loader"}'
        with patch("agent.nodes.llm") as mock_llm:
            mock_llm.invoke.return_value = _mock_llm_response(plan_json)
            result = supervisor(state)
        assert result["next"] == "data_loader"
        assert result["analysis_plan"] == "Step 1: load data"

    def test_routes_to_end_for_conversational(self):
        from agent.nodes import supervisor
        state = {**_base_state(), "user_query": "Hello, how are you?"}
        plan_json = '{"plan": "Greeting only", "next": "END"}'
        with patch("agent.nodes.llm") as mock_llm:
            mock_llm.invoke.return_value = _mock_llm_response(plan_json)
            result = supervisor(state)
        assert result["next"] == "END"


class TestDataLoaderNode:
    def test_loads_csv_correctly(self):
        from agent.nodes import data_loader
        state = _base_state()
        result = data_loader(state)
        assert "Sales" in result["dataframe_summary"]
        assert result["error"] is None

    def test_handles_missing_csv(self):
        from agent.nodes import data_loader
        state = {**_base_state(), "csv_path": "/no/file.csv"}
        result = data_loader(state)
        assert result["error"] is not None


class TestAnalystNode:
    def test_executes_valid_code(self):
        from agent.nodes import analyst
        from agent.tools.repl import load_dataframe
        load_dataframe(SAMPLE_CSV)   # pre-load df into REPL namespace
        state = {
            **_base_state(),
            "analysis_plan": "Aggregate sales by category.",
            "dataframe_summary": "columns: Sales, Category",
        }
        code = "print(df.groupby('Category')['Sales'].sum().sort_values(ascending=False))"
        with patch("agent.nodes.llm") as mock_llm:
            mock_llm.invoke.return_value = _mock_llm_response(code)
            result = analyst(state)
        assert result["error"] is None
        assert "Furniture" in result["analysis_result"] or "Technology" in result["analysis_result"]


class TestRouting:
    def test_route_analyst_on_error(self):
        from agent.nodes import route_analyst
        state = {**_base_state(), "error": "NameError: name 'df' is not defined", "iteration": 0}
        assert route_analyst(state) == "analyst"

    def test_route_to_chart_gen_on_success(self):
        from agent.nodes import route_analyst
        state = {**_base_state(), "error": None, "iteration": 0}
        assert route_analyst(state) == "chart_gen"

    def test_route_to_chart_gen_after_max_retries(self):
        from agent.nodes import route_analyst
        from agent.nodes import MAX_RETRIES
        state = {**_base_state(), "error": "still failing", "iteration": MAX_RETRIES}
        assert route_analyst(state) == "chart_gen"


class TestLLMProviders:
    @pytest.fixture(autouse=True)
    def clean_llm_cache(self):
        # The dynamic llm is a singleton LazyLLM. We reset its cached _llm instance before/after each test.
        from agent.llm import llm
        llm._llm = None
        yield
        llm._llm = None

    def test_gemini_provider(self):
        from agent.llm import llm
        with patch.dict(os.environ, {"PROVIDER": "gemini", "GEMINI_API_KEY": "test-gemini-key", "GEMINI_MODEL": "gemini-2.5-flash"}), \
             patch("langchain_google_genai.ChatGoogleGenerativeAI") as mock_gemini:
            
            _ = llm.llm
            mock_gemini.assert_called_once_with(
                model="gemini-2.5-flash",
                google_api_key="test-gemini-key",
                temperature=0
            )

    def test_grok_provider(self):
        from agent.llm import llm
        with patch.dict(os.environ, {"PROVIDER": "grok", "GROK_API_KEY": "test-grok-key", "GROK_MODEL": "grok-custom"}), \
             patch("langchain_openai.ChatOpenAI") as mock_openai:
            
            _ = llm.llm
            mock_openai.assert_called_once_with(
                model="grok-custom",
                api_key="test-grok-key",
                base_url="https://api.x.ai/v1",
                temperature=0
            )

    def test_openrouter_provider(self):
        from agent.llm import llm
        with patch.dict(os.environ, {"PROVIDER": "openrouter", "OPENROUTER_API_KEY": "test-or-key", "OPENROUTER_MODEL": "or-custom"}), \
             patch("langchain_openai.ChatOpenAI") as mock_openai:
            
            _ = llm.llm
            mock_openai.assert_called_once_with(
                model="or-custom",
                api_key="test-or-key",
                base_url="https://openrouter.ai/api/v1",
                temperature=0
            )

    def test_anthropic_provider(self):
        from agent.llm import llm
        with patch.dict(os.environ, {"PROVIDER": "anthropic", "ANTHROPIC_API_KEY": "test-anth-key", "ANTHROPIC_MODEL": "claude-sonnet-4-5"}), \
             patch("langchain_anthropic.ChatAnthropic") as mock_anthropic:
            
            _ = llm.llm
            mock_anthropic.assert_called_once_with(
                model="claude-sonnet-4-5",
                api_key="test-anth-key",
                temperature=0,
                max_tokens=4096
            )


# ── Integration smoke test ─────────────────────────────────────────────────

@pytest.mark.integration
class TestEndToEnd:
    """Requires real ANTHROPIC_API_KEY – skipped in CI unless flag set."""

    def test_full_graph_run(self):
        if not os.getenv("ANTHROPIC_API_KEY"):
            pytest.skip("ANTHROPIC_API_KEY not set")
        from agent import graph
        from langchain_core.messages import HumanMessage

        initial = {
            "messages": [HumanMessage(content="What are the top 3 categories by total sales?")],
            "csv_path": SAMPLE_CSV,
            "dataframe_summary": "",
            "column_info": {},
            "user_query": "What are the top 3 categories by total sales?",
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
        result = graph.invoke(initial)
        assert result["final_report"], "Expected a final report"
        assert len(result["final_report"]) > 50
