"""Administração do estado transitório de uma conexão Streamlit."""
from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from src.conversas.modelos import Conversa
from src.conversas.servico_conversas import ServicoConversas
from src.importacoes.modelos import EstadoImportacao, Importacao


def chave_transitoria(nome: str, conversa_id: str) -> str:
    """Cria uma chave de sessão que não pode ser compartilhada entre conversas."""
    return f"{nome}_{conversa_id}"


def composer_habilitado(
    importacoes: list[Importacao], consulta_em_andamento: bool = False
) -> bool:
    """Informa se a conversa tem dados prontos e pode aceitar outra pergunta."""
    return not consulta_em_andamento and any(
        item.estado == EstadoImportacao.CONCLUIDA for item in importacoes
    )


def orientacao_estado_vazio(importacoes: list[Importacao]) -> tuple[str, str]:
    """Escolhe uma orientação curta conforme o estado dos arquivos da conversa."""
    if any(item.estado == EstadoImportacao.CONCLUIDA for item in importacoes):
        return (
            "Faça sua primeira pergunta",
            "Os dados estão prontos. Pergunte, por exemplo, por totais, médias ou tendências.",
        )
    if any(item.estado in {EstadoImportacao.RECEBIDA, EstadoImportacao.PROCESSANDO}
           for item in importacoes):
        return (
            "Preparando seus dados",
            "Aguarde a conclusão da importação para fazer perguntas nesta conversa.",
        )
    if any(item.estado == EstadoImportacao.FALHOU for item in importacoes):
        return (
            "Corrija o arquivo para continuar",
            "A importação falhou. Confira a mensagem no arquivo ou anexe outro CSV válido.",
        )
    return (
        "Comece uma nova análise",
        "Anexe um ou mais arquivos CSV e faça perguntas sobre os dados em linguagem natural.",
    )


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
