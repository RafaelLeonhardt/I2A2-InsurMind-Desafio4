"""Tool factory for the notas-fiscais Q&A agent.

Tools are built per-session via `build_tools`, closing over the caller's
DuckDBStore and a `figures` list. Plotly figures produced by `plot_data`
are appended to that list rather than returned as tool output, since tool
results only carry text back to the LLM — the Streamlit app reads
`figures` after the graph run finishes to render any charts.
"""
from __future__ import annotations

import plotly.express as px
from langchain_core.tools import tool

from src.data.store import DuckDBStore


def build_tools(store: DuckDBStore, figures: list):
    @tool
    def list_tables() -> str:
        """List the tables available in the data warehouse."""
        return ", ".join(store.list_tables())

    @tool
    def describe_table(table_name: str) -> str:
        """Show column names and types for a given table."""
        return store.describe_table(table_name).to_string(index=False)

    @tool
    def run_sql_query(sql: str) -> str:
        """Run a read-only DuckDB SQL query against the loaded tables and
        return the result as a markdown table. Use `list_tables` and
        `describe_table` first to learn what's available."""
        df = store.query(sql)
        return df.to_markdown(index=False)

    @tool
    def plot_data(sql: str, chart_type: str, x: str, y: str, title: str = "") -> str:
        """Run a SQL query and render the result as a chart for the user.

        chart_type must be one of: "bar", "line", "scatter".
        """
        df = store.query(sql)
        plot_fn = {"bar": px.bar, "line": px.line, "scatter": px.scatter}[chart_type]
        fig = plot_fn(df, x=x, y=y, title=title or None)
        figures.append(fig)
        return f"Rendered a {chart_type} chart with {len(df)} rows."

    return [list_tables, describe_table, run_sql_query, plot_data]
