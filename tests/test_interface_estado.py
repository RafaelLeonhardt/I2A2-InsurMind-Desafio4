from datetime import datetime

import pytest

from src.importacoes.modelos import EstadoImportacao, Importacao
from src.interface.estado_interface import (
    chave_transitoria,
    composer_habilitado,
    orientacao_estado_vazio,
)


def _importacao(estado: EstadoImportacao) -> Importacao:
    return Importacao(
        "i1", "c1", "dados.csv", "dados.csv", "c1/i1/dados.csv",
        "csv_c1_i1", 10, "hash", 1 if estado == EstadoImportacao.CONCLUIDA else None,
        2 if estado == EstadoImportacao.CONCLUIDA else None, estado,
        "Arquivo inválido." if estado == EstadoImportacao.FALHOU else None,
        datetime(2026, 8, 2), None,
    )


def test_chaves_transitorias_isolam_conversas():
    assert chave_transitoria("figuras", "c1") == "figuras_c1"
    assert chave_transitoria("figuras", "c1") != chave_transitoria("figuras", "c2")


def test_composer_exige_importacao_concluida_e_ausencia_de_consulta():
    concluida = _importacao(EstadoImportacao.CONCLUIDA)

    assert not composer_habilitado([])
    assert not composer_habilitado([_importacao(EstadoImportacao.FALHOU)])
    assert composer_habilitado([concluida])
    assert not composer_habilitado([concluida], consulta_em_andamento=True)


@pytest.mark.parametrize(
    "estado, trecho_titulo",
    [
        (None, "Comece"),
        (EstadoImportacao.PROCESSANDO, "Preparando"),
        (EstadoImportacao.FALHOU, "Corrija"),
        (EstadoImportacao.CONCLUIDA, "primeira pergunta"),
    ],
)
def test_orientacao_vazia_reflete_estado_dos_arquivos(estado, trecho_titulo):
    importacoes = [] if estado is None else [_importacao(estado)]

    titulo, orientacao = orientacao_estado_vazio(importacoes)

    assert trecho_titulo in titulo
    assert "próxima etapa" not in orientacao
