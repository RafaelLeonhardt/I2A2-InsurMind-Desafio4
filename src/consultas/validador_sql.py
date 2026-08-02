"""Política estrutural de SQL analítico somente leitura."""
from __future__ import annotations

from dataclasses import dataclass

from sqlglot import exp, parse
from sqlglot.errors import ParseError


class ConsultaRecusada(ValueError):
    """Consulta que não satisfaz a política de isolamento e leitura."""


@dataclass(frozen=True)
class ConsultaValidada:
    sql: str
    tabelas: frozenset[str]
    limite: int


FUNCOES_BLOQUEADAS = {
    "read_csv", "read_csv_auto", "read_json", "read_json_auto", "read_parquet",
    "parquet_scan", "csv_scan", "sqlite_scan", "postgres_scan", "httpfs",
    "glob", "query", "query_table", "getenv",
}
PREFIXOS_FUNCOES_BLOQUEADAS = (
    "duckdb_", "pragma_", "sqlite_", "postgres_", "mysql_", "delta_",
    "iceberg_", "http_",
)


def validar_sql(sql: str, tabelas_permitidas: set[str], limite: int) -> ConsultaValidada:
    if limite < 1:
        raise ValueError("O limite de consulta deve ser positivo.")
    try:
        instrucoes = [item for item in parse(sql, read="duckdb") if item is not None]
    except ParseError as erro:
        raise ConsultaRecusada("A consulta SQL é inválida.") from erro
    if len(instrucoes) != 1:
        raise ConsultaRecusada("Envie exatamente uma instrução SQL.")
    arvore = instrucoes[0]
    if not isinstance(arvore, exp.Query):
        raise ConsultaRecusada("Somente consultas SELECT são permitidas.")

    ctes = {cte.alias_or_name.lower() for cte in arvore.find_all(exp.CTE)}
    tabelas: set[str] = set()
    for tabela in arvore.find_all(exp.Table):
        nome = tabela.name.lower()
        if nome in ctes:
            continue
        if tabela.catalog or tabela.db:
            raise ConsultaRecusada("Não é permitido acessar esquemas ou catálogos.")
        tabelas.add(nome)
    permitidas = {nome.lower() for nome in tabelas_permitidas}
    desconhecidas = tabelas - permitidas
    if desconhecidas:
        raise ConsultaRecusada("A consulta referencia uma tabela não autorizada.")
    for funcao in arvore.find_all(exp.Func):
        nome = funcao.sql_name().lower()
        if isinstance(funcao, exp.Anonymous):
            nome = funcao.name.lower()
        if nome in FUNCOES_BLOQUEADAS or nome.startswith(PREFIXOS_FUNCOES_BLOQUEADAS):
            raise ConsultaRecusada("A consulta tenta acessar uma fonte externa.")

    normalizado = arvore.sql(dialect="duckdb")
    limitado = f'SELECT * FROM ({normalizado}) AS "_resultado_seguro" LIMIT {limite + 1}'
    return ConsultaValidada(limitado, frozenset(tabelas), limite)
