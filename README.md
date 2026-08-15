# Desafio 4 — Consulta Inteligente de Arquivos CSV

Aplicação conversacional para analisar notas fiscais e outros dados tabulares em
CSV. Ela mantém múltiplas conversas, importa arquivos isolados por conversa e
responde perguntas em linguagem natural com cálculos executados no DuckDB por
um agente LangGraph.

As conversas e seus arquivos são públicos e globais: todas as pessoas conectadas
enxergam, alteram e podem excluir o mesmo conteúdo. Não use dados sensíveis.

![Demonstração da aplicação](docs/imagens/demo-001-tracking.gif)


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

O seletor aceita arquivos `.csv` e `.zip`. Cada ZIP pode conter um ou mais CSVs;
outros formatos e diretórios internos são ignorados. O ZIP funciona somente como
contêiner: ele não aparece no catálogo e não é armazenado. Cada CSV interno é
processado exatamente como um CSV selecionado diretamente.

Os CSVs podem usar UTF-8 (com ou sem BOM) ou Windows-1252, separados por vírgula
ou ponto e vírgula. Cada arquivo deve ter cabeçalho, ao
menos uma coluna e uma linha de dados. O limite padrão é 1 GB por arquivo e
pode ser alterado com `MAX_CSV_UPLOAD_BYTES` (em bytes). O botão **+** dentro do
composer abre o seletor de arquivos. Cada arquivo aparece na faixa assim que o
navegador inicia o envio; a barra exibida
espelha o progresso informado pelo uploader do Streamlit. Depois do processamento,
o card mostra suas quantidades de linhas e colunas ou a falha de importação.

Em dados de notas fiscais, `CHAVE DE ACESSO` é lida como texto de 44 dígitos para
preservar zeros à esquerda. Ela identifica uma única nota no cabeçalho e vincula
as linhas de itens à nota correspondente. Cabeçalhos duplicados e integralmente
iguais são consolidados; registros diferentes com a mesma chave ou chaves
inválidas fazem a importação falhar sem deixar dados parciais. As tabelas recebem
índices nessa coluna. CSVs sem chave de acesso continuam sendo aceitos como dados
tabulares genéricos.

O botão `×` solicita confirmação dentro do próprio card antes de remover a tabela,
o original e a cópia Parquet. O histórico anterior é preservado, mas a interface
avisa que as próximas respostas passam a usar o novo contexto de arquivos.

Com ao menos uma importação concluída, o composer aceita perguntas sobre os dados.
O agente recebe o histórico recente, descobre e descreve o esquema e executa
somente consultas `SELECT` nas tabelas da conversa ativa. Escrita, múltiplas
instruções, esquemas internos, tabelas de outra conversa e funções de acesso a
fontes externas são recusados antes do DuckDB. Resultados extensos são limitados
explicitamente e devem ser agregados em SQL.

O catálogo apresentado ao agente sempre identifica sua lista como completa.
Quando arquivos equivalentes representam períodos diferentes e a pergunta não
restringe o período, o agente deve considerar todos eles e declarar o escopo, ou
pedir esclarecimento quando não for seguro combinar os dados.
Cabeçalhos e itens de notas fiscais são relacionados exclusivamente por `CHAVE DE
ACESSO`; período, ano e número da nota não são usados como vínculo.

Cada pergunta inicia um novo estado transitório de inspeção: antes de consultar
ou gerar um gráfico, o agente precisa listar o catálogo e descrever todas as
tabelas referenciadas. Um dicionário semântico de NF-e, mantido como objeto Python
imutável, é registrado automaticamente como ferramenta em toda conversa. Antes
do SQL, o agente consulta nele o significado, a granularidade, as conversões e os
cuidados das colunas usadas; o dicionário não precisa ser enviado pelo usuário,
não cria tabela no DuckDB e não aparece no catálogo de arquivos. A versão atual
não aplica um timeout estrito às consultas:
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
versionadas em `src/data/migrations/`. A interface expande ZIPs em memória e
cataloga somente os CSVs internos por conversa. O fluxo ZIP legado baseado em
caminho permanece apenas para compatibilidade e testes.

## Testes

```bash
pytest
```

## Documentação de arquitetura

A visão consolidada solicitada para avaliação está no
[relatório da solução atual](docs/relatorio-solucao-atual.md).

A [visão arquitetural](docs/arquitetura.md) explica componentes, sequência da
consulta, ciclo ReAct, integrações, controles determinísticos e limitações. As
escolhas e justificativas duráveis estão nas
[Decisões de Arquitetura (ADRs)](docs/adr/README.md), e o
[roteiro de demonstração](docs/roteiro-demonstracao.md) reúne o caminho de
apresentação e a matriz de verificação manual.
