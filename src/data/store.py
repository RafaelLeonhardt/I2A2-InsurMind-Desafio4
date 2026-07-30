"""DuckDB-backed warehouse for CSVs uploaded by the user.

Every ingested CSV becomes a DuckDB table (and a Parquet copy on disk).
The agent's SQL tool queries this store directly, so table/column names
surfaced here must match what gets registered by `ingest.py`.
"""
from __future__ import annotations

import duckdb
import pandas as pd

from src.config import DUCKDB_PATH, PROCESSED_DATA_DIR


class DuckDBStore:
    def __init__(self, db_path=DUCKDB_PATH):
        PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._con = duckdb.connect(str(db_path))

    def register_dataframe(self, table_name: str, df: pd.DataFrame) -> None:
        self._con.execute(f'CREATE OR REPLACE TABLE "{table_name}" AS SELECT * FROM df')
        parquet_path = PROCESSED_DATA_DIR / f"{table_name}.parquet"
        df.to_parquet(parquet_path, index=False)

    def list_tables(self) -> list[str]:
        rows = self._con.execute("SHOW TABLES").fetchall()
        return [r[0] for r in rows]

    def describe_table(self, table_name: str) -> pd.DataFrame:
        return self._con.execute(f'DESCRIBE "{table_name}"').fetchdf()

    def query(self, sql: str) -> pd.DataFrame:
        return self._con.execute(sql).fetchdf()

    def close(self) -> None:
        self._con.close()
