import pytest

from src.agent.modelos import ContextoExecucao, TabelaPermitida
from src.agent.tools import build_tools
from src.conversas.modelos import ProvedorLLM
from src.data.store import DuckDBStore


def test_ferramentas_limitam_resultado_e_bloqueiam_outra_tabela(tmp_path):
    store = DuckDBStore(tmp_path / "tools.duckdb")
    store.execute("CREATE TABLE permitida AS SELECT * FROM range(5)")
    store.execute("CREATE TABLE segredo AS SELECT 999 AS valor")
    contexto = ContextoExecucao(
        "c1", ProvedorLLM.OPENAI, (),
        (TabelaPermitida("dados.csv", "permitida", 5, 1),),
    )
    ferramentas = {f.name: f for f in build_tools(store, contexto, [], max_rows=2)}

    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "permitida"})
    limitado = ferramentas["executar_consulta"].invoke({"sql": "SELECT * FROM permitida"})
    recusado = ferramentas["executar_consulta"].invoke({"sql": "SELECT * FROM segredo"})
    descricao = ferramentas["descrever_tabela"].invoke({"tabela": "segredo"})

    assert "RESULTADO LIMITADO" in limitado
    assert recusado.startswith("FALHA:")
    assert descricao.startswith("FALHA:")


def _ferramentas_analiticas(tmp_path, figures=None, max_rows=20, max_chars=20_000):
    store = DuckDBStore(tmp_path / "motor.duckdb")
    store.execute(
        "CREATE TABLE cabecalhos(id INTEGER, fornecedor VARCHAR, mes INTEGER)"
    )
    store.execute(
        "INSERT INTO cabecalhos VALUES (1, 'A', 1), (2, 'B', 1), (3, 'A', 2)"
    )
    store.execute(
        "CREATE TABLE itens(nota_id INTEGER, quantidade INTEGER, valor_unitario DOUBLE)"
    )
    store.execute(
        "INSERT INTO itens VALUES (1, 2, 10), (1, 1, 5), (2, 4, 7.5), (3, 3, 2)"
    )
    contexto = ContextoExecucao(
        "c1", ProvedorLLM.OPENAI, (),
        (
            TabelaPermitida("cabecalhos.csv", "cabecalhos", 3, 3),
            TabelaPermitida("itens.csv", "itens", 4, 3),
        ),
    )
    saida_figuras = figures if figures is not None else []
    ferramentas = {
        f.name: f for f in build_tools(
            store, contexto, saida_figuras, max_rows=max_rows, max_chars=max_chars
        )
    }
    return store, ferramentas, saida_figuras


def test_consulta_exige_catalogo_e_todas_as_tabelas_descritas(tmp_path):
    _, ferramentas, _ = _ferramentas_analiticas(tmp_path)
    sql = "SELECT * FROM cabecalhos JOIN itens ON id = nota_id"

    assert "liste os dados" in ferramentas["executar_consulta"].invoke({"sql": sql})
    assert "liste os dados" in ferramentas["descrever_tabela"].invoke(
        {"tabela": "cabecalhos"}
    )
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "CABECALHOS"})
    assert "itens" in ferramentas["executar_consulta"].invoke({"sql": sql})
    ferramentas["descrever_tabela"].invoke({"tabela": "itens"})
    assert "FALHA:" not in ferramentas["executar_consulta"].invoke({"sql": sql})


def test_nova_fabrica_reinicia_estado_de_inspecao(tmp_path):
    store, ferramentas, _ = _ferramentas_analiticas(tmp_path)
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "cabecalhos"})
    assert "FALHA:" not in ferramentas["executar_consulta"].invoke(
        {"sql": "SELECT COUNT(*) AS total FROM cabecalhos"}
    )
    contexto = ContextoExecucao(
        "c1", ProvedorLLM.OPENAI, (),
        (TabelaPermitida("cabecalhos.csv", "cabecalhos", 3, 3),),
    )
    novas = {f.name: f for f in build_tools(store, contexto, [])}
    assert "liste os dados" in novas["executar_consulta"].invoke(
        {"sql": "SELECT COUNT(*) AS total FROM cabecalhos"}
    )


