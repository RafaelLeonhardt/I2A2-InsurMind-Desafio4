from io import BytesIO
from zipfile import ZipFile

import duckdb
import pytest

from src.conversas.servico_conversas import ServicoConversas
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


def _zip(**arquivos: bytes) -> bytes:
    conteudo = BytesIO()
    with ZipFile(conteudo, "w") as zip_file:
        for nome, dados in arquivos.items():
            zip_file.writestr(nome, dados)
    return conteudo.getvalue()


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


def test_importa_somente_csvs_contidos_no_zip_sem_catalogar_o_zip(tmp_path):
    _, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()
    conteudo = _zip(**{
        "pasta/cabecalhos.csv": b"id,valor\n1,10\n",
        "itens.CSV": b"id;quantidade\n1;2\n",
        "leia-me.txt": b"nao importar",
    })

    resultados = servico.importar_lote(
        conversa.id, [Upload("lote-de-notas.zip", conteudo)]
    )

    assert all(resultado.sucesso for resultado in resultados)
    assert [resultado.nome_original for resultado in resultados] == [
        "cabecalhos.csv", "itens.CSV",
    ]
    importacoes = servico.listar(conversa.id)
    assert {item.nome_original for item in importacoes} == {
        "cabecalhos.csv", "itens.CSV",
    }
    assert not any("zip" in item.nome_original.lower() for item in importacoes)
    assert not any(caminho.suffix == ".zip" for caminho in (tmp_path / "raw").rglob("*"))


def test_zip_sem_csv_nao_cria_registro(tmp_path):
    _, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()

    resultados = servico.importar_lote(
        conversa.id, [Upload("documentos.zip", _zip(**{"leia-me.txt": b"texto"}))]
    )

    assert len(resultados) == 1
    assert resultados[0].erro == "O arquivo ZIP não contém nenhum arquivo CSV."
    assert servico.listar(conversa.id) == []


def test_zip_invalido_nao_cria_registro(tmp_path):
    _, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()

    resultados = servico.importar_lote(
        conversa.id, [Upload("corrompido.zip", b"nao e um zip")]
    )

    assert resultados[0].erro == "Não foi possível abrir o arquivo ZIP."
    assert servico.listar(conversa.id) == []


def test_csv_do_zip_respeita_limite_sem_ser_descompactado_ou_registrado(tmp_path):
    _, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()

    resultados = servico.importar_lote(
        conversa.id, [Upload("grande.zip", _zip(**{"grande.csv": b"x" * 1025}))]
    )

    assert resultados[0].nome_original == "grande.csv"
    assert "excede o limite" in resultados[0].erro
    assert servico.listar(conversa.id) == []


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


def test_chave_de_acesso_identifica_nota_e_vincula_seus_itens(tmp_path):
    store, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()
    chave = "0" + "1" * 43
    cabecalhos = (
        f"chave de acesso,VALOR NOTA FISCAL\n{chave},100\n{chave},100\n"
    ).encode()
    itens = (
        "CHAVE DE ACESSO,NÚMERO PRODUTO,VALOR TOTAL\n"
        f"{chave},1,40\n{chave},2,60\n"
    ).encode()

    nota = servico.importar(conversa.id, Upload("cabecalhos.csv", cabecalhos))
    item = servico.importar(conversa.id, Upload("itens.csv", itens))

    assert nota.sucesso and item.sucesso
    assert nota.importacao.quantidade_linhas == 1
    assert item.importacao.quantidade_linhas == 2
    vinculados = store.query(
        f'SELECT COUNT(*) AS total FROM "{nota.importacao.tabela_fisica}" n '
        f'JOIN "{item.importacao.tabela_fisica}" i '
        'ON n."CHAVE DE ACESSO" = i."CHAVE DE ACESSO"'
    )
    assert vinculados.iloc[0, 0] == 2
    assert store.query(
        f'SELECT "CHAVE DE ACESSO" FROM "{nota.importacao.tabela_fisica}"'
    ).iloc[0, 0] == chave
    with pytest.raises(duckdb.ConstraintException):
        store.execute(
            f'INSERT INTO "{nota.importacao.tabela_fisica}" VALUES (?, ?)',
            (chave, 200),
        )


@pytest.mark.parametrize("conteudo, mensagem", [
    (
        b"CHAVE DE ACESSO,VALOR\n123,10\n",
        "44 dígitos",
    ),
    (
        (
            "CHAVE DE ACESSO,VALOR\n"
            f"{'1' * 44},10\n{'1' * 44},20\n"
        ).encode(),
        "notas diferentes",
    ),
])
def test_chave_de_acesso_invalida_nao_deixa_estado_parcial(
    tmp_path, conteudo, mensagem
):
    store, conversas, servico = _contexto(tmp_path)
    conversa = conversas.criar()

    resultado = servico.importar(
        conversa.id, Upload("cabecalhos.csv", conteudo)
    )

    assert not resultado.sucesso
    assert mensagem in resultado.erro
    registro = servico.listar(conversa.id)[0]
    assert registro.estado == EstadoImportacao.FALHOU
    assert registro.tabela_fisica not in store.list_tables()
    assert not (tmp_path / "raw" / registro.caminho_relativo).exists()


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
