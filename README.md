# Desafio 4 — Consulta Inteligente de Arquivos CSV

Protótipo de uma interface conversacional para análise de notas fiscais. A etapa
atual permite criar, selecionar, recuperar e excluir múltiplas conversas e
importar arquivos CSV isolados por conversa, com catálogo persistido em DuckDB.

As conversas e seus arquivos são públicos e globais: todas as pessoas conectadas
enxergam e podem excluir o mesmo conteúdo. Não use dados sensíveis. O envio de
mensagens e a execução do agente permanecem desabilitados.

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

Ao abrir uma nova conexão, a aplicação seleciona a conversa atualizada mais
recentemente e cria uma conversa vazia somente quando nenhuma existe. Use a
barra lateral para iniciar ou alternar conversas. A exclusão solicita confirmação
e remove também histórico, arquivos originais, Parquets e tabelas relacionados.

O seletor aceita vários arquivos `.csv`, codificados em UTF-8 (com ou sem BOM)
ou Windows-1252, separados por vírgula ou ponto e vírgula. Cada arquivo deve ter cabeçalho, ao
menos uma coluna e uma linha de dados. O limite padrão é 1 GB por arquivo e
pode ser alterado com `MAX_CSV_UPLOAD_BYTES` (em bytes). O botão **+** dentro do
composer abre a seleção e a importação começa assim que os arquivos são escolhidos.
Cada item importado aparece acima do composer e pode ser removido pelo botão `×`;
a exclusão também remove sua tabela, o original e a cópia Parquet.

Os originais ficam em `data/raw/<conversa>/<importacao>/arquivo.csv`; as cópias
Parquet ficam em `data/processed/<conversa>/`. Esses diretórios e o banco local
são dados de execução ignorados pelo Git. O esquema interno evolui por migrations
versionadas em `src/data/migrations/`. O fluxo ZIP legado e o código do agente
continuam no projeto, mas não são acionados por essa interface.

## Testes

```bash
pytest
```

## Documentação de arquitetura

As principais escolhas técnicas e suas justificativas estão registradas como
[Decisões de Arquitetura (ADRs)](docs/adr/README.md). Essa documentação explica
o contexto de cada decisão, as alternativas consideradas e suas consequências.
