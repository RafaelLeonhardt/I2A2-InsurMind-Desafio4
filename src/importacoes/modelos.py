"""Modelos imutáveis do catálogo de importações."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class EstadoImportacao(StrEnum):
    RECEBIDA = "recebida"
    PROCESSANDO = "processando"
    CONCLUIDA = "concluida"
    FALHOU = "falhou"


@dataclass(frozen=True)
class Importacao:
    id: str
    conversa_id: str
    nome_original: str
    nome_armazenado: str
    caminho_relativo: str
    tabela_fisica: str
    tamanho_bytes: int
    hash_sha256: str
    quantidade_linhas: int | None
    quantidade_colunas: int | None
    estado: EstadoImportacao
    erro_publico: str | None
    criada_em: datetime
    concluida_em: datetime | None


@dataclass(frozen=True)
class ResultadoImportacao:
    nome_original: str
    importacao: Importacao | None
    erro: str | None

    @property
    def sucesso(self) -> bool:
        return self.importacao is not None and self.erro is None
