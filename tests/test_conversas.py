from datetime import datetime, timezone
from uuid import uuid4

from src.conversas.servico_conversas import ServicoConversas
from src.data.repositorio_conversas import RepositorioConversas
from src.data.store import DuckDBStore
from src.interface.estado_interface import inicializar_conexao


def _criar_contexto(tmp_path):
    store = DuckDBStore(db_path=tmp_path / "conversas.duckdb")
    repositorio = RepositorioConversas(store)
    servico = ServicoConversas(repositorio)
    return store, repositorio, servico


def test_inicializacao_e_criacao_sao_idempotentes(tmp_path):
    _, repositorio, servico = _criar_contexto(tmp_path)
    repositorio.inicializar()
    repositorio.inicializar()

    criada = servico.criar()

    assert servico.obter(criada.id) == criada
    assert servico.listar() == [criada]


def test_listagem_ordena_por_atualizacao_mais_recente(tmp_path):
    store, _, servico = _criar_contexto(tmp_path)
    primeira = servico.criar()
    segunda = servico.criar()
    store.execute(
        "UPDATE app.conversas SET atualizada_em = ? WHERE id = ?",
        (datetime(2030, 1, 1), primeira.id),
    )

    assert [c.id for c in servico.listar()] == [primeira.id, segunda.id]


def test_renomeia_conversa_e_normaliza_espacos(tmp_path):
    _, _, servico = _criar_contexto(tmp_path)
    conversa = servico.criar()

    renomeada = servico.renomear(conversa.id, "  Análise de sinistros  ")

    assert renomeada.titulo == "Análise de sinistros"
    assert servico.obter(conversa.id) == renomeada


def test_renomear_rejeita_titulo_vazio(tmp_path):
    _, _, servico = _criar_contexto(tmp_path)
    conversa = servico.criar()

    try:
        servico.renomear(conversa.id, "   ")
    except ValueError as erro:
        assert str(erro) == "Informe um título para a conversa."
    else:
        raise AssertionError("Título vazio deveria ser rejeitado")


def test_exclusao_remove_mensagens_e_seleciona_conversa_restante(tmp_path):
    store, repositorio, servico = _criar_contexto(tmp_path)
    excluida = servico.criar()
    restante = servico.criar()
    store.execute(
        "INSERT INTO app.mensagens VALUES (?, ?, ?, ?, ?)",
        (
            str(uuid4()),
            excluida.id,
            "usuario",
            "Olá",
            datetime.now(timezone.utc).replace(tzinfo=None),
        ),
    )

    selecionada = servico.excluir_e_selecionar(excluida.id)

    assert selecionada.id == restante.id
    assert servico.obter(excluida.id) is None
    assert repositorio.listar_mensagens(excluida.id) == []


def test_exclusao_da_ultima_conversa_cria_outra(tmp_path):
    _, _, servico = _criar_contexto(tmp_path)
    conversa = servico.criar()

    selecionada = servico.excluir_e_selecionar(conversa.id)

    assert selecionada.id != conversa.id
    assert len(servico.listar()) == 1


def test_conexao_cria_primeira_conversa_quando_repositorio_esta_vazio(tmp_path):
    _, _, servico = _criar_contexto(tmp_path)
    estado = {}

    primeira = inicializar_conexao(estado, servico)
    segunda = inicializar_conexao(estado, servico)

    assert primeira == segunda
    assert len(servico.listar()) == 1


def test_nova_conexao_seleciona_conversa_mais_recente_existente(tmp_path):
    store, _, servico = _criar_contexto(tmp_path)
    antiga = servico.criar()
    recente = servico.criar()
    store.execute(
        "UPDATE app.conversas SET atualizada_em = ? WHERE id = ?",
        (datetime(2030, 1, 1), recente.id),
    )
    estado = {}

    selecionada = inicializar_conexao(estado, servico)

    assert selecionada.id == recente.id
    assert estado["conversa_ativa_id"] == recente.id
    assert [conversa.id for conversa in servico.listar()] == [recente.id, antiga.id]


def test_conexao_recupera_selecao_excluida_por_outra_conexao(tmp_path):
    _, repositorio, servico = _criar_contexto(tmp_path)
    estado = {}
    anterior = inicializar_conexao(estado, servico)
    repositorio.excluir(anterior.id)

    atual = inicializar_conexao(estado, servico)

    assert atual.id != anterior.id
    assert estado["conversa_ativa_id"] == atual.id
