"""Composição da página conversacional e tratamento de seus eventos."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from html import escape
import json
import logging
from pathlib import Path
from queue import Empty, Queue
from time import sleep

import streamlit as st

from src.agent.modelos import MensagemProgresso, OrigemProgresso
from src.agent.provedores import disponibilidade_provedores, nome_provedor
from src.conversas.modelos import Conversa, ProvedorLLM
from src.conversas.servico_conversas import ServicoConversas
from src.consultas.servico_consultas import ErroConsulta, ServicoConsultas
from src.interface.estado_interface import (
    chave_transitoria,
    composer_habilitado,
    inicializar_conexao,
    orientacao_estado_vazio,
)
from src.importacoes.modelos import EstadoImportacao
from src.importacoes.servico_importacoes import ServicoImportacoes

logger = logging.getLogger(__name__)

PREFIXOS_ORIGEM = {
    OrigemProgresso.APLICACAO: "App",
    OrigemProgresso.FERRAMENTA: "Tool",
    OrigemProgresso.LLM: "LLM",
    OrigemProgresso.LANGCHAIN: "Flow",
}


def _html_etapas(etapas: list[MensagemProgresso]) -> str:
    """Monta o progresso com uma classe visual segura para cada origem."""
    linhas = []
    for indice, etapa in enumerate(etapas):
        atual = indice == len(etapas) - 1
        estado = "atual" if atual else "concluida"
        simbolo = "◌" if atual else "✓"
        linhas.append(
            f'<div class="etapa-progresso etapa-{etapa.origem.value} {estado}">'
            f'<span aria-hidden="true">{simbolo}</span>'
            f'<span><strong class="prefixo-etapa">'
            f'[{PREFIXOS_ORIGEM[etapa.origem]}]</strong> '
            f'{escape(etapa.texto)}</span></div>'
        )
    return f'<div class="etapas-progresso">{"".join(linhas)}</div>'


def aplicar_estilos() -> None:
    """Define a identidade visual neutra da interface conversacional."""
    caminho_css = Path(__file__).with_name("pagina_chat.css")
    css = caminho_css.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _titulo_curto(titulo: str, limite: int = 34) -> str:
    return titulo if len(titulo) <= limite else f"{titulo[: limite - 1]}…"


def _ativar_scroll_automatico_historico(conversa_id: str) -> None:
    """Mantém o viewport na mensagem mais recente ao carregar e durante a execução."""
    seletor = json.dumps(
        f'[class*="st-key-historico_mensagens_{conversa_id}"]'
    )
    st.iframe(
        f"""
        <script>
        (() => {{
          const historico = window.parent.document.querySelector({seletor});
          if (!historico) return;
          let quadro = null;
          const irParaFim = () => {{
            if (quadro) cancelAnimationFrame(quadro);
            quadro = requestAnimationFrame(() => {{
              historico.scrollTop = historico.scrollHeight;
            }});
          }};
          irParaFim();
          const observador = new MutationObserver(irParaFim);
          observador.observe(historico, {{
            childList: true,
            subtree: true,
            characterData: true
          }});
          window.addEventListener("beforeunload", () => observador.disconnect());
        }})();
        </script>
        """,
        height=1,
    )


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


def _renderizar_historico(
    servico: ServicoConversas,
    importacoes: ServicoImportacoes,
    conversa: Conversa,
) -> None:
    """Renderiza mensagens em uma região rolável separada do composer."""
    mensagens = servico.obter_mensagens(conversa.id)
    if not mensagens:
        titulo, orientacao = orientacao_estado_vazio(importacoes.listar(conversa.id))
        st.markdown(
            f"""
            <section class="bloco-inicial">
              <span class="icone-vazio" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none"><path d="M5 6.5h14v9H10l-4 3v-3H5z"/></svg>
              </span>
              <h2>{escape(titulo)}</h2>
              <p>{escape(orientacao)}</p>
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
            with st.chat_message("assistant"):
                st.markdown(mensagem.conteudo)

    figuras = st.session_state.get(chave_transitoria("figuras", conversa.id), ())
    for figura in figuras:
        st.plotly_chart(figura, use_container_width=True)
    if figuras:
        st.caption(
            "Gráfico desta execução. O texto fica no histórico, mas o gráfico não "
            "é reconstruído após reiniciar a aplicação."
        )


