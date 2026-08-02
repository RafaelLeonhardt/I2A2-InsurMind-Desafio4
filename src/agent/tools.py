"""Ferramentas analíticas construídas com o catálogo da conversa capturado."""
from __future__ import annotations

import logging
from time import perf_counter

import plotly.express as px
from langchain_core.tools import tool

from src.agent.dicionario_dados import buscar_campos
from src.agent.modelos import ContextoExecucao, OrigemProgresso
from src.consultas.validador_sql import ConsultaRecusada, validar_sql
from src.data.store import DuckDBStore

logger = logging.getLogger(__name__)


def build_tools(
    store: DuckDBStore,
    contexto: ContextoExecucao,
    figures: list,
    max_rows: int = 200,
    max_chars: int = 20_000,
):
    catalogo = {
        item.tabela_fisica.lower(): item for item in contexto.tabelas_permitidas
    }
    catalogo_listado = False
    tabelas_descritas: set[str] = set()

    @tool
    def consultar_dicionario_dados(termos: str) -> str:
        """Consulta significado, conversão SQL e cuidados das colunas de NF-e.

        Aceita um ou mais nomes ou termos separados por vírgula. Uma busca vazia
        devolve o índice de todas as colunas conhecidas.
        """
        contexto.informar(
            "Consultando o dicionário semântico dos dados",
            OrigemProgresso.FERRAMENTA,
        )
        encontrados = buscar_campos(termos)
        logger.debug(
            "Dicionário consultado conversa_id=%s termos=%r resultados=%d.",
            contexto.conversa_id, termos, len(encontrados),
        )
        if not encontrados:
            return "FALHA: nenhum campo do dicionário corresponde aos termos informados."
        if not termos.strip():
            indice = "\n".join(
                f"- {nome} ({campo.entidades}; {campo.tipo_semantico})"
                for nome, campo in encontrados
            )
            return f"DICIONÁRIO NF-e — ÍNDICE ({len(encontrados)} campos)\n{indice}"
        blocos = []
        for nome, campo in encontrados:
            blocos.append(
                f"CAMPO: {nome}\n"
                f"Entidade: {campo.entidades}\n"
                f"Tipo semântico: {campo.tipo_semantico}\n"
                f"Descrição: {campo.descricao}\n"
                f"Regra SQL: {campo.regra_sql}\n"
                f"Cuidados: {campo.cuidados}"
            )
        return "\n\n".join(blocos)

    @tool
    def listar_dados_disponiveis() -> str:
        """Lista somente os arquivos e tabelas disponíveis na conversa atual."""
        nonlocal catalogo_listado
        contexto.informar(
            "Consultando o catálogo de arquivos da conversa",
            OrigemProgresso.FERRAMENTA,
        )
        catalogo_listado = True
        logger.debug(
            "Ferramenta listar_dados_disponiveis conversa_id=%s tabelas=%s.",
            contexto.conversa_id, list(catalogo),
        )
        if not catalogo:
            return "FALHA: não há importações concluídas nesta conversa."
        itens = "\n".join(
            f"- arquivo: {item.nome_arquivo}; tabela: {item.tabela_fisica}; "
            f"linhas: {item.quantidade_linhas}; colunas: {item.quantidade_colunas}"
            for item in catalogo.values()
        )
        return (
            f"CATÁLOGO COMPLETO ({len(catalogo)} arquivo(s)). Avalie todos os "
            "arquivos relevantes; não restrinja o período silenciosamente.\n"
            f"{itens}"
        )

    @tool
    def descrever_tabela(tabela: str) -> str:
        """Mostra nomes e tipos das colunas de uma tabela autorizada."""
        contexto.informar(
            "Inspecionando as colunas e os tipos dos dados",
            OrigemProgresso.FERRAMENTA,
        )
        logger.debug(
            "Ferramenta descrever_tabela conversa_id=%s tabela=%s.",
            contexto.conversa_id, tabela,
        )
        if not catalogo_listado:
            return "FALHA: liste os dados disponíveis antes de descrever uma tabela."
        nome = tabela.lower()
        item = catalogo.get(nome)
        if item is None:
            return "FALHA: tabela não autorizada ou não disponível nesta conversa."
        try:
            descricao = store.describe_table(item.tabela_fisica).to_markdown(index=False)
        except Exception:
            logger.exception(
                "Falha ao descrever tabela conversa_id=%s tabela=%s.",
                contexto.conversa_id, item.tabela_fisica,
            )
            return "FALHA: a tabela deixou de estar disponível. Atualize os arquivos."
        tabelas_descritas.add(nome)
        return descricao

    def executar(sql: str):
        inicio = perf_counter()
        contexto.informar(
            "Validando a consulta analítica", OrigemProgresso.FERRAMENTA
        )
        logger.debug(
            "Validando SQL conversa_id=%s sql=%r.", contexto.conversa_id, sql
        )
        try:
            validada = validar_sql(sql, set(catalogo), max_rows)
            if not catalogo_listado:
                return None, (
                    "FALHA: liste os dados disponíveis antes de executar uma consulta."
                )
            pendentes = sorted(validada.tabelas - tabelas_descritas)
            if pendentes:
                return None, (
                    "FALHA: descreva antes as tabelas usadas pela consulta: "
                    + ", ".join(pendentes)
                    + "."
                )
            contexto.informar(
                "Executando a consulta nos dados importados",
                OrigemProgresso.FERRAMENTA,
            )
            frame = store.executar_consulta_analitica(validada.sql)
        except ConsultaRecusada as erro:
            logger.warning(
                "SQL recusado conversa_id=%s motivo=%s sql=%r.",
                contexto.conversa_id, erro, sql,
            )
            return None, f"FALHA: {erro}"
        except Exception:
            logger.exception(
                "Falha ao executar SQL conversa_id=%s sql_validado=%r.",
                contexto.conversa_id, locals().get("validada"),
            )
            return None, "FALHA: não foi possível executar a consulta nos dados atuais."
        logger.debug(
            "SQL concluído conversa_id=%s tabelas=%s linhas=%d duracao_ms=%.1f.",
            contexto.conversa_id, sorted(validada.tabelas), len(frame),
            (perf_counter() - inicio) * 1000,
        )
        contexto.informar(
            f"Consulta concluída com {len(frame)} linha(s) de resultado",
            OrigemProgresso.FERRAMENTA,
        )
        truncado = len(frame) > max_rows
        return frame.head(max_rows), truncado

    @tool
    def executar_consulta(sql: str) -> str:
        """Executa um SELECT DuckDB nas tabelas autorizadas e devolve Markdown."""
        logger.debug("Ferramenta executar_consulta conversa_id=%s.", contexto.conversa_id)
        frame, estado = executar(sql)
        if frame is None:
            return estado
        if frame.empty:
            return "RESULTADO VAZIO: a consulta não retornou linhas."
        texto = frame.to_markdown(index=False)
        cortado_chars = len(texto) > max_chars
        texto = texto[:max_chars]
        if estado or cortado_chars:
            texto += "\n\nRESULTADO LIMITADO: agregue ou filtre os dados em SQL."
        return texto

    @tool
    def gerar_grafico(sql: str, tipo: str, eixo_x: str, eixo_y: str, titulo: str = "") -> str:
        """Cria gráfico de barras, linhas ou dispersão com uma consulta autorizada."""
        logger.debug(
            "Ferramenta gerar_grafico conversa_id=%s tipo=%s eixo_x=%s eixo_y=%s.",
            contexto.conversa_id, tipo, eixo_x, eixo_y,
        )
        if tipo not in {"barras", "linhas", "dispersao"}:
            return "FALHA: tipo deve ser barras, linhas ou dispersao."
        frame, estado = executar(sql)
        if frame is None:
            return estado
        if eixo_x not in frame.columns or eixo_y not in frame.columns:
            return "FALHA: os eixos precisam ser colunas retornadas pela consulta."
        if frame.empty:
            return "FALHA: a consulta não retornou dados para o gráfico."
        contexto.informar(
            "Preparando a visualização dos resultados",
            OrigemProgresso.FERRAMENTA,
        )
        plot = {"barras": px.bar, "linhas": px.line, "dispersao": px.scatter}[tipo]
        figures.append(plot(frame, x=eixo_x, y=eixo_y, title=titulo or None))
        sufixo = " O resultado foi limitado." if estado else ""
        return f"Gráfico de {tipo} criado com {len(frame)} linhas.{sufixo}"

    return [
        consultar_dicionario_dados,
        listar_dados_disponiveis,
        descrever_tabela,
        executar_consulta,
        gerar_grafico,
    ]
