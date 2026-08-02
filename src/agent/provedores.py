"""Fábrica única dos modelos de chat habilitados pela aplicação."""
from __future__ import annotations

import logging

from src.config import Settings, get_settings
from src.conversas.modelos import ProvedorLLM

logger = logging.getLogger(__name__)


class ErroConfiguracaoProvedor(RuntimeError):
    """Configuração ausente, comunicável sem revelar credenciais."""


def disponibilidade_provedores(settings: Settings | None = None) -> dict[ProvedorLLM, tuple[bool, str]]:
    config = settings or get_settings()
    return {
        ProvedorLLM.OPENAI: (
            bool(config.openai_api_key and config.openai_model.strip()),
            "Configure OPENAI_API_KEY e OPENAI_MODEL.",
        ),
        ProvedorLLM.ANTHROPIC: (
            bool(config.anthropic_api_key and config.anthropic_model.strip()),
            "Configure ANTHROPIC_API_KEY e ANTHROPIC_MODEL.",
        ),
    }


def construir_modelo(provedor: ProvedorLLM, settings: Settings | None = None):
    config = settings or get_settings()
    disponivel, orientacao = disponibilidade_provedores(config)[provedor]
    if not disponivel:
        logger.warning("Provedor %s sem configuração válida.", provedor.value)
        raise ErroConfiguracaoProvedor(
            f"O provedor {nome_provedor(provedor)} não está configurado. {orientacao}"
        )
    if provedor == ProvedorLLM.OPENAI:
        from langchain_openai import ChatOpenAI
        logger.debug(
            "Construindo ChatOpenAI com modelo=%s api=responses.",
            config.openai_model,
        )
        return ChatOpenAI(
            model=config.openai_model,
            api_key=config.openai_api_key,
            use_responses_api=True,
        )
    from langchain_anthropic import ChatAnthropic
    logger.debug("Construindo ChatAnthropic com modelo=%s.", config.anthropic_model)
    return ChatAnthropic(model=config.anthropic_model, api_key=config.anthropic_api_key)


def nome_provedor(provedor: ProvedorLLM) -> str:
    return "OpenAI" if provedor == ProvedorLLM.OPENAI else "Anthropic Claude"