def _renderizar_importacoes(
    servico: ServicoImportacoes, conversa: Conversa
) -> None:
    importacoes = servico.listar(conversa.id)
    chave_confirmacao = chave_transitoria("confirmar_exclusao", conversa.id)
    item_em_confirmacao = st.session_state.get(chave_confirmacao)
    with st.container(key="arquivos_conversa", horizontal=True, gap="small"):
        for item in importacoes:
            if item.estado == EstadoImportacao.CONCLUIDA:
                detalhe = (
                    f"{item.quantidade_linhas} linhas · {item.quantidade_colunas} colunas"
                )
                classe = "concluida"
            elif item.estado == EstadoImportacao.FALHOU:
                detalhe = "Falha no upload"
                descricao = item.erro_publico or detalhe
                classe = "falhou"
            else:
                detalhe = item.estado.value.capitalize()
                classe = "processando"
            if item.estado != EstadoImportacao.FALHOU:
                descricao = detalhe
            with st.container(
                key=f"chip_arquivo_{classe}_{item.id}", border=True, width=230
            ):
                if item_em_confirmacao == item.id:
                    st.markdown(
                        '<div class="confirmacao-arquivo">'
                        '<strong>Remover este arquivo?</strong></div>',
                        unsafe_allow_html=True,
                    )
                    remover, cancelar = st.columns(2, gap="small")
                    with remover:
                        confirmou = st.button(
                            "Remover",
                            key=f"confirmar_exclusao_arquivo_{item.id}",
                            type="primary",
                            use_container_width=True,
                        )
                    with cancelar:
                        cancelou = st.button(
                            "Cancelar",
                            key=f"cancelar_exclusao_arquivo_{item.id}",
                            use_container_width=True,
                        )
                    if cancelou:
                        st.session_state.pop(chave_confirmacao, None)
                        st.rerun()
                    if confirmou:
                        try:
                            servico.excluir(conversa.id, item.id)
                        except (LookupError, OSError) as erro:
                            st.session_state[
                                chave_transitoria("aviso_importacao", conversa.id)
                            ] = (str(erro), "⚠️")
                        except Exception:
                            st.session_state[
                                chave_transitoria("aviso_importacao", conversa.id)
                            ] = (
                                "Não foi possível excluir o arquivo.", "⚠️"
                            )
                        else:
                            st.session_state[
                                chave_transitoria("aviso_importacao", conversa.id)
                            ] = (
                                "Arquivo removido. O contexto das próximas respostas "
                                "foi atualizado; o histórico anterior foi preservado.",
                                "✅",
                            )
                        st.session_state.pop(chave_confirmacao, None)
                        st.rerun()
                    continue

                st.markdown(
                    '<div class="conteudo-chip-arquivo" '
                    f'title="{escape(descricao)}">'
                    '<span class="icone-arquivo" aria-hidden="true">'
                    '<svg viewBox="0 0 24 24" fill="none">'
                    '<path d="M7 3.5h7l3 3v14H7z"/>'
                    '<path d="M14 3.5v3h3M10 11h4M10 14h4"/>'
                    '</svg></span>'
                    f'<span><strong>{escape(item.nome_original)}</strong>'
                    f'<small>{escape(detalhe)}</small>'
                    + (
                        '<button type="button" class="acao-tentar-upload '
                        'botao-abrir-upload" data-arquivo="'
                        f'{escape(item.nome_original, quote=True)}">'
                        'tentar de novo</button>'
                        if item.estado == EstadoImportacao.FALHOU else ""
                    )
                    + '</span></div>',
                    unsafe_allow_html=True,
                )
                if st.button(
                    "×", key=f"excluir_arquivo_{item.id}",
                    help=f"Excluir {item.nome_original}",
                ):
                    st.session_state[chave_confirmacao] = item.id
                    st.rerun()

