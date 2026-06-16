"""
Tools available to the analyst agent:
  1. python_repl  – execute pandas/numpy code in a sandboxed namespace
  2. save_chart   – render and save a matplotlib/seaborn figure
"""

import io
import sys
import traceback
import uuid
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")          # non-interactive backend for servers
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from langchain.tools import tool

# Directory where chart PNGs are written
CHART_DIR = Path(os.getenv("CHART_OUTPUT_DIR", "outputs/charts"))
CHART_DIR.mkdir(parents=True, exist_ok=True)

# Shared namespace so successive REPL calls share the same DataFrame
_REPL_GLOBALS: dict = {
    "pd": pd,
    "np": np,
    "plt": plt,
    "sns": sns,
    "__builtins__": __builtins__,
}


@tool
def python_repl(code: str) -> str:
    """
    Execute Python code in a persistent namespace that already has:
        pd, np, plt, sns, and any DataFrames loaded by previous calls.

    Returns:
        stdout produced by the code, or the traceback if execution fails.

    Example:
        python_repl("print(df.describe())")
    """
    buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buf
    try:
        exec(code, _REPL_GLOBALS)  # noqa: S102
        output = buf.getvalue()
        return output if output.strip() else "(execution succeeded – no output)"
    except Exception:
        return f"ERROR:\n{traceback.format_exc()}"
    finally:
        sys.stdout = old_stdout


@tool
def save_chart(code: str, filename: str = "") -> str:
    """
    Execute matplotlib/seaborn plotting code and save the figure as a PNG.

    The code should create a figure using plt or sns.  Do NOT call plt.show().
    The tool handles saving and closing the figure automatically.

    Args:
        code:     Plotting code string.  Variables from python_repl are available.
        filename: Optional filename (without extension).  A UUID is used if omitted.

    Returns:
        Absolute path of the saved PNG, or an error message.

    Example:
        save_chart(
            "sns.barplot(data=df, x='category', y='sales'); plt.title('Sales by Category')",
            filename="sales_by_category"
        )
    """
    buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buf
    try:
        plt.figure(figsize=(10, 6))
        exec(code, _REPL_GLOBALS)  # noqa: S102
        name = filename if filename else str(uuid.uuid4())[:8]
        path = CHART_DIR / f"{name}.png"
        plt.tight_layout()
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close("all")
        return str(path.resolve())
    except Exception:
        plt.close("all")
        return f"ERROR saving chart:\n{traceback.format_exc()}"
    finally:
        sys.stdout = old_stdout


def load_dataframe(csv_path: str) -> tuple[pd.DataFrame, str]:
    """
    Load a CSV into the shared REPL namespace and return (df, summary_string).
    Called by the DataLoader node – not exposed as an agent tool directly.
    """
    df = pd.read_csv(csv_path)
    _REPL_GLOBALS["df"] = df

    buf = io.StringIO()
    df.info(buf=buf)
    info_str = buf.getvalue()

    summary = (
        f"Shape: {df.shape[0]} rows × {df.shape[1]} columns\n\n"
        f"Columns & dtypes:\n{df.dtypes.to_string()}\n\n"
        f"Null counts:\n{df.isnull().sum().to_string()}\n\n"
        f"Numeric summary:\n{df.describe().to_string()}\n\n"
        f"First 3 rows:\n{df.head(3).to_string()}"
    )
    column_info = {
        col: {
            "dtype": str(df[col].dtype),
            "nulls": int(df[col].isnull().sum()),
            "unique": int(df[col].nunique()),
            "sample": df[col].dropna().head(3).tolist(),
        }
        for col in df.columns
    }
    return df, summary, column_info