def test_motor_executa_agregacao_filtro_calculo_ordenacao_e_juncao(tmp_path):
    _, ferramentas, _ = _ferramentas_analiticas(tmp_path)
    ferramentas["listar_dados_disponiveis"].invoke({})
    for tabela in ("cabecalhos", "itens"):
        ferramentas["descrever_tabela"].invoke({"tabela": tabela})
    resultado = ferramentas["executar_consulta"].invoke({"sql": """
        SELECT c.fornecedor,
               SUM(i.quantidade * i.valor_unitario) AS total,
               AVG(i.valor_unitario) AS media,
               COUNT(*) AS itens
        FROM cabecalhos c JOIN itens i ON c.id = i.nota_id
        WHERE c.mes = 1
        GROUP BY c.fornecedor
        ORDER BY total DESC
    """})
    assert "A" in resultado and "25" in resultado
    assert "B" in resultado and "30" in resultado


def test_resultado_vazio_e_limites_sao_formatados(tmp_path):
    _, ferramentas, _ = _ferramentas_analiticas(tmp_path, max_rows=1, max_chars=35)
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "cabecalhos"})
    vazio = ferramentas["executar_consulta"].invoke(
        {"sql": "SELECT * FROM cabecalhos WHERE id < 0"}
    )
    limitado = ferramentas["executar_consulta"].invoke(
        {"sql": "SELECT * FROM cabecalhos ORDER BY id"}
    )
    assert vazio == "RESULTADO VAZIO: a consulta não retornou linhas."
    assert "RESULTADO LIMITADO" in limitado


def test_remocao_concorrente_da_tabela_produz_falha_segura(tmp_path):
    store, ferramentas, _ = _ferramentas_analiticas(tmp_path)
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "cabecalhos"})
    store.remover_tabela("cabecalhos")
    resposta = ferramentas["executar_consulta"].invoke(
        {"sql": "SELECT * FROM cabecalhos"}
    )
    assert resposta == "FALHA: não foi possível executar a consulta nos dados atuais."


@pytest.mark.parametrize("tipo", ["barras", "linhas", "dispersao"])
def test_graficos_validos_sao_adicionados_uma_vez(tmp_path, tipo):
    _, ferramentas, figures = _ferramentas_analiticas(tmp_path)
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "cabecalhos"})
    resposta = ferramentas["gerar_grafico"].invoke({
        "sql": "SELECT mes, COUNT(*) AS total FROM cabecalhos GROUP BY mes ORDER BY mes",
        "tipo": tipo, "eixo_x": "mes", "eixo_y": "total", "titulo": "Notas",
    })
    assert resposta.startswith(f"Gráfico de {tipo}")
    assert len(figures) == 1
    assert figures[0].layout.title.text == "Notas"


@pytest.mark.parametrize("alteracao", [
    {"tipo": "pizza"}, {"eixo_x": "ausente"},
    {"sql": "SELECT mes, COUNT(*) total FROM cabecalhos WHERE mes < 0 GROUP BY mes"},
])
def test_falha_de_grafico_nao_deixa_figura_parcial(tmp_path, alteracao):
    _, ferramentas, figures = _ferramentas_analiticas(tmp_path)
    ferramentas["listar_dados_disponiveis"].invoke({})
    ferramentas["descrever_tabela"].invoke({"tabela": "cabecalhos"})
    entrada = {
        "sql": "SELECT mes, COUNT(*) AS total FROM cabecalhos GROUP BY mes",
        "tipo": "barras", "eixo_x": "mes", "eixo_y": "total", "titulo": "",
    }
    entrada.update(alteracao)
    assert ferramentas["gerar_grafico"].invoke(entrada).startswith("FALHA:")
    assert figures == []
