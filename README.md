# Desafio 4 — Consulta Inteligente de Arquivos CSV

Protótipo de uma interface conversacional para análise de notas fiscais. A etapa
atual permite criar, selecionar, recuperar e excluir múltiplas conversas
persistidas em DuckDB.

As conversas são públicas e globais: todas as pessoas conectadas enxergam e
podem excluir o mesmo conteúdo. Não use dados sensíveis. Upload de CSV, envio de
mensagens e execução do agente aparecem apenas como controles desabilitados e
serão integrados em uma etapa futura.

## Stack

- Python
- Streamlit (interface)
- Pandas / DuckDB / Parquet (dados)
- LangGraph + LangChain (agente e tools)
- OpenAI (LLM principal)
- Anthropic Claude (LLM secundário)
- Plotly (gráficos)
- python-dotenv (credenciais)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # preencher OPENAI_API_KEY; Claude é a alternativa
```

## Rodando

```bash
streamlit run app.py
```

Ao abrir uma nova conexão, a aplicação cria uma conversa vazia. Use a barra
lateral redimensionável para iniciar ou alternar conversas. A exclusão solicita
confirmação, remove também o histórico relacionado e, se necessário, cria uma
nova conversa vazia.

O código de ingestão e do agente permanece no projeto, mas não é acionado pela
interface nesta etapa.

## Testes

```bash
pytest
```

## Documentação de arquitetura

As principais escolhas técnicas e suas justificativas estão registradas como
[Decisões de Arquitetura (ADRs)](docs/adr/README.md). Essa documentação explica
o contexto de cada decisão, as alternativas consideradas e suas consequências.