def _conectar_seletor_compartilhado() -> None:
    """Liga os atalhos visuais ao uploader e espelha seu progresso real."""
    st.iframe(
        """
        <script>
        (() => {
          const doc = window.parent.document;
          const seletorUploader = '.st-key-anexar_csv input[type="file"]';
          const abrir = (evento) => {
            const botao = evento.target.closest('.botao-abrir-upload');
            if (!botao) return;
            evento.preventDefault();
            const input = doc.querySelector(seletorUploader);
            if (!input) return;
            const nome = botao.dataset.arquivo;
            const arquivo = nome ? window.parent.__arquivosSegurAi?.get(nome) : null;
            if (arquivo) {
              try {
                const transferencia = new DataTransfer();
                transferencia.items.add(arquivo);
                input.files = transferencia.files;
                input.dispatchEvent(new Event('change', { bubbles: true }));
                return;
              } catch (_) {
                // Alguns navegadores exigem uma nova seleção explícita.
              }
            }
            input.click();
          };
          if (!doc.documentElement.dataset.uploadCompartilhado) {
            window.parent.__arquivosSegurAi = new Map();
            doc.addEventListener('click', abrir);
            doc.addEventListener('change', (evento) => {
              if (!evento.target.matches(seletorUploader)) return;
              Array.from(evento.target.files || []).forEach((arquivo) => {
                window.parent.__arquivosSegurAi.set(arquivo.name, arquivo);
              });
            });
            doc.documentElement.dataset.uploadCompartilhado = 'true';
          }

          const uploader = doc.querySelector('.st-key-anexar_csv');
          const faixa = doc.querySelector(
            '.st-key-arquivos_conversa > [data-testid="stHorizontalBlock"]'
          );
          if (!uploader || !faixa) return;

          const atualizarProgresso = () => {
            faixa.querySelectorAll('.card-upload-transitorio').forEach(
              (card) => card.remove()
            );
            const arquivos = uploader.querySelectorAll(
              '[data-testid="stFileUploaderFile"]'
            );
            arquivos.forEach((arquivo) => {
              const nome = arquivo.querySelector('[data-testid="stFileUploaderFileName"]')
                ?.textContent?.trim() || arquivo.textContent.trim().split('\n')[0];
              const barra = arquivo.querySelector('[role="progressbar"]');
              const atributo = barra?.getAttribute('aria-valuenow');
              const valor = atributo === null || atributo === undefined ? NaN : Number(atributo);
              const progresso = Number.isFinite(valor) ? Math.max(0, Math.min(100, valor)) : null;
              const card = doc.createElement('div');
              card.className = 'card-upload-transitorio';
              card.innerHTML = `
                <span class="icone-arquivo" aria-hidden="true">
                  <svg viewBox="0 0 24 24" fill="none"><path d="M7 3.5h7l3 3v14H7z"/>
                  <path d="M14 3.5v3h3M10 11h4M10 14h4"/></svg>
                </span>
                <span class="dados-upload-transitorio"><strong></strong>
                  <small>Enviando... ${progresso === null ? '' : `${progresso}%`}</small>
                  <span class="trilho-upload"><i></i></span>
                </span>`;
              card.querySelector('strong').textContent = nome;
              card.querySelector('.trilho-upload i').style.width =
                `${progresso === null ? 0 : progresso}%`;
              faixa.appendChild(card);
            });
          };
          atualizarProgresso();
          new MutationObserver(atualizarProgresso).observe(uploader, {
            childList: true, subtree: true, attributes: true,
            attributeFilter: ['aria-valuenow', 'style']
          });
        })();
        </script>
        """,
        height=1,
    )


