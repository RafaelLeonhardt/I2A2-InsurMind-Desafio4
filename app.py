"""Ponto de entrada da interface conversacional persistente."""
from __future__ import annotations

import streamlit as st

from src.conversas.servico_conversas import ServicoConversas
from src.consultas.servico_consultas import ServicoConsultas
from src.data.repositorio_conversas import RepositorioConversas
from src.data.repositorio_importacoes import RepositorioImportacoes
from src.data.migrations import inicializar_banco
from src.data.store import DuckDBStore
from src.importacoes.servico_importacoes import ServicoImportacoes
from src.interface.pagina_chat import renderizar_pagina
from src.config import configurar_logging

configurar_logging()

st.set_page_config(
    page_title="Segur.AI - I2A2 Desafio 4",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def obter_servicos() -> tuple[ServicoConversas, ServicoImportacoes, ServicoConsultas]:
    """Compartilha a conexão persistente sem guardar histórico na interface."""
    store = DuckDBStore()
    inicializar_banco(store)
    repositorio_importacoes = RepositorioImportacoes(store)
    repositorio_conversas = RepositorioConversas(store)
    importacoes = ServicoImportacoes(repositorio_importacoes, store)
    conversas = ServicoConversas(repositorio_conversas, importacoes)
    consultas = ServicoConsultas(repositorio_conversas, repositorio_importacoes, store)
    return conversas, importacoes, consultas


def main() -> None:
    conversas, importacoes, consultas = obter_servicos()
    renderizar_pagina(conversas, importacoes, consultas)


if __name__ == "__main__":
    main()
