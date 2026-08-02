"""Composição da página conversacional e tratamento de seus eventos."""
from __future__ import annotations

import streamlit as st

from src.conversas.modelos import Conversa
from src.conversas.servico_conversas import ServicoConversas
from src.interface.estado_interface import inicializar_conexao


def aplicar_estilos() -> None:
    """Aplica somente ajustes visuais que os componentes nativos não oferecem."""
    st.markdown(
        """
        <style>
        .bloco-inicial {
            max-width: 620px; margin: 12vh auto 8vh; text-align: center;
            padding: 2rem; border: 1px solid var(--secondary-background-color);
            border-radius: 1rem;
        }
        .bloco-inicial h2 { margin-bottom: .5rem; }
        .aviso-publico { opacity: .78; font-size: .88rem; }
        [data-testid="stSidebar"] button { text-align: left; }
        @media (max-width: 640px) {
            .bloco-inicial { margin-top: 3vh; padding: 1rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _titulo_curto(titulo: str, limite: int = 34) -> str:
    return titulo if len(titulo) <= limite else f"{titulo[: limite - 1]}…"


def renderizar_barra_lateral(
    servico: ServicoConversas, conversa_ativa: Conversa
) -> None:
    with st.sidebar:
        st.title("Notas em diálogo")
        if st.button("＋ Nova conversa", type="primary", use_container_width=True):
            nova = servico.criar()
            st.session_state.conversa_ativa_id = nova.id
            st.rerun()

        st.caption(
            "Conversas públicas e compartilhadas. Não use dados sensíveis neste ambiente."
        )
        st.subheader("Conversas")
        try:
            conversas = servico.listar()
        except Exception:
            st.error("Não foi possível carregar as conversas. Tente atualizar a página.")
            return

        for conversa in conversas:
            ativa = conversa.id == conversa_ativa.id
            rotulo = f"● {_titulo_curto(conversa.titulo)}" if ativa else _titulo_curto(conversa.titulo)
            if st.button(
                rotulo,
                key=f"selecionar_{conversa.id}",
                disabled=ativa,
                help=conversa.titulo,
                use_container_width=True,
            ):
                st.session_state.conversa_ativa_id = conversa.id
                st.rerun()


@st.dialog("Excluir conversa?")
def _dialogo_exclusao(servico: ServicoConversas, conversa: Conversa) -> None:
    st.warning(
        "Esta conversa e todo o seu histórico serão excluídos para todas as pessoas. "
        "Essa ação não pode ser desfeita pela interface."
    )
    cancelar, confirmar = st.columns(2)
    with cancelar:
        if st.button("Cancelar", use_container_width=True):
            st.rerun()
    with confirmar:
        if st.button("Excluir definitivamente", type="primary", use_container_width=True):
            try:
                proxima = servico.excluir_e_selecionar(conversa.id)
                st.session_state.conversa_ativa_id = proxima.id
                st.session_state.exclusao_realizada = True
                st.rerun()
            except Exception:
                st.error("Não foi possível excluir a conversa. Tente novamente.")


def _renderizar_historico(servico: ServicoConversas, conversa: Conversa) -> None:
    mensagens = servico.obter_mensagens(conversa.id)
    if not mensagens:
        st.markdown(
            """
            <section class="bloco-inicial">
              <h2>Comece uma nova análise</h2>
              <p>Em breve, você poderá anexar arquivos CSV e fazer perguntas
              sobre os dados em linguagem natural.</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
        return

    for mensagem in mensagens:
        papel = "user" if mensagem.papel in {"usuario", "user"} else "assistant"
        with st.chat_message(papel):
            st.markdown(mensagem.conteudo)


def _renderizar_controles_futuros() -> None:
    st.divider()
    anexo, pergunta, envio = st.columns([1.2, 4, 1])
    with anexo:
        st.file_uploader(
            "Anexar CSV",
            type=["csv"],
            disabled=True,
            label_visibility="visible",
        )
    with pergunta:
        st.text_input(
            "Pergunta",
            placeholder="Digite uma pergunta sobre seus dados...",
            disabled=True,
            label_visibility="collapsed",
        )
        st.caption("Somente arquivos CSV")
    with envio:
        st.button("Enviar", disabled=True, use_container_width=True)
    st.caption("Anexos e mensagens serão ativados em uma próxima etapa.")


def renderizar_pagina(servico: ServicoConversas) -> None:
    aplicar_estilos()
    try:
        conversa = inicializar_conexao(st.session_state, servico)
    except Exception:
        st.error(
            "Não foi possível iniciar as conversas. Verifique o banco local e atualize a página."
        )
        return

    renderizar_barra_lateral(servico, conversa)
    titulo, acao = st.columns([5, 1])
    with titulo:
        st.title(conversa.titulo)
    with acao:
        if st.button("Excluir conversa", use_container_width=True):
            _dialogo_exclusao(servico, conversa)

    if st.session_state.pop("exclusao_realizada", False):
        st.success("Conversa excluída.")

    try:
        _renderizar_historico(servico, conversa)
    except Exception:
        st.error("Não foi possível carregar o histórico desta conversa.")
    _renderizar_controles_futuros()