def _renderizar_controles(
    servico: ServicoImportacoes,
    consultas: ServicoConsultas,
    conversa: Conversa,
    area_execucao,
) -> None:
    _renderizar_importacoes(servico, conversa)

    chave_aviso_importacao = chave_transitoria("aviso_importacao", conversa.id)
    aviso = st.session_state.pop(chave_aviso_importacao, None)
    if aviso:
        mensagem, icone = aviso
        st.toast(mensagem, icon=icone)

    itens_importados = servico.listar(conversa.id)
    chave_consulta = chave_transitoria("consulta_em_andamento", conversa.id)
    executando = bool(st.session_state.get(chave_consulta))
    habilitado = composer_habilitado(itens_importados, executando)
    with st.container(key="composer"):
        anexo, pergunta = st.columns([.55, 8], vertical_alignment="center")
        with anexo:
            with st.container(key="anexar_csv"):
                geracao = st.session_state.get(f"geracao_upload_{conversa.id}", 0)
                arquivos = st.file_uploader(
                    "Anexar CSV ou ZIP",
                    type=["csv", "zip"],
                    accept_multiple_files=True,
                    key=f"csvs_{conversa.id}_{geracao}",
                    help=("Arquivos CSV de até 1 GB ou um ZIP contendo um ou "
                          "mais CSVs"),
                    label_visibility="collapsed",
                )
        with pergunta:
            geracao_pergunta = st.session_state.get(f"geracao_pergunta_{conversa.id}", 0)
            with st.form(f"pergunta_{conversa.id}_{geracao_pergunta}", border=False):
                campo, envio = st.columns([8, .55], vertical_alignment="center")
                with campo:
                    texto_pergunta = st.text_input(
                        "Pergunta",
                        placeholder=("Pergunte sobre seus dados..." if habilitado
                                     else "Anexe um CSV ou ZIP para começar"),
                        disabled=not habilitado,
                        label_visibility="collapsed",
                    )
                with envio:
                    with st.container(key="enviar_mensagem"):
                        enviar = st.form_submit_button(
                            "↑", disabled=not habilitado, help="Enviar mensagem"
                        )

    _conectar_seletor_compartilhado()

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
        st.session_state[chave_aviso_importacao] = (resumo, icone)
        st.session_state[f"geracao_upload_{conversa.id}"] = geracao + 1
        st.rerun()

    if enviar:
        conversa_capturada = conversa.id
        chave_figuras = chave_transitoria("figuras", conversa_capturada)
        chave_aviso_consulta = chave_transitoria("aviso_consulta", conversa_capturada)
        st.session_state[chave_consulta] = True
        # Uma nova pergunta invalida a visualização anterior imediatamente. Isso
        # impede que ela apareça abaixo de uma pergunta que falhou ou de outro contexto.
        st.session_state.pop(chave_figuras, None)
        try:
            with area_execucao.container():
                st.markdown(
                    f'<div class="mensagem-usuario">{escape(texto_pergunta)}</div>',
                    unsafe_allow_html=True,
                )
                with st.chat_message("assistant"):
                    with st.status(
                        "Consultando os dados...", expanded=True
                    ) as estado_execucao:
                        painel_etapas = st.empty()
                        etapas: list[MensagemProgresso] = []

                        def apresentar_etapa(etapa: MensagemProgresso) -> None:
                            if etapas and etapas[-1] == etapa:
                                return
                            etapas.append(etapa)
                            painel_etapas.markdown(
                                _html_etapas(etapas), unsafe_allow_html=True
                            )

                        fila_etapas: Queue[MensagemProgresso] = Queue()
                        with ThreadPoolExecutor(
                            max_workers=1,
                            thread_name_prefix="consulta-agente",
                        ) as executor:
                            futuro = executor.submit(
                                consultas.perguntar,
                                conversa_capturada,
                                texto_pergunta,
                                fila_etapas.put,
                            )
                            while not futuro.done() or not fila_etapas.empty():
                                try:
                                    apresentar_etapa(fila_etapas.get(timeout=0.1))
                                except Empty:
                                    sleep(0.05)
                            resultado = futuro.result()
                        apresentar_etapa(MensagemProgresso("Análise concluída"))
                        estado_execucao.update(
                            label="Análise concluída",
                            state="complete",
                            expanded=False,
                        )
        except ErroConsulta as erro:
            st.session_state[chave_aviso_consulta] = str(erro)
        except Exception:
            st.session_state[chave_aviso_consulta] = (
                "Não foi possível concluir a análise. Tente novamente."
            )
        else:
            st.session_state[chave_figuras] = resultado.figuras
            st.session_state[f"geracao_pergunta_{conversa_capturada}"] = geracao_pergunta + 1
        finally:
            st.session_state.pop(chave_consulta, None)
        st.rerun()

    aviso_consulta = st.session_state.pop(
        chave_transitoria("aviso_consulta", conversa.id), None
    )
    if aviso_consulta:
        st.error(aviso_consulta)

    st.markdown(
        '<div class="legenda-composer">Arquivos CSV ou ZIP contendo CSVs · '
        "respostas calculadas sobre os dados desta conversa.</div>",
        unsafe_allow_html=True,
    )


