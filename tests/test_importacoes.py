from io import BytesIO

from src.conversas.servico_conversas import ServicoConversas
import pytest

from src.data.migrations import ErroMigration, inicializar_banco
from src.data.repositorio_conversas import RepositorioConversas
from src.data.repositorio_importacoes import RepositorioImportacoes
from src.data.store import DuckDBStore
from src.importacoes.modelos import EstadoImportacao
from src.importacoes.servico_importacoes import ServicoImportacoes


class Upload(BytesIO):
    def __init__(self, nome: str, conteudo: bytes):
        super().__init__(conteudo)
        self.name = nome

    def getvalue(self) -> bytes:
        return super().getvalue()


def _contexto(tmp_path):
    store = DuckDBStore(tmp_path / "warehouse.duckdb")
    inicializar_banco(store)
    repositorio = RepositorioImportacoes(store)
    importacoes = ServicoImportacoes(
        repositorio, store, tmp_path / "raw", tmp_path / "processed", 1024
    )
    conversas = ServicoConversas(RepositorioConversas(store), importacoes)
    return store, conversas, importacoes


def test_importa_csvs_homonimos_sem_colisao_e_isola_conversa(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    primeira = conversas.criar()
    segunda = conversas.criar()

    a = servico.importar(primeira.id, Upload("dados.csv", b"id;valor\n1;10\n"))
    b = servico.importar(primeira.id, Upload("dados.csv", b"id,valor\n2,20\n"))

    assert a.sucesso and b.sucesso
    assert a.importacao.tabela_fisica != b.importacao.tabela_fisica
    assert len(servico.listar(primeira.id)) == 2
    assert servico.listar(segunda.id) == []
    assert store.query(f'SELECT valor FROM "{a.importacao.tabela_fisica}"').iloc[0, 0] == 10


def test_falha_de_csv_fica_catalogada_sem_tabela_ou_original(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()

    resultado = servico.importar(conversa.id, Upload("vazio.csv", b"coluna\n"))

    assert not resultado.sucesso
    registro = servico.listar(conversa.id)[0]
    assert registro.estado == EstadoImportacao.FALHOU
    assert registro.tabela_fisica not in store.list_tables()
    assert not (tmp_path / "raw" / registro.caminho_relativo).exists()


def test_importa_csv_windows_1252_com_acentos(tmp_path):
    _, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()
    conteudo = 'NÚMERO;MUNICÍPIO\n1;São Paulo\n'.encode('cp1252')

    resultado = servico.importar(conversa.id, Upload("notas.csv", conteudo))

    assert resultado.sucesso
    assert resultado.importacao.quantidade_linhas == 1
    assert resultado.importacao.quantidade_colunas == 2


def test_excluir_conversa_remove_tabela_e_arquivos(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()
    resultado = servico.importar(conversa.id, Upload("dados.csv", b"id,valor\n1,10\n"))
    item = resultado.importacao

    conversas.excluir_e_selecionar(conversa.id)

    assert conversas.obter(conversa.id) is None
    assert item.tabela_fisica not in store.list_tables()
    assert not (tmp_path / "raw" / item.caminho_relativo).exists()


def test_excluir_arquivo_remove_somente_a_importacao_escolhida(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()
    removida = servico.importar(
        conversa.id, Upload("removida.csv", b"id,valor\n1,10\n")
    ).importacao
    preservada = servico.importar(
        conversa.id, Upload("preservada.csv", b"id,valor\n2,20\n")
    ).importacao

    servico.excluir(conversa.id, removida.id)

    restantes = servico.listar(conversa.id)
    assert [item.id for item in restantes] == [preservada.id]
    assert removida.tabela_fisica not in store.list_tables()
    assert preservada.tabela_fisica in store.list_tables()
    assert not (tmp_path / "raw" / removida.caminho_relativo).exists()
    assert (tmp_path / "raw" / preservada.caminho_relativo).exists()


def test_excluir_arquivo_nao_aceita_associacao_com_outra_conversa(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    proprietaria = conversas.criar()
    outra = conversas.criar()
    item = servico.importar(
        proprietaria.id, Upload("dados.csv", b"id,valor\n1,10\n")
    ).importacao

    with pytest.raises(LookupError):
        servico.excluir(outra.id, item.id)

    assert item.tabela_fisica in store.list_tables()
    assert servico.listar(proprietaria.id)[0].id == item.id


def test_adota_banco_legado_e_preserva_conversa(tmp_path):
    store = DuckDBStore(tmp_path / "legado.duckdb")
    store.execute("CREATE SCHEMA app")
    store.execute("CREATE TABLE app.conversas (id VARCHAR PRIMARY KEY, titulo VARCHAR NOT NULL, criada_em TIMESTAMP NOT NULL, atualizada_em TIMESTAMP NOT NULL)")
    store.execute("CREATE TABLE app.mensagens (id VARCHAR PRIMARY KEY, conversa_id VARCHAR NOT NULL, papel VARCHAR NOT NULL, conteudo VARCHAR NOT NULL, criada_em TIMESTAMP NOT NULL)")
    store.execute("INSERT INTO app.conversas VALUES ('c1', 'Legada', now(), now())")

    inicializar_banco(store)

    assert store.fetch_all("SELECT titulo FROM app.conversas") == [("Legada",)]
    assert [linha[0] for linha in store.fetch_all("SELECT versao FROM app.schema_migrations ORDER BY versao")] == [1, 2, 3]
    assert store.fetch_all("SELECT provedor_llm FROM app.conversas") == [("openai",)]


def test_checksum_divergente_bloqueia_inicializacao(tmp_path):
    store = DuckDBStore(tmp_path / "checksum.duckdb")
    inicializar_banco(store)
    store.execute("UPDATE app.schema_migrations SET checksum = 'alterado' WHERE versao = 1")

    with pytest.raises(ErroMigration):
        inicializar_banco(store)
