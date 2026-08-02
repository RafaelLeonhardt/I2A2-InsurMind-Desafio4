# Desafio 4 — Consulta Inteligente de Arquivos CSV

Aplicação conversacional para analisar notas fiscais e outros dados tabulares em
CSV. Ela mantém múltiplas conversas, importa arquivos isolados por conversa e
responde perguntas em linguagem natural com cálculos executados no DuckDB por
um agente LangGraph.

As conversas e seus arquivos são públicos e globais: todas as pessoas conectadas
enxergam, alteram e podem excluir o mesmo conteúdo. Não use dados sensíveis.

## Stack

- Python
- Streamlit (interface)
- Pandas / DuckDB / Parquet (dados)
- LangGraph + LangChain (agente e tools)
- OpenAI Responses API (LLM principal)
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

Com ao menos uma importação concluída, o composer aceita perguntas sobre os dados.
O agente recebe o histórico recente, descobre e descreve o esquema e executa
somente consultas `SELECT` nas tabelas da conversa ativa. Escrita, múltiplas
instruções, esquemas internos, tabelas de outra conversa e funções de acesso a
fontes externas são recusados antes do DuckDB. Resultados extensos são limitados
explicitamente e devem ser agregados em SQL.

Cada pergunta inicia um novo estado transitório de inspeção: antes de consultar
ou gerar um gráfico, o agente precisa listar o catálogo e descrever todas as
tabelas referenciadas. A versão atual não aplica um timeout estrito às consultas:
a conexão DuckDB é compartilhada e a versão adotada não oferece cancelamento
confiável por consulta sem risco de deixar trabalho concorrente na mesma conexão.
O risco residual é reduzido pelos limites de linhas, caracteres e etapas do
agente, mas consultas de leitura computacionalmente caras ainda podem demorar.

Para diagnosticar a execução do agente no console do backend, defina
`LOG_LEVEL=DEBUG` no `.env` e reinicie o Streamlit. Os logs mostram conversa,
provedor, construção do agente, ferramentas acionadas, SQL validado, duração,
quantidade de linhas e stack traces de falhas. Credenciais não são registradas.

O seletor junto ao composer persiste `OpenAI` ou `Anthropic Claude` por conversa.
Cada opção só fica disponível quando sua chave e seu modelo estão definidos no
`.env`; modelos não são expostos nem editáveis na interface. Os limites opcionais
estão documentados em `.env.example`: histórico, pergunta, linhas, caracteres do
resultado e passos do agente. A suíte automatizada não usa a rede.

Perguntas são persistidas antes da execução. Uma falha do modelo não cria uma
resposta falsa do assistente. Texto e tabelas Markdown permanecem no histórico;
figuras Plotly aparecem na resposta recém-executada, mas não são reconstruídas
depois que a sessão ou o processo reinicia.

Durante o processamento, uma mensagem temporária do assistente apresenta as
etapas reais da execução: validação da entrada, preparação do contexto, chamadas
ao provedor, inspeção dos dados, validação e execução de consultas e persistência
da resposta. Esse acompanhamento não expõe SQL, credenciais nem raciocínio interno
do modelo e não é persistido no histórico.

Os originais ficam em `data/raw/<conversa>/<importacao>/arquivo.csv`; as cópias
Parquet ficam em `data/processed/<conversa>/`. Esses diretórios e o banco local
são dados de execução ignorados pelo Git. O esquema interno evolui por migrations
versionadas em `src/data/migrations/`. O fluxo ZIP legado permanece apenas para
compatibilidade e testes; a interface usa importações CSV catalogadas por conversa.

## Testes

```bash
pytest
```

## Documentação de arquitetura

A [visão arquitetural](docs/arquitetura.md) explica componentes, sequência da
consulta, ciclo ReAct, integrações, controles determinísticos e limitações. As
escolhas e justificativas duráveis estão nas
[Decisões de Arquitetura (ADRs)](docs/adr/README.md), e o
[roteiro de demonstração](docs/roteiro-demonstracao.md) reúne o caminho de
apresentação e a matriz de verificação manual.
