# Desafio 4 — Consulta Inteligente de Arquivos CSV

Interface para consulta em linguagem natural de dados de notas fiscais
(cabeçalho e itens) carregados via upload de um arquivo ZIP contendo CSVs.
O foco do desafio é a arquitetura de agentes (LangGraph + tools sobre um
data warehouse DuckDB), não a estética da interface.

## Stack

- Python
- Streamlit (interface)
- Pandas / DuckDB / Parquet (dados)
- LangGraph + LangChain (agente e tools)
- OpenAI (LLM)
- Plotly (gráficos)
- python-dotenv (credenciais)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # preencher OPENAI_API_KEY
```

## Rodando

```bash
streamlit run app.py
```

Faça upload de um ZIP contendo os CSVs de notas fiscais (e, opcionalmente,
um CSV de dicionário de dados — cada CSV vira uma tabela no DuckDB) e
converse com o agente sobre os dados.

## Testes

```bash
pytest
```

## Documentação de arquitetura

As principais escolhas técnicas e suas justificativas estão registradas como
[Decisões de Arquitetura (ADRs)](docs/adr/README.md). Essa documentação explica
o contexto de cada decisão, as alternativas consideradas e suas consequências.
