from io import BytesIO

import pytest

from src.agent.modelos import OrigemProgresso, ResultadoAgente
from src.config import Settings
from src.consultas.servico_consultas import ErroConsulta, ServicoConsultas
from src.consultas.validador_sql import ConsultaRecusada, validar_sql
from src.conversas.modelos import ProvedorLLM
from src.conversas.servico_conversas import ServicoConversas
from src.data.migrations import inicializar_banco
from src.data.repositorio_conversas import RepositorioConversas
from src.data.repositorio_importacoes import RepositorioImportacoes
from src.data.store import DuckDBStore
from src.importacoes.servico_importacoes import ServicoImportacoes


class Upload(BytesIO):
    name = "dados.csv"


def _settings(**alteracoes):
    valores = dict(
        openai_api_key="teste", openai_model="modelo-openai",
        anthropic_api_key="teste", anthropic_model="modelo-claude",
        max_history_messages=4, max_question_chars=100,
        max_query_rows=2, max_result_chars=1000, max_agent_steps=8,
    )
    valores.update(alteracoes)
    return Settings(**valores)


def _contexto(tmp_path, executor):
    store = DuckDBStore(tmp_path / "consultas.duckdb")
    inicializar_banco(store)
    repo_conversas = RepositorioConversas(store)
    repo_importacoes = RepositorioImportacoes(store)
    importacoes = ServicoImportacoes(
        repo_importacoes, store, tmp_path / "raw", tmp_path / "processed", 1024
    )
    conversas = ServicoConversas(repo_conversas, importacoes)
    servico = ServicoConsultas(
        repo_conversas, repo_importacoes, store, _settings(), executor
    )
    return store, conversas, importacoes, servico


@pytest.mark.parametrize("sql", [
    "INSERT INTO permitida VALUES (1)",
    "UPDATE permitida SET valor = 0",
    "DELETE FROM permitida",
    "DROP TABLE permitida",
    "COPY permitida TO '/tmp/x.csv'",
    "ATTACH 'outro.duckdb' AS outro",
    "PRAGMA show_tables",
    "SELECT * FROM read_csv_auto('/tmp/x.csv')",
    "SELECT * FROM duckdb_tables()",
    "SELECT * FROM app.importacoes",
    "SELECT * FROM proibida",
    "SELECT * FROM permitida; SELECT 1",
    "SELECT * FROM permitida; -- comentário\nSELECT 1",
    "WITH interna AS (SELECT * FROM app.importacoes) SELECT * FROM interna",
    "SELECT * FROM parquet_scan('/tmp/dados.parquet')",
    "SELECT * FROM glob('/tmp/*.csv')",
])
def test_validador_recusa_escrita_acesso_externo_e_tabela_estranha(sql):
    with pytest.raises(ConsultaRecusada):
        validar_sql(sql, {"permitida"}, 10)


@pytest.mark.parametrize("sql", [
    "SELECT * FROM permitida",
    "SELECT categoria, SUM(valor) FROM permitida GROUP BY categoria",
    "WITH totais AS (SELECT SUM(valor) total FROM permitida) SELECT * FROM totais",
    "SELECT a.valor FROM permitida a JOIN segunda b ON a.id = b.id",
    "WITH a AS (SELECT * FROM permitida), b AS (SELECT * FROM segunda) "
    "SELECT * FROM a JOIN b USING (id)",
    "SELECT * FROM (SELECT * FROM permitida WHERE valor > 0) AS filtrada",
    'SELECT * FROM "PERMITIDA"',
])
def test_validador_aceita_consultas_analiticas(sql):
    validada = validar_sql(sql, {"permitida", "segunda"}, 10)
    assert validada.sql.endswith('LIMIT 11')
    assert validada.tabelas <= {"permitida", "segunda"}


def test_servico_persiste_pergunta_e_resposta_com_catalogo_isolado(tmp_path):
    contextos = []
    etapas = []

    def executor(_store, contexto, _settings):
        contextos.append(contexto)
        return ResultadoAgente("Total calculado: 30.", (), contexto.provedor)

    _, conversas, importacoes, servico = _contexto(tmp_path, executor)
    primeira = conversas.criar()
    segunda = conversas.criar()
    importacoes.importar(primeira.id, Upload(b"id,valor\n1,10\n2,20\n"))
    importacoes.importar(segunda.id, Upload(b"id,valor\n3,999\n"))

    resultado = servico.perguntar(
        primeira.id, "Qual é o total?", notificar_progresso=etapas.append
    )

    assert resultado.texto == "Total calculado: 30."
    assert [m.papel for m in conversas.obter_mensagens(primeira.id)] == [
        "usuario", "assistente"
    ]
    assert len(contextos[0].tabelas_permitidas) == 1
    assert contextos[0].tabelas_permitidas[0].quantidade_linhas == 2
    assert [etapa.texto for etapa in etapas[:2]] == [
        "Validando a pergunta e os arquivos disponíveis",
        "Preparando o histórico e o catálogo da conversa",
    ]
    assert etapas[-1].texto == "Salvando a resposta no histórico"
    assert all(etapa.origem == OrigemProgresso.APLICACAO for etapa in etapas)


def test_falha_do_agente_preserva_pergunta_sem_resposta_falsa(tmp_path):
    def executor(*_args):
        raise RuntimeError("Falha controlada")

    _, conversas, importacoes, servico = _contexto(tmp_path, executor)
    conversa = conversas.criar()
    importacoes.importar(conversa.id, Upload(b"id,valor\n1,10\n"))

    with pytest.raises(ErroConsulta, match="Não foi possível concluir"):
        servico.perguntar(conversa.id, "Qual é o valor?")

    mensagens = conversas.obter_mensagens(conversa.id)
    assert [(m.papel, m.conteudo) for m in mensagens] == [
        ("usuario", "Qual é o valor?")
    ]


def test_provedor_persiste_apenas_na_conversa_escolhida(tmp_path):
    _, conversas, _, _ = _contexto(tmp_path, lambda *_: None)
    primeira = conversas.criar()
    segunda = conversas.criar()

    conversas.alterar_provedor(primeira.id, ProvedorLLM.ANTHROPIC)

    assert conversas.obter(primeira.id).provedor_llm == ProvedorLLM.ANTHROPIC
    assert conversas.obter(segunda.id).provedor_llm == ProvedorLLM.OPENAI
