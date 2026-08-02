import pytest
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from src.agent.provedores import ErroConfiguracaoProvedor, construir_modelo
from src.config import Settings
from src.conversas.modelos import ProvedorLLM


def _settings(openai_key="chave", anthropic_key="chave"):
    return Settings(
        openai_api_key=openai_key, openai_model="gpt-teste",
        anthropic_api_key=anthropic_key, anthropic_model="claude-teste",
    )


def test_fabrica_seleciona_integracao_sem_chamar_rede():
    modelo_openai = construir_modelo(ProvedorLLM.OPENAI, _settings())
    assert isinstance(modelo_openai, ChatOpenAI)
    assert modelo_openai.use_responses_api is True
    assert isinstance(construir_modelo(ProvedorLLM.ANTHROPIC, _settings()), ChatAnthropic)


@pytest.mark.parametrize("provedor,settings", [
    (ProvedorLLM.OPENAI, _settings(openai_key=None)),
    (ProvedorLLM.ANTHROPIC, _settings(anthropic_key=None)),
])
def test_fabrica_recusa_provedor_sem_credencial(provedor, settings):
    with pytest.raises(ErroConfiguracaoProvedor):
        construir_modelo(provedor, settings)
