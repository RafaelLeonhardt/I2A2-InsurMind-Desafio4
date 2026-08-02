"""Composição da página conversacional e tratamento de seus eventos."""
from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from src.conversas.modelos import Conversa
from src.conversas.servico_conversas import ServicoConversas
from src.interface.estado_interface import inicializar_conexao
from src.importacoes.modelos import EstadoImportacao
from src.importacoes.servico_importacoes import ServicoImportacoes


def aplicar_estilos() -> None:
    """Define a identidade visual neutra da interface conversacional."""
    caminho_css = Path(__file__).with_name("pagina_chat.css")
    css = caminho_css.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _titulo_curto(titulo: str, limite: int = 34) -> str:
    return titulo if len(titulo) <= limite else f"{titulo[: limite - 1]}…"


def _criar_e_selecionar_conversa(servico: ServicoConversas) -> None:
    """Cria uma conversa e deixa sua seleção pronta para a próxima renderização."""
    nova = servico.criar()
    st.session_state.conversa_ativa_id = nova.id


def renderizar_barra_lateral(
    servico: ServicoConversas, conversa_ativa: Conversa
) -> None:
    with st.sidebar:
        with st.container(key="cabecalho_sidebar"):
            st.markdown(
                """
                <div class="marca-sidebar">
                  <span class="icone-marca" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none"><path d="M7 3.75h7l3 3v13.5H7z"/>
                    <path d="M14 3.75v3h3M10 11h4M10 14h4"/></svg>
                  </span>
                  <span>Segur.AI - I2A2 Desafio 4</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.container(key="nova_conversa"):
                st.button(
                    "＋   Nova conversa",
                    key="criar_nova_conversa",
                    on_click=_criar_e_selecionar_conversa,
                    args=(servico,),
                    use_container_width=True,
                )

            st.markdown(
                '<div class="rotulo-secao">Conversas</div>',
                unsafe_allow_html=True,
            )
        try:
            conversas = servico.listar()
        except Exception:
            st.error("Não foi possível carregar as conversas. Tente atualizar a página.")
            return

        # A chave acompanha a seleção para remontar a área rolável. Assim, uma
        # conversa recém-criada no topo nunca fica escondida pelo scroll anterior.
        with st.container(key=f"lista_conversas_{conversa_ativa.id}"):
            for conversa in conversas:
                ativa = conversa.id == conversa_ativa.id
                with st.container(
                    key=f"linha_conversa_{'ativa' if ativa else 'inativa'}_{conversa.id}"
                ):
                    titulo, excluir = st.columns(
                        [7, 1.35], gap="small", vertical_alignment="center"
                    )
                    with titulo:
                        if st.button(
                            _titulo_curto(conversa.titulo),
                            key=f"selecionar_{conversa.id}",
                            disabled=ativa,
                            use_container_width=True,
                        ):
                            st.session_state.conversa_ativa_id = conversa.id
                            st.rerun()
                    with excluir:
                        if st.button(
                            "Excluir",
                            key=f"excluir_lateral_{conversa.id}",
                            help=f'Excluir "{conversa.titulo}"',
                        ):
                            _dialogo_exclusao(servico, conversa)

        with st.container(key="rodape_sidebar"):
            st.markdown(
                """
                <div class="aviso-publico">
                  <span aria-hidden="true">!</span>
                  <p><strong>Proteja seus dados</strong> — não compartilhe<br>
                  informações pessoais ou privadas.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


@st.dialog("Confirmar exclusão")
def _dialogo_exclusao(servico: ServicoConversas, conversa: Conversa) -> None:
    st.markdown(
        f'<h2 class="titulo-dialogo">Excluir “{escape(conversa.titulo)}”?</h2>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="texto-dialogo">Esta conversa é pública. A exclusão afeta todas '
        "as pessoas, remove o histórico, os arquivos e os dados importados e não "
        "pode ser desfeita.</p>",
        unsafe_allow_html=True,
    )
    cancelar, confirmar = st.columns(2)
    with cancelar:
        if st.button("Cancelar", use_container_width=True):
            st.rerun()
    with confirmar:
        if st.button("Excluir", type="primary", use_container_width=True):
            try:
                proxima = servico.excluir_e_selecionar(conversa.id)
                st.session_state.conversa_ativa_id = proxima.id
                st.rerun()
            except Exception:
                st.error("Não foi possível excluir a conversa. Tente novamente.")


def _renderizar_historico(servico: ServicoConversas, conversa: Conversa) -> None:
    mensagens = servico.obter_mensagens(conversa.id)
    if not mensagens:
        st.markdown(
            """
            <section class="bloco-inicial">
              <span class="icone-vazio" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none"><path d="M5 6.5h14v9H10l-4 3v-3H5z"/></svg>
              </span>
              <h2>Comece uma nova análise</h2>
              <p>Anexe arquivos CSV para preparar os dados desta conversa.
              Perguntas em linguagem natural serão habilitadas em uma próxima etapa.</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
        return

    for mensagem in mensagens:
        papel = "user" if mensagem.papel in {"usuario", "user"} else "assistant"
        if papel == "user":
            st.markdown(
                f'<div class="mensagem-usuario">{escape(mensagem.conteudo)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="mensagem-assistente"><span aria-hidden="true"></span>'
                f'<div>{escape(mensagem.conteudo)}</div></div>',
                unsafe_allow_html=True,
            )


def _renderizar_importacoes(
    servico: ServicoImportacoes, conversa: Conversa
) -> None:
    importacoes = servico.listar(conversa.id)
    if not importacoes:
        return
    with st.container(key="arquivos_conversa", horizontal=True, gap="small"):
        for item in importacoes:
            if item.estado == EstadoImportacao.CONCLUIDA:
                detalhe = (
                    f"{item.quantidade_linhas} linhas · {item.quantidade_colunas} colunas"
                )
                classe = "concluida"
            elif item.estado == EstadoImportacao.FALHOU:
                detalhe = item.erro_publico or "Falha na importação"
                classe = "falhou"
            else:
                detalhe = item.estado.value.capitalize()
                classe = "processando"
            with st.container(
                key=f"chip_arquivo_{classe}_{item.id}", border=True, width=250
            ):
                st.markdown(
                    '<div class="conteudo-chip-arquivo" '
                    f'title="{escape(detalhe)}">'
                    '<span class="icone-arquivo" aria-hidden="true">▤</span>'
                    f'<span><strong>{escape(item.nome_original)}</strong>'
                    f'<small>{escape(detalhe)}</small></span></div>',
                    unsafe_allow_html=True,
                )
                if st.button(
                    "×", key=f"excluir_arquivo_{item.id}",
                    help=f"Excluir {item.nome_original}",
                ):
                    try:
                        servico.excluir(conversa.id, item.id)
                    except (LookupError, OSError) as erro:
                        st.session_state.aviso_importacao = (str(erro), "⚠️")
                    except Exception:
                        st.session_state.aviso_importacao = (
                            "Não foi possível excluir o arquivo.", "⚠️"
                        )
                    else:
                        st.session_state.aviso_importacao = (
                            f"{item.nome_original} foi excluído.", "✅"
                        )
                    st.rerun()


def _renderizar_controles(
    servico: ServicoImportacoes, conversa: Conversa
) -> None:
    _renderizar_importacoes(servico, conversa)

    aviso = st.session_state.pop("aviso_importacao", None)
    if aviso:
        mensagem, icone = aviso
        st.toast(mensagem, icon=icone)

    with st.container(key="composer"):
        anexo, pergunta, envio = st.columns([.45, 8, .45], vertical_alignment="center")
        with anexo:
            with st.container(key="anexar_csv"):
                geracao = st.session_state.get(f"geracao_upload_{conversa.id}", 0)
                arquivos = st.file_uploader(
                    "Anexar CSV",
                    type=["csv"],
                    accept_multiple_files=True,
                    key=f"csvs_{conversa.id}_{geracao}",
                    help="Arquivos UTF-8 ou Windows-1252 de até 1 GB",
                    label_visibility="collapsed",
                )
        with pergunta:
            st.text_input(
                "Pergunta",
                placeholder="Em breve: pergunte sobre seus dados...",
                disabled=True,
                label_visibility="collapsed",
            )
        with envio:
            with st.container(key="enviar_mensagem"):
                st.button("↑", disabled=True, help="Enviar")

    if arquivos:
        conversa_capturada = conversa.id
        with st.spinner("Importando arquivos..."):
            resultados = servico.importar_lote(conversa_capturada, list(arquivos))
        sucessos = sum(resultado.sucesso for resultado in resultados)
        falhas = len(resultados) - sucessos
        if falhas:
            erros = [r.erro for r in resultados if r.erro]
            resumo = f"{sucessos} importado(s); {falhas} falharam. {erros[0]}"
            icone = "⚠️"
        else:
            resumo = f"{sucessos} arquivo(s) importado(s) com sucesso."
            icone = "✅"
        st.session_state.aviso_importacao = (resumo, icone)
        st.session_state[f"geracao_upload_{conversa.id}"] = geracao + 1
        st.rerun()

    st.markdown(
        '<div class="legenda-composer">Somente arquivos CSV · perguntas e envio '
        "serão ativados em uma etapa futura.</div>",
        unsafe_allow_html=True,
    )


def _renderizar_cabecalho_conversa(
    servico: ServicoConversas, conversa: Conversa
) -> None:
    """Exibe o título ou seu formulário de edição inline."""
    editando = st.session_state.get("titulo_em_edicao_id") == conversa.id
    with st.container(key="cabecalho_conversa"):
        if not editando:
            titulo, editar = st.columns([12, 1.4], vertical_alignment="center")
            with titulo:
                st.markdown(
                    f'<div class="titulo-conversa">'
                    f"{escape(_titulo_curto(conversa.titulo, 72))}</div>",
                    unsafe_allow_html=True,
                )
            with editar:
                if st.button(
                    "Editar",
                    key=f"editar_titulo_{conversa.id}",
                    help="Editar título",
                    use_container_width=True,
                ):
                    st.session_state.titulo_em_edicao_id = conversa.id
                    st.rerun()
            return

        with st.form(key=f"form_titulo_{conversa.id}", border=False):
            campo, salvar, cancelar = st.columns(
                [8, 1.25, 1.45], vertical_alignment="bottom"
            )
            with campo:
                novo_titulo = st.text_input(
                    "Título da conversa",
                    value=conversa.titulo,
                    max_chars=120,
                    label_visibility="collapsed",
                )
            with salvar:
                confirmou = st.form_submit_button(
                    "Salvar", type="primary", use_container_width=True
                )
            with cancelar:
                cancelou = st.form_submit_button("Cancelar", use_container_width=True)

        if cancelou:
            st.session_state.pop("titulo_em_edicao_id", None)
            st.rerun()
        if confirmou:
            try:
                servico.renomear(conversa.id, novo_titulo)
            except (ValueError, LookupError) as erro:
                st.error(str(erro))
            except Exception:
                st.error("Não foi possível salvar o título. Tente novamente.")
            else:
                st.session_state.pop("titulo_em_edicao_id", None)
                st.rerun()


def renderizar_pagina(
    servico: ServicoConversas, importacoes: ServicoImportacoes
) -> None:
    aplicar_estilos()
    try:
        conversa = inicializar_conexao(st.session_state, servico)
    except Exception:
        st.error(
            "Não foi possível iniciar as conversas. Verifique o banco local e atualize a página."
        )
        return

    renderizar_barra_lateral(servico, conversa)
    _renderizar_cabecalho_conversa(servico, conversa)

    try:
        _renderizar_historico(servico, conversa)
    except Exception:
        st.error("Não foi possível carregar o histórico desta conversa.")
    _renderizar_controles(importacoes, conversa)
