"""Construção e execução do ciclo ReAct com limites explícitos."""
from __future__ import annotations

import logging

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent

from src.agent.modelos import ContextoExecucao, OrigemProgresso, ResultadoAgente
from src.agent.prompts import SYSTEM_PROMPT
from src.agent.provedores import construir_modelo
from src.agent.tools import build_tools
from src.config import Settings, get_settings
from src.data.store import DuckDBStore

logger = logging.getLogger(__name__)


class ErroExecucaoAgente(RuntimeError):
    """Falha pública e segura durante a coordenação do agente."""


class _CallbackProgresso(BaseCallbackHandler):
    """Traduz eventos internos do modelo em etapas seguras para apresentação."""

    def __init__(self, contexto: ContextoExecucao):
        self._contexto = contexto

    def on_chat_model_start(self, *_args, **_kwargs) -> None:
        nome = "OpenAI" if self._contexto.provedor.value == "openai" else "Anthropic Claude"
        self._contexto.informar(
            f"Enviando o contexto ao modelo {nome}", OrigemProgresso.LLM
        )

    def on_llm_end(self, *_args, **_kwargs) -> None:
        self._contexto.informar("Resposta do modelo recebida", OrigemProgresso.LLM)


def _mensagens_langchain(contexto: ContextoExecucao):
    classes = {"usuario": HumanMessage, "assistente": AIMessage}
    return [classes[m.papel](content=m.conteudo) for m in contexto.mensagens]


def build_agent(store: DuckDBStore, contexto: ContextoExecucao, figures: list, settings: Settings):
    logger.debug(
        "Construindo agente conversa_id=%s provedor=%s tabelas=%s limite_passos=%s.",
        contexto.conversa_id, contexto.provedor.value,
        [item.tabela_fisica for item in contexto.tabelas_permitidas],
        settings.max_agent_steps,
    )
    model = construir_modelo(contexto.provedor, settings)
    tools = build_tools(
        store, contexto, figures, settings.max_query_rows, settings.max_result_chars
    )
    return create_react_agent(model, tools, prompt=SYSTEM_PROMPT)


def ask(
    store: DuckDBStore,
    contexto: ContextoExecucao,
    settings: Settings | None = None,
) -> ResultadoAgente:
    """Executa o histórico capturado e devolve somente a resposta apresentável."""
    config = settings or get_settings()
    figures: list = []
    logger.info(
        "Iniciando agente conversa_id=%s provedor=%s mensagens=%d tabelas=%d.",
        contexto.conversa_id, contexto.provedor.value, len(contexto.mensagens),
        len(contexto.tabelas_permitidas),
    )
    try:
        contexto.informar(
            "Preparando o agente e as ferramentas", OrigemProgresso.LANGCHAIN
        )
        agent = build_agent(store, contexto, figures, config)
        result = agent.invoke(
            {"messages": _mensagens_langchain(contexto)},
            config={
                "recursion_limit": config.max_agent_steps,
                "callbacks": [_CallbackProgresso(contexto)],
            },
        )
    except GraphRecursionError as erro:
        logger.exception(
            "Agente excedeu o limite de etapas conversa_id=%s.", contexto.conversa_id
        )
        raise ErroExecucaoAgente(
            "A análise atingiu o limite de etapas. Reformule a pergunta de modo mais específico."
        ) from erro
    except Exception as erro:
        logger.exception(
            "Falha durante execução do agente conversa_id=%s provedor=%s.",
            contexto.conversa_id, contexto.provedor.value,
        )
        raise ErroExecucaoAgente(
            "Não foi possível concluir a análise com o provedor selecionado. Tente novamente."
        ) from erro
    conteudo = result["messages"][-1].content
    contexto.informar("Validando a resposta final", OrigemProgresso.LANGCHAIN)
    if isinstance(conteudo, list):
        conteudo = "\n".join(
            bloco.get("text", "") for bloco in conteudo if isinstance(bloco, dict)
        )
    texto = str(conteudo).strip()
    if not texto:
        raise ErroExecucaoAgente("O provedor não produziu uma resposta válida.")
    logger.info(
        "Agente concluído conversa_id=%s resposta_chars=%d figuras=%d.",
        contexto.conversa_id, len(texto), len(figures),
    )
    return ResultadoAgente(texto, tuple(figures), contexto.provedor)