def _renderizar_cabecalho_conversa(
    servico: ServicoConversas, conversa: Conversa
) -> None:
    """Exibe o título ou seu formulário de edição inline."""
    editando = st.session_state.get("titulo_em_edicao_id") == conversa.id
    disponibilidade = disponibilidade_provedores()

    def renderizar_seletor() -> None:
        with st.container(key=f"seletor_provedor_{conversa.id}"):
            with st.popover(nome_provedor(conversa.provedor_llm)):
                for provedor in ProvedorLLM:
                    disponivel, explicacao = disponibilidade[provedor]
                    if st.button(
                        nome_provedor(provedor),
                        key=f"provedor_{conversa.id}_{provedor.value}",
                        disabled=not disponivel or provedor == conversa.provedor_llm,
                        help=None if disponivel else explicacao,
                        use_container_width=True,
                    ):
                        servico.alterar_provedor(conversa.id, provedor)
                        st.rerun()

    with st.container(key="cabecalho_conversa"):
        if not editando:
            titulo, editar, provedor = st.columns(
                [12, .55, 2.2], gap="small", vertical_alignment="center"
            )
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
                    icon=":material/edit:",
                ):
                    st.session_state.titulo_em_edicao_id = conversa.id
                    st.rerun()
            with provedor:
                renderizar_seletor()
            return

        edicao, provedor = st.columns(
            [12.55, 2.2], gap="small", vertical_alignment="center"
        )
        with edicao:
            with st.form(key=f"form_titulo_{conversa.id}", border=False):
                campo, salvar, cancelar = st.columns(
                    [10, .55, .55], gap="small", vertical_alignment="center"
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
                        "Salvar", type="primary", icon=":material/check:",
                        help="Salvar título"
                    )
                with cancelar:
                    cancelou = st.form_submit_button(
                        "Cancelar", icon=":material/close:", help="Cancelar edição"
                    )
        with provedor:
            renderizar_seletor()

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
    servico: ServicoConversas,
    importacoes: ServicoImportacoes,
    consultas: ServicoConsultas,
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
        with st.container(
            key=f"historico_mensagens_{conversa.id}",
            border=False,
        ):
            _renderizar_historico(servico, importacoes, conversa)
            area_execucao = st.empty()
    except Exception:
        logger.exception(
            "Falha ao carregar histórico conversa_id=%s.", conversa.id
        )
        st.error("Não foi possível carregar o histórico desta conversa.")
        area_execucao = st.empty()
    else:
        try:
            _ativar_scroll_automatico_historico(conversa.id)
        except Exception:
            logger.exception(
                "Falha ao ativar scroll automático conversa_id=%s.", conversa.id
            )
    _renderizar_controles(importacoes, consultas, conversa, area_execucao)
