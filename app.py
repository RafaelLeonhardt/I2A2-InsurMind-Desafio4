"""Streamlit entrypoint: upload a ZIP of notas-fiscais CSVs, then chat about it."""
from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from src.agent.graph import ask
from src.data.ingest import ingest_zip
from src.data.store import DuckDBStore

st.set_page_config(page_title="Consulta Inteligente de Notas Fiscais", layout="wide")


@st.cache_resource
def get_store() -> DuckDBStore:
    return DuckDBStore()


def main() -> None:
    st.title("Consulta Inteligente de Notas Fiscais")
    store = get_store()

    with st.sidebar:
        st.header("Dados")
        uploaded = st.file_uploader("ZIP com CSVs de notas fiscais", type="zip")
        if uploaded is not None:
            with tempfile.NamedTemporaryFile(suffix=".zip") as tmp:
                tmp.write(uploaded.getvalue())
                tmp.flush()
                loaded = ingest_zip(Path(tmp.name), store)
            st.success(f"{len(loaded)} tabela(s) carregada(s).")

        tables = store.list_tables()
        if tables:
            st.subheader("Tabelas disponíveis")
            for t in tables:
                st.text(t)

    if "history" not in st.session_state:
        st.session_state.history = []

    for role, content, figures in st.session_state.history:
        with st.chat_message(role):
            st.markdown(content)
            for fig in figures:
                st.plotly_chart(fig, use_container_width=True)

    question = st.chat_input("Pergunte algo sobre os dados carregados...")
    if question:
        if not store.list_tables():
            st.warning("Carregue um ZIP com CSVs antes de perguntar.")
            return
        st.session_state.history.append(("user", question, []))
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Consultando os dados..."):
                answer, figures = ask(store, question)
            st.markdown(answer)
            for fig in figures:
                st.plotly_chart(fig, use_container_width=True)
        st.session_state.history.append(("assistant", answer, figures))


if __name__ == "__main__":
    main()
