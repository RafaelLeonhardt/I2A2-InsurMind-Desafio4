from src.agent.modelos import MensagemProgresso, OrigemProgresso
from src.interface.pagina_chat import _html_etapas


def test_html_etapas_aplica_cor_por_origem_e_escapa_texto():
    html = _html_etapas([
        MensagemProgresso("Aplicação", OrigemProgresso.APLICACAO),
        MensagemProgresso("Ferramenta", OrigemProgresso.FERRAMENTA),
        MensagemProgresso("Modelo", OrigemProgresso.LLM),
        MensagemProgresso("<LangChain>", OrigemProgresso.LANGCHAIN),
    ])

    for origem in OrigemProgresso:
        assert f"etapa-{origem.value}" in html
    for prefixo in ("[App]", "[Tool]", "[LLM]", "[Flow]"):
        assert prefixo in html
    assert "&lt;LangChain&gt;" in html
    assert "<LangChain>" not in html
    assert html.count("concluida") == 3
    assert html.count("atual") == 1
