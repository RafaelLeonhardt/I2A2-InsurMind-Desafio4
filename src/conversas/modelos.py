"""Objetos imutáveis usados entre persistência, domínio e interface."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ProvedorLLM(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


@dataclass(frozen=True)
class Conversa:
    id: str
    titulo: str
    criada_em: datetime
    atualizada_em: datetime
    provedor_llm: ProvedorLLM = ProvedorLLM.OPENAI


@dataclass(frozen=True)
class Mensagem:
    id: str
    conversa_id: str
    papel: str
    conteudo: str
    criada_em: datetime
