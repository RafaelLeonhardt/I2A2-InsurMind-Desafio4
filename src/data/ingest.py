"""Turns an uploaded ZIP of notas-fiscais CSVs into DuckDB tables.

Expected ZIP contents: one CSV per notas-fiscais entity (e.g. cabecalho
and itens) plus, optionally, a data-dictionary CSV describing the columns.
Every CSV in the ZIP — including a data dictionary, if present — becomes
a queryable table named after its filename (slugified, lowercase, no
extension); the agent can inspect any of them via `describe_table`.
"""
from __future__ import annotations

import csv
import re
import zipfile
from pathlib import Path

import pandas as pd

from src.config import RAW_DATA_DIR
from src.data.store import DuckDBStore


def _slugify(name: str) -> str:
    stem = Path(name).stem.lower()
    return re.sub(r"[^a-z0-9_]+", "_", stem).strip("_")


class ErroCSV(ValueError):
    """Falha esperada e segura na validação de um CSV."""


def ler_csv_individual(conteudo: bytes) -> pd.DataFrame:
    """Lê UTF-8/BOM ou Windows-1252 e detecta os separadores aceitos."""
    if not conteudo:
        raise ErroCSV("O arquivo está vazio.")
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            texto = conteudo.decode("cp1252")
        except UnicodeDecodeError as erro:
            raise ErroCSV(
                "O arquivo deve estar codificado em UTF-8 ou Windows-1252."
            ) from erro
    linhas = texto.splitlines()
    if not linhas or not linhas[0].strip():
        raise ErroCSV("O arquivo não contém um cabeçalho válido.")
    cabecalho = linhas[0]
    candidatos = [sep for sep in (",", ";") if sep in cabecalho]
    if not candidatos:
        raise ErroCSV("Use vírgula ou ponto e vírgula como separador.")
    separador = max(candidatos, key=cabecalho.count)
    campos = next(csv.reader([cabecalho], delimiter=separador))
    normalizados = [campo.strip() for campo in campos]
    tipos_textuais = {
        campo: "string"
        for campo in campos
        if campo.strip().casefold() == "chave de acesso"
    }
    try:
        from io import StringIO
        df = pd.read_csv(
            StringIO(texto), sep=separador, dtype=tipos_textuais or None,
            dtype_backend="numpy_nullable",
        )
    except Exception as erro:
        raise ErroCSV("Não foi possível interpretar o conteúdo do CSV.") from erro
    nomes = [str(coluna).strip() for coluna in df.columns]
    if not nomes or any(not nome or nome.lower().startswith("unnamed:") for nome in nomes):
        raise ErroCSV("O CSV contém nomes de colunas inválidos.")
    # O pandas altera duplicatas para .1; a inspeção do cabeçalho evita aceitar isso.
    if len(set(normalizados)) != len(normalizados):
        raise ErroCSV("O CSV contém nomes de colunas duplicados.")
    if df.empty:
        raise ErroCSV("O CSV precisa conter pelo menos uma linha de dados.")
    df.columns = nomes
    return df


def nome_tabela_importacao(conversa_id: str, importacao_id: str, nome: str) -> str:
    """Gera identificador SQL único, legível e limitado."""
    prefixo = _slugify(f"csv_{conversa_id}_{importacao_id}")
    legivel = _slugify(nome)[:40]
    return _slugify(f"{prefixo}_{legivel}")[:120]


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
