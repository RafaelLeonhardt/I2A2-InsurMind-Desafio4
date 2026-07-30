"""Turns an uploaded ZIP of notas-fiscais CSVs into DuckDB tables.

Expected ZIP contents: one CSV per notas-fiscais entity (e.g. cabecalho
and itens) plus, optionally, a data-dictionary CSV describing the columns.
Every CSV in the ZIP — including a data dictionary, if present — becomes
a queryable table named after its filename (slugified, lowercase, no
extension); the agent can inspect any of them via `describe_table`.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pandas as pd

from src.config import RAW_DATA_DIR
from src.data.store import DuckDBStore


def _slugify(name: str) -> str:
    stem = Path(name).stem.lower()
    return re.sub(r"[^a-z0-9_]+", "_", stem).strip("_")


def extract_zip(zip_path: str | Path, dest_dir: Path = RAW_DATA_DIR) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        zf.extractall(dest_dir, members=csv_names)
    return [dest_dir / name for name in csv_names]


def load_csvs(csv_paths: list[Path], store: DuckDBStore) -> dict[str, str]:
    """Registers each CSV as a DuckDB table. Returns {table_name: source_filename}."""
    loaded = {}
    for path in csv_paths:
        table_name = _slugify(path.name)
        df = pd.read_csv(path)
        store.register_dataframe(table_name, df)
        loaded[table_name] = path.name
    return loaded


def ingest_zip(
    zip_path: str | Path, store: DuckDBStore, dest_dir: Path = RAW_DATA_DIR
) -> dict[str, str]:
    csv_paths = extract_zip(zip_path, dest_dir)
    return load_csvs(csv_paths, store)
