"""Administração do estado transitório de uma conexão Streamlit."""
from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from src.conversas.modelos import Conversa
from src.conversas.servico_conversas import ServicoConversas


def inicializar_conexao(
    estado: MutableMapping[str, Any], servico: ServicoConversas
) -> Conversa:
    """Seleciona a conversa mais recente na primeira conexão e revalida a seleção."""
    if not estado.get("conexao_inicializada"):
        conversa = servico.garantir_selecao(None)
        estado["conversa_ativa_id"] = conversa.id
        estado["conexao_inicializada"] = True
        return conversa

    conversa = servico.garantir_selecao(estado.get("conversa_ativa_id"))
    estado["conversa_ativa_id"] = conversa.id
    return conversa
