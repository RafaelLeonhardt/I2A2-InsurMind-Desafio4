"""Ponto de entrada da interface conversacional persistente."""
from __future__ import annotations

import streamlit as st

from src.conversas.servico_conversas import ServicoConversas
from src.data.repositorio_conversas import RepositorioConversas
from src.data.store import DuckDBStore
from src.interface.pagina_chat import renderizar_pagina

st.set_page_config(
    page_title="Segur.AI - I2A2 Desafio 4",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def obter_servico() -> ServicoConversas:
    """Compartilha a conexão persistente sem guardar histórico na interface."""
    store = DuckDBStore()
    return ServicoConversas(RepositorioConversas(store))


def main() -> None:
    renderizar_pagina(obter_servico())


if __name__ == "__main__":
    main()
