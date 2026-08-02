from dataclasses import replace

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.errors import GraphRecursionError

from src.agent.graph import (
    ErroExecucaoAgente,
    _CallbackProgresso,
    _mensagens_langchain,
    ask,
)
from src.agent.modelos import ContextoExecucao, OrigemProgresso
from src.config import Settings
from src.conversas.modelos import Mensagem, ProvedorLLM


CONFIG = Settings("teste", "modelo", "teste", "claude", max_agent_steps=7)


def _contexto(notificar=None):
    return ContextoExecucao(
        "c1",
        ProvedorLLM.OPENAI,
        (
            Mensagem("m1", "c1", "usuario", "Pergunta", None),
            Mensagem("m2", "c1", "assistente", "Resposta", None),
        ),
        (),
        notificar,
    )


class _AgenteFalso:
    def __init__(self, resultado=None, erro=None):
        self.resultado = resultado
        self.erro = erro
        self.entrada = None
        self.config = None

    def invoke(self, entrada, config):
        self.entrada = entrada
        self.config = config
        if self.erro:
            raise self.erro
        return self.resultado


def test_converte_papeis_do_historico_para_mensagens_langchain():
    mensagens = _mensagens_langchain(_contexto())

    assert isinstance(mensagens[0], HumanMessage)
    assert isinstance(mensagens[1], AIMessage)
    assert [mensagem.content for mensagem in mensagens] == ["Pergunta", "Resposta"]


def test_ask_propaga_historico_limite_e_resultado_sem_rede(monkeypatch):
    agente = _AgenteFalso({"messages": [AIMessage(content="  Resultado seguro.  ")]})
    monkeypatch.setattr("src.agent.graph.build_agent", lambda *_args: agente)
    etapas = []

    resultado = ask(object(), replace(_contexto(), notificar_progresso=etapas.append), CONFIG)

    assert resultado.texto == "Resultado seguro."
    assert agente.config["recursion_limit"] == 7
    assert [type(item) for item in agente.entrada["messages"]] == [HumanMessage, AIMessage]
    assert etapas[0].texto == "Preparando o agente e as ferramentas"
    assert etapas[0].origem == OrigemProgresso.LANGCHAIN
    assert etapas[-1].texto == "Validando a resposta final"
    assert etapas[-1].origem == OrigemProgresso.LANGCHAIN


def test_callback_classifica_eventos_do_modelo_como_llm():
    etapas = []
    callback = _CallbackProgresso(
        replace(_contexto(), notificar_progresso=etapas.append)
    )

    callback.on_chat_model_start()
    callback.on_llm_end()

    assert [etapa.origem for etapa in etapas] == [
        OrigemProgresso.LLM,
        OrigemProgresso.LLM,
    ]


def test_ask_traduz_limite_de_passos_em_erro_publico(monkeypatch):
    agente = _AgenteFalso(erro=GraphRecursionError("detalhe interno"))
    monkeypatch.setattr("src.agent.graph.build_agent", lambda *_args: agente)

    with pytest.raises(ErroExecucaoAgente, match="limite de etapas"):
        ask(object(), _contexto(), CONFIG)


def test_ask_recusa_resposta_vazia(monkeypatch):
    agente = _AgenteFalso({"messages": [AIMessage(content="  ")]})
    monkeypatch.setattr("src.agent.graph.build_agent", lambda *_args: agente)

    with pytest.raises(ErroExecucaoAgente, match="resposta válida"):
        ask(object(), _contexto(), CONFIG)
