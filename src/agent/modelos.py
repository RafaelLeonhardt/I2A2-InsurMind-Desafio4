"""Contratos explícitos entre consultas, agente e interface."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from src.conversas.modelos import Mensagem, ProvedorLLM


@dataclass(frozen=True)
class TabelaPermitida:
    nome_arquivo: str
    tabela_fisica: str
    quantidade_linhas: int
    quantidade_colunas: int


class OrigemProgresso(str, Enum):
    """Componente que originou uma mensagem de progresso apresentável."""

    APLICACAO = "aplicacao"
    FERRAMENTA = "ferramenta"
    LLM = "llm"
    LANGCHAIN = "langchain"


@dataclass(frozen=True)
class MensagemProgresso:
    texto: str
    origem: OrigemProgresso = OrigemProgresso.APLICACAO


@dataclass(frozen=True)
class ContextoExecucao:
    conversa_id: str
    provedor: ProvedorLLM
    mensagens: tuple[Mensagem, ...]
    tabelas_permitidas: tuple[TabelaPermitida, ...]
    notificar_progresso: Callable[[MensagemProgresso], None] | None = None

    def informar(
        self,
        etapa: str,
        origem: OrigemProgresso = OrigemProgresso.APLICACAO,
    ) -> None:
        """Emite uma etapa apresentável sem acoplar o agente à interface."""
        if self.notificar_progresso is not None:
            self.notificar_progresso(MensagemProgresso(etapa, origem))


@dataclass(frozen=True)
class ResultadoAgente:
    texto: str
    figuras: tuple[Any, ...]
    provedor: ProvedorLLM
