"""DuckDB-backed warehouse for CSVs uploaded by the user.

Every ingested CSV becomes a DuckDB table (and a Parquet copy on disk).
The agent's SQL tool queries this store directly, so table/column names
surfaced here must match what gets registered by `ingest.py`.
"""
from __future__ import annotations

from collections.abc import Sequence
from threading import RLock

import duckdb
import pandas as pd

from src.config import DUCKDB_PATH, PROCESSED_DATA_DIR


class DuckDBStore:
    def __init__(self, db_path=DUCKDB_PATH):
        PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._con = duckdb.connect(str(db_path))
        self._lock = RLock()

    def register_dataframe(self, table_name: str, df: pd.DataFrame) -> None:
        with self._lock:
            self._con.execute(f'CREATE OR REPLACE TABLE "{table_name}" AS SELECT * FROM df')
        parquet_path = PROCESSED_DATA_DIR / f"{table_name}.parquet"
        df.to_parquet(parquet_path, index=False)

    def list_tables(self) -> list[str]:
        with self._lock:
            rows = self._con.execute("SHOW TABLES").fetchall()
        return [r[0] for r in rows]

    def describe_table(self, table_name: str) -> pd.DataFrame:
        with self._lock:
            return self._con.execute(f'DESCRIBE "{table_name}"').fetchdf()

    def query(self, sql: str) -> pd.DataFrame:
        with self._lock:
            return self._con.execute(sql).fetchdf()

    def execute(self, sql: str, parameters: Sequence[object] = ()) -> None:
        """Executa uma instrução parametrizada sem expor a conexão DuckDB."""
        with self._lock:
            self._con.execute(sql, parameters)

    def fetch_all(
        self, sql: str, parameters: Sequence[object] = ()
    ) -> list[tuple]:
        """Executa uma consulta parametrizada e devolve todas as linhas."""
        with self._lock:
            return self._con.execute(sql, parameters).fetchall()

    def execute_transaction(
        self, statements: Sequence[tuple[str, Sequence[object]]]
    ) -> None:
        """Executa instruções como uma unidade, revertendo tudo em caso de falha."""
        with self._lock:
            self._con.execute("BEGIN TRANSACTION")
            try:
                for sql, parameters in statements:
                    self._con.execute(sql, parameters)
            except Exception:
                self._con.execute("ROLLBACK")
                raise
            else:
                self._con.execute("COMMIT")

    def close(self) -> None:
        with self._lock:
            self._con.close()
