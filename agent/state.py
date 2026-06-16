from typing import TypedDict, Annotated, List, Optional, Dict, Any
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    """Shared state passed between all LangGraph nodes."""
    messages: Annotated[List[BaseMessage], operator.add]  # conversation history
    csv_path: str                     # path to uploaded CSV file
    dataframe_summary: str            # schema + stats string
    column_info: Dict[str, Any]       # column names, dtypes, null counts
    user_query: str                   # original user question
    analysis_plan: str                # supervisor's step-by-step plan
    analysis_code: str                # generated pandas code
    analysis_result: str              # stdout from REPL execution
    chart_paths: List[str]            # saved PNG file paths
    chart_types: List[str]            # chart types chosen
    final_report: str                 # plain-English narrative
    error: Optional[str]              # last error, if any
    next: str                         # routing signal for conditional edges
    iteration: int                    # retry counter
