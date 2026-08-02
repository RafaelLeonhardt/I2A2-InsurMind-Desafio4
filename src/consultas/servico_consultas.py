"""Caso de uso de perguntar, executar e persistir uma resposta fundamentada."""
from __future__ import annotations

import logging
from collections.abc import Callable

from src.agent.graph import ErroExecucaoAgente, ask
from src.agent.modelos import (
    ContextoExecucao,
    MensagemProgresso,
    OrigemProgresso,
    ResultadoAgente,
    TabelaPermitida,
)
from src.agent.provedores import ErroConfiguracaoProvedor, disponibilidade_provedores
from src.config import Settings, get_settings
from src.data.repositorio_conversas import RepositorioConversas
from src.data.repositorio_importacoes import RepositorioImportacoes
from src.data.store import DuckDBStore

logger = logging.getLogger(__name__)


class ErroConsulta(RuntimeError):
    """Erro esperado e seguro para apresentação na interface."""


class ServicoConsultas:
    def __init__(
        self,
        conversas: RepositorioConversas,
        importacoes: RepositorioImportacoes,
        store: DuckDBStore,
        settings: Settings | None = None,
        executor: Callable[..., ResultadoAgente] = ask,
    ):
        self._conversas = conversas
        self._importacoes = importacoes
        self._store = store
        self._settings = settings or get_settings()
        self._executor = executor

    def perguntar(
        self,
        conversa_id: str,
        pergunta: str,
        notificar_progresso: Callable[[MensagemProgresso], None] | None = None,
    ) -> ResultadoAgente:
        def informar(
            etapa: str,
            origem: OrigemProgresso = OrigemProgresso.APLICACAO,
        ) -> None:
            if notificar_progresso is not None:
                notificar_progresso(MensagemProgresso(etapa, origem))

        informar("Validando a pergunta e os arquivos disponíveis")
        logger.info(
            "Pergunta recebida conversa_id=%s pergunta_chars=%d.",
            conversa_id, len(pergunta),
        )
        conversa = self._conversas.buscar(conversa_id)
        if conversa is None:
            raise ErroConsulta("A conversa não existe mais.")
        texto = pergunta.strip()
        if not texto:
            raise ErroConsulta("Digite uma pergunta.")
        if len(texto) > self._settings.max_question_chars:
            raise ErroConsulta(
                f"A pergunta deve ter no máximo {self._settings.max_question_chars} caracteres."
            )
        disponivel, orientacao = disponibilidade_provedores(self._settings)[conversa.provedor_llm]
        if not disponivel:
            raise ErroConsulta(
                f"O provedor selecionado não está configurado. {orientacao}"
            )
        importacoes = self._importacoes.listar_concluidas(conversa_id)
        if not importacoes:
            raise ErroConsulta("Anexe ao menos um CSV válido antes de fazer uma pergunta.")

        # A pergunta é durável antes da chamada externa; uma falha não cria resposta falsa.
        self._conversas.adicionar_mensagem(conversa_id, "usuario", texto)
        informar("Preparando o histórico e o catálogo da conversa")
        logger.debug(
            "Pergunta persistida conversa_id=%s provedor=%s importacoes=%d.",
            conversa_id, conversa.provedor_llm.value, len(importacoes),
        )
        historico = self._recortar_historico(
            self._conversas.listar_mensagens(conversa_id),
            self._settings.max_history_messages,
        )
        contexto = ContextoExecucao(
            conversa_id=conversa_id,
            provedor=conversa.provedor_llm,
            mensagens=tuple(historico),
            tabelas_permitidas=tuple(
                TabelaPermitida(
                    item.nome_original, item.tabela_fisica,
                    item.quantidade_linhas or 0, item.quantidade_colunas or 0,
                )
                for item in importacoes
            ),
            notificar_progresso=notificar_progresso,
        )
        try:
            resultado = self._executor(self._store, contexto, self._settings)
        except (ErroConfiguracaoProvedor, ErroExecucaoAgente) as erro:
            logger.warning(
                "Execução recusada conversa_id=%s erro=%s.", conversa_id, erro
            )
            raise ErroConsulta(str(erro)) from erro
        except Exception as erro:
            logger.exception("Falha inesperada na consulta conversa_id=%s.", conversa_id)
            raise ErroConsulta(
                "Não foi possível concluir a análise. Tente novamente."
            ) from erro
        if self._conversas.buscar(conversa_id) is None:
            raise ErroConsulta("A conversa foi excluída durante a análise.")
        informar("Salvando a resposta no histórico")
        self._conversas.adicionar_mensagem(conversa_id, "assistente", resultado.texto)
        logger.info(
            "Resposta persistida conversa_id=%s resposta_chars=%d figuras=%d.",
            conversa_id, len(resultado.texto), len(resultado.figuras),
        )
        return resultado

    @staticmethod
    def _recortar_historico(mensagens: list, limite: int) -> list:
        if limite <= 0 or len(mensagens) <= limite:
            return mensagens
        inicio = len(mensagens) - limite
        # Evita começar por uma resposta solta quando houver espaço para o par.
        if mensagens[inicio].papel == "assistente" and inicio > 0:
            inicio += 1
        return mensagens[inicio:]
