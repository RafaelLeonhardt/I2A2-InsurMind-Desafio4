# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Desafio 4 (I2A2 course): a Streamlit app that lets a user upload a ZIP of
notas fiscais (Brazilian invoice) CSVs — a header table, an items table,
and optionally a data dictionary — and ask questions about them in natural
language. The grading criterion is agent architecture and correct tool use,
not visual polish. See [README.md](README.md) for the full stack rationale.

## Commands

```bash
# setup (first time)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set OPENAI_API_KEY

# run the app
streamlit run app.py

# tests
pytest                          # whole suite
pytest tests/test_ingest.py -v  # single file
pytest tests/test_ingest.py::test_ingest_zip_registers_table  # single test
```

There is no lint/format tooling configured yet.

## Architecture

Data flow: **uploaded ZIP → `src/data/ingest.py` → `src/data/store.py` (DuckDB) → `src/agent/graph.py` (LangGraph agent) → `app.py` (Streamlit chat UI)**.

- `src/data/ingest.py` — extracts CSVs from the uploaded ZIP and hands them
  to the store. Every CSV becomes a table, including a data dictionary if
  present; table names are the slugified filename (lowercase, non-alnum → `_`).
- `src/data/store.py` — `DuckDBStore` wraps one DuckDB connection. Registering
  a dataframe both creates a DuckDB table (queried by the agent) and writes a
  Parquet copy under `data/processed/`. This is the only place that touches
  DuckDB directly — table names created here are exactly what the agent's SQL
  tool will see via `list_tables`/`describe_table`.
- `src/agent/tools.py` — `build_tools(store, figures)` is a factory, not a
  static list: tools close over the caller's `DuckDBStore` and a `figures`
  list. This exists because LangChain tools can only return text to the LLM,
  but `plot_data` needs to hand a Plotly figure back to Streamlit — it appends
  to `figures` as a side effect instead of returning it. `app.py` reads
  `figures` after the graph run to render charts. Keep this pattern if adding
  tools that produce non-text output.
- `src/agent/graph.py` — builds the agent via `langgraph.prebuilt.create_react_agent`
  (not a hand-rolled graph); `ask()` is the single entrypoint the UI calls,
  and it allocates a fresh `figures` list per question.
- `app.py` — owns Streamlit session state (`st.session_state.history`) and the
  cached `DuckDBStore` (`@st.cache_resource`, one store per server process,
  shared across reruns). It never talks to DuckDB directly — only through
  `ingest_zip` and `ask`.

Runtime data (`data/raw/`, `data/processed/`, `*.duckdb`) is gitignored —
it's derived from whatever the user uploads in a given session, not source.

## Conventions

- New tables are always named via `_slugify` in `ingest.py` — don't hardcode
  table names elsewhere; discover them through `store.list_tables()`.
- The agent's system prompt (`src/agent/prompts.py`) tells it to inspect
  schema before writing SQL and to never guess numbers — if you add tools,
  keep that discipline (compute via `run_sql_query`, don't let the LLM
  fabricate results).
- `OPENAI_MODEL` is configurable via `.env` (default `gpt-4o-mini`) — don't
  hardcode a model name when adding LLM calls.
