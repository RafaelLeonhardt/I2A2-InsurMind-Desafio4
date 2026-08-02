"""Normalização da chave que relaciona notas fiscais e seus itens."""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

import pandas as pd

from src.data.ingest import ErroCSV


COLUNA_CHAVE_ACESSO = "CHAVE DE ACESSO"


@dataclass(frozen=True)
class ResultadoChaveAcesso:
    """Dados normalizados e papel relacional da chave, quando presente."""

    dataframe: pd.DataFrame
    chave_unica: bool


def _normalizar_nome_coluna(nome: object) -> str:
    sem_acentos = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", str(nome))
        if not unicodedata.combining(caractere)
    )
    return re.sub(r"\s+", " ", sem_acentos).strip().casefold()


def _eh_tabela_de_itens(dataframe: pd.DataFrame) -> bool:
    colunas = {_normalizar_nome_coluna(coluna) for coluna in dataframe.columns}
    return "numero produto" in colunas


def normalizar_chave_acesso(dataframe: pd.DataFrame) -> ResultadoChaveAcesso | None:
    """Normaliza a chave fiscal e distingue identificador de referência.

    Tabelas sem ``CHAVE DE ACESSO`` permanecem genéricas. Em cabeçalhos, a chave
    identifica uma única nota; duplicatas integralmente iguais são consolidadas
    e versões conflitantes são recusadas. Em itens, a repetição é esperada e a
    chave funciona como referência ao respectivo cabeçalho.
    """
    candidatas = [
        coluna for coluna in dataframe.columns
        if _normalizar_nome_coluna(coluna) == "chave de acesso"
    ]
    if not candidatas:
        return None
    if len(candidatas) > 1:
        raise ErroCSV("O CSV contém mais de uma coluna de chave de acesso.")

    coluna_original = candidatas[0]
    resultado = dataframe.rename(columns={coluna_original: COLUNA_CHAVE_ACESSO}).copy()
    chaves = resultado[COLUNA_CHAVE_ACESSO].astype("string").str.strip()
    invalidas = chaves.isna() | ~chaves.fillna("").str.fullmatch(r"\d{44}")
    if invalidas.any():
        raise ErroCSV(
            "A coluna CHAVE DE ACESSO deve estar preenchida com 44 dígitos "
            "em todas as linhas."
        )
    resultado[COLUNA_CHAVE_ACESSO] = chaves

    tabela_de_itens = _eh_tabela_de_itens(resultado)
    if tabela_de_itens:
        return ResultadoChaveAcesso(resultado, chave_unica=False)

    repetidas = resultado.duplicated(COLUNA_CHAVE_ACESSO, keep=False)
    if repetidas.any():
        duplicatas = resultado.loc[repetidas]
        conflitos = duplicatas.groupby(COLUNA_CHAVE_ACESSO, dropna=False).nunique(
            dropna=False
        ).gt(1).any(axis=1)
        if conflitos.any():
            raise ErroCSV(
                "O CSV contém notas diferentes com a mesma CHAVE DE ACESSO."
            )
        resultado = resultado.drop_duplicates(
            subset=[COLUNA_CHAVE_ACESSO], keep="first"
        ).reset_index(drop=True)

    return ResultadoChaveAcesso(resultado, chave_unica=True)
