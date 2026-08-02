"""Ferramentas analíticas construídas com o catálogo da conversa capturado."""
from __future__ import annotations

import plotly.express as px
from langchain_core.tools import tool

from src.agent.modelos import ContextoExecucao
from src.consultas.validador_sql import ConsultaRecusada, validar_sql
from src.data.store import DuckDBStore


def build_tools(
    store: DuckDBStore,
    contexto: ContextoExecucao,
    figures: list,
    max_rows: int = 200,
    max_chars: int = 20_000,
):
    catalogo = {item.tabela_fisica: item for item in contexto.tabelas_permitidas}

    @tool
    def listar_dados_disponiveis() -> str:
        """Lista somente os arquivos e tabelas disponíveis na conversa atual."""
        if not catalogo:
            return "FALHA: não há importações concluídas nesta conversa."
        return "\n".join(
            f"- arquivo: {item.nome_arquivo}; tabela: {item.tabela_fisica}; "
            f"linhas: {item.quantidade_linhas}; colunas: {item.quantidade_colunas}"
            for item in catalogo.values()
        )

    @tool
    def descrever_tabela(tabela: str) -> str:
        """Mostra nomes e tipos das colunas de uma tabela autorizada."""
        if tabela not in catalogo:
            return "FALHA: tabela não autorizada ou não disponível nesta conversa."
        try:
            return store.describe_table(tabela).to_markdown(index=False)
        except Exception:
            return "FALHA: a tabela deixou de estar disponível. Atualize os arquivos."

    def executar(sql: str):
        try:
            validada = validar_sql(sql, set(catalogo), max_rows)
            frame = store.executar_consulta_analitica(validada.sql)
        except ConsultaRecusada as erro:
            return None, f"FALHA: {erro}"
        except Exception:
            return None, "FALHA: não foi possível executar a consulta nos dados atuais."
        truncado = len(frame) > max_rows
        return frame.head(max_rows), truncado

    @tool
    def executar_consulta(sql: str) -> str:
        """Executa um SELECT DuckDB nas tabelas autorizadas e devolve Markdown."""
        frame, estado = executar(sql)
        if frame is None:
            return estado
        texto = frame.to_markdown(index=False)
        cortado_chars = len(texto) > max_chars
        texto = texto[:max_chars]
        if estado or cortado_chars:
            texto += "\n\nRESULTADO LIMITADO: agregue ou filtre os dados em SQL."
        return texto

    @tool
    def gerar_grafico(sql: str, tipo: str, eixo_x: str, eixo_y: str, titulo: str = "") -> str:
        """Cria gráfico de barras, linhas ou dispersão com uma consulta autorizada."""
        if tipo not in {"barras", "linhas", "dispersao"}:
            return "FALHA: tipo deve ser barras, linhas ou dispersao."
        frame, estado = executar(sql)
        if frame is None:
            return estado
        if eixo_x not in frame.columns or eixo_y not in frame.columns:
            return "FALHA: os eixos precisam ser colunas retornadas pela consulta."
        if frame.empty:
            return "FALHA: a consulta não retornou dados para o gráfico."
        plot = {"barras": px.bar, "linhas": px.line, "dispersao": px.scatter}[tipo]
        figures.append(plot(frame, x=eixo_x, y=eixo_y, title=titulo or None))
        sufixo = " O resultado foi limitado." if estado else ""
        return f"Gráfico de {tipo} criado com {len(frame)} linhas.{sufixo}"

    return [listar_dados_disponiveis, descrever_tabela, executar_consulta, gerar_grafico]
