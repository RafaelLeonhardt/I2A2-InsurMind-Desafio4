"""Construção e execução do ciclo ReAct com limites explícitos."""
from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent

from src.agent.modelos import ContextoExecucao, ResultadoAgente
from src.agent.prompts import SYSTEM_PROMPT
from src.agent.provedores import construir_modelo
from src.agent.tools import build_tools
from src.config import Settings, get_settings
from src.data.store import DuckDBStore


class ErroExecucaoAgente(RuntimeError):
    """Falha pública e segura durante a coordenação do agente."""


def _mensagens_langchain(contexto: ContextoExecucao):
    classes = {"usuario": HumanMessage, "assistente": AIMessage}
    return [classes[m.papel](content=m.conteudo) for m in contexto.mensagens]


def build_agent(store: DuckDBStore, contexto: ContextoExecucao, figures: list, settings: Settings):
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
    try:
        agent = build_agent(store, contexto, figures, config)
        result = agent.invoke(
            {"messages": _mensagens_langchain(contexto)},
            config={"recursion_limit": config.max_agent_steps},
        )
    except GraphRecursionError as erro:
        raise ErroExecucaoAgente(
            "A análise atingiu o limite de etapas. Reformule a pergunta de modo mais específico."
        ) from erro
    except Exception as erro:
        raise ErroExecucaoAgente(
            "Não foi possível concluir a análise com o provedor selecionado. Tente novamente."
        ) from erro
    conteudo = result["messages"][-1].content
    if isinstance(conteudo, list):
        conteudo = "\n".join(
            bloco.get("text", "") for bloco in conteudo if isinstance(bloco, dict)
        )
    texto = str(conteudo).strip()
    if not texto:
        raise ErroExecucaoAgente("O provedor não produziu uma resposta válida.")
    return ResultadoAgente(texto, tuple(figures), contexto.provedor)
