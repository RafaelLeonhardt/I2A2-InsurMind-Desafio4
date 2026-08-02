import pytest

from src.agent.dicionario_dados import DICIONARIO_DADOS_NFE, buscar_campos


def test_dicionario_cobre_todos_os_campos_conhecidos():
    assert len(DICIONARIO_DADOS_NFE) == 30
    assert DICIONARIO_DADOS_NFE["CHAVE DE ACESSO"].entidades == "cabeçalho e itens"
    assert DICIONARIO_DADOS_NFE["VALOR TOTAL"].tipo_semantico == "medida monetária"


def test_busca_ignora_acentos_caixa_e_aceita_multiplos_termos():
    encontrados = dict(buscar_campos("data emissao, cfop"))

    assert list(encontrados) == ["DATA EMISSÃO", "CFOP"]


def test_dicionario_publico_nao_pode_ser_alterado():
    with pytest.raises(TypeError):
        DICIONARIO_DADOS_NFE["NOVA COLUNA"] = DICIONARIO_DADOS_NFE["CFOP"]
