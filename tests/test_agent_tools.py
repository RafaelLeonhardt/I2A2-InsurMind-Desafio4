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

    limitado = ferramentas["executar_consulta"].invoke({"sql": "SELECT * FROM permitida"})
    recusado = ferramentas["executar_consulta"].invoke({"sql": "SELECT * FROM segredo"})
    descricao = ferramentas["descrever_tabela"].invoke({"tabela": "segredo"})

    assert "RESULTADO LIMITADO" in limitado
    assert recusado.startswith("FALHA:")
    assert descricao.startswith("FALHA:")
