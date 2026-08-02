"""Acesso serializado ao DuckDB e às tabelas importadas.

A interface atual cataloga cada CSV por conversa e cria uma tabela física e uma
cópia Parquet exclusivas. O fluxo ZIP de ``ingest.py`` continua disponível só
para compatibilidade. Repositórios e ferramentas usam esta classe para não
expor a conexão bruta fora da camada de dados.
"""
from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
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

    def executar_consulta_analitica(self, sql_validado: str) -> pd.DataFrame:
        """Executa SQL que já passou pela política de leitura da aplicação."""
        with self._lock:
            return self._con.execute(sql_validado).fetchdf()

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

    def executar_migration(
        self, sql: str, versao: int, nome: str, checksum: str
    ) -> None:
        """Aplica SQL e registra a migration na mesma transação."""
        with self._lock:
            self._con.execute("BEGIN TRANSACTION")
            try:
                self._con.execute(sql)
                self._con.execute(
                    "INSERT INTO app.schema_migrations "
                    "(versao, nome, checksum, aplicada_em) VALUES (?, ?, ?, now())",
                    (versao, nome, checksum),
                )
            except Exception:
                self._con.execute("ROLLBACK")
                raise
            else:
                self._con.execute("COMMIT")

    def criar_tabela_importada(
        self, table_name: str, df: pd.DataFrame, parquet_path: Path,
        coluna_indexada: str | None = None, indice_unico: bool = False,
    ) -> None:
        """Cria tabela, índice analítico opcional e cópia Parquet."""
        parquet_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            self._con.register("_dados_importacao", df)
            try:
                self._con.execute(
                    f'CREATE TABLE "{table_name}" AS SELECT * FROM _dados_importacao'
                )
                if coluna_indexada is not None:
                    coluna_sql = coluna_indexada.replace('"', '""')
                    unicidade = "UNIQUE " if indice_unico else ""
                    self._con.execute(
                        f'CREATE {unicidade}INDEX "idx_{table_name}_chave_acesso" '
                        f'ON "{table_name}" ("{coluna_sql}")'
                    )
                df.to_parquet(parquet_path, index=False)
            except Exception:
                self._con.execute(f'DROP TABLE IF EXISTS "{table_name}"')
                parquet_path.unlink(missing_ok=True)
                raise
            finally:
                self._con.unregister("_dados_importacao")

    def remover_tabela(self, table_name: str) -> None:
        """Remove uma tabela cujo identificador já foi validado pela aplicação."""
        with self._lock:
            self._con.execute(f'DROP TABLE IF EXISTS "{table_name}"')

    def close(self) -> None:
        with self._lock:
            self._con.close()
