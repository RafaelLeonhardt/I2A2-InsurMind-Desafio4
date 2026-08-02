# Arquitetura da aplicação

Este documento apresenta o caminho executável da pergunta até a resposta. O
projeto usa um único agente ReAct: ele é suficiente para escolher ferramentas
analíticas, enquanto regras de segurança e isolamento continuam determinísticas
no código.

## Componentes e responsabilidades

```text
app.py
  └─ interface/pagina_chat.py              eventos e apresentação
       ├─ conversas/servico_conversas.py   ciclo de vida e histórico
       ├─ importacoes/servico_importacoes.py  expansão de ZIP e catálogo de CSVs
       └─ consultas/servico_consultas.py   caso de uso da pergunta
            └─ agent/graph.py              ciclo ReAct predefinido
                 ├─ agent/provedores.py    OpenAI ou Claude
                 ├─ agent/prompts.py       disciplina analítica
                 └─ agent/tools.py         catálogo, esquema, SQL e gráfico
                      ├─ agent/dicionario_dados.py  semântica de NF-e compartilhada
                      ├─ consultas/validador_sql.py
                      └─ data/store.py     único acesso à conexão DuckDB
```

`app.py` apenas configura o Streamlit e compõe serviços. A interface não contém
SQL. Os serviços aplicam os casos de uso sem renderizar componentes. O agente
recebe um retrato imutável da conversa. Repositórios e `DuckDBStore` concentram
persistência, transações e acesso à conexão.

Essa divisão materializa as decisões dos ADRs
[0003](adr/0003-adotar-langchain-e-langgraph.md),
[0005](adr/0005-adotar-openai-com-claude-como-alternativa.md),
[0008](adr/0008-adotar-streamlit-com-interface-conversacional.md) e
[0009](adr/0009-adotar-duckdb-para-persistencia-local.md).

## Sequência de uma pergunta

```text
pessoa                 interface          serviço          agente/ferramentas       dados
  │ pergunta               │                 │                     │                  │
  ├───────────────────────>│ perguntar()     │                     │                  │
  │                        ├────────────────>│ valida e persiste   │                  │
  │                        │                 │ ContextoExecucao    │                  │
  │                        │                 ├────────────────────>│ lista/descreve   │
  │                        │                 │                     ├─────────────────>│
  │                        │                 │                     │ valida e executa │
  │                        │                 │                     ├─────────────────>│
  │                        │                 │ ResultadoAgente     │<─────────────────┤
  │                        │                 │<────────────────────┤                  │
  │                        │                 │ persiste resposta   │                  │
  │ texto + figura atual   │<────────────────┤                     │                  │
  │<───────────────────────┤                 │                     │                  │
```

1. `ServicoConsultas` valida conversa, texto, provedor e existência de uma
   importação concluída. A pergunta é persistida antes da chamada externa.
2. `ContextoExecucao` captura provedor, histórico recortado e exclusivamente as
   `TabelaPermitida` da conversa.
3. `create_react_agent` monta o grafo ReAct predefinido do LangGraph. Não existe
   um grafo manual no projeto: os nós e transições de modelo e ferramentas são
   fornecidos pelo framework.
4. O agente lista o catálogo, descreve cada tabela usada e consulta o dicionário
   semântico compartilhado antes do SQL. O dicionário é um objeto Python imutável
   registrado como ferramenta em toda conversa, não uma tabela do catálogo. O
   validador aceita uma única consulta somente leitura, bloqueia fontes externas
   e restringe tabelas e linhas antes de o `DuckDBStore` executar o texto.
5. A resposta não vazia é persistida. Falhas mantêm a pergunta, mas não criam uma
   mensagem falsa do assistente.
6. `ResultadoAgente` transporta texto e figuras. O texto é durável; figuras são
   mantidas apenas na sessão Streamlit e associadas à conversa da execução.

## Controle determinístico e decisão do modelo

O modelo decide qual ferramenta chamar, quais agregações propor e como explicar
o resultado. Ele recebe no prompt a obrigação de inspecionar o esquema e nunca
inventar números. Como prompts não são uma barreira de segurança, o código também
impõe os limites:

- o catálogo é montado pelo serviço e não pode ser ampliado pelo modelo;
- o catálogo se identifica como completo e orienta a não omitir silenciosamente
  arquivos equivalentes de outros períodos;
- o estado da ferramenta exige listagem e descrição antes da consulta;
- `sqlglot` analisa estrutura, tabelas e funções proibidas;
- o store serializa operações com lock e não expõe a conexão;
- limites de histórico, pergunta, resultado, linhas e passos vêm de `Settings`;
- exceções internas são traduzidas para mensagens públicas sem credenciais, SQL
  ou detalhes do provedor.

## Integrações

### LangChain e LangGraph

As mensagens persistidas são convertidas em `HumanMessage` e `AIMessage`. As
funções decoradas como ferramentas seguem contratos textuais do LangChain. O
LangGraph executa o ciclo ReAct com `recursion_limit`; excedê-lo produz uma
orientação segura para reformular a pergunta.

### OpenAI e Anthropic Claude

`agent/provedores.py` é a única fábrica de clientes. OpenAI é o padrão e usa a
Responses API; Claude é a alternativa explícita. A escolha persiste por conversa
e não há fallback silencioso: provedor sem chave ou modelo gera uma orientação de
configuração. Ambos obedecem ao mesmo contrato de modelo de chat e têm testes de
construção sem chamadas de rede.

### DuckDB, CSV e Parquet

A conexão local é compartilhada pelo processo Streamlit e protegida por `RLock`.
Migrations versionam o esquema interno. Cada CSV válido recebe original em
`data/raw/<conversa>/<importacao>/`, tabela física exclusiva, cópia Parquet em
`data/processed/<conversa>/` e metadados no catálogo. Exclusões removem a
associação correta e evitam nomes fornecidos livremente pelo usuário.

Quando existe `CHAVE DE ACESSO`, a leitura preserva seus 44 dígitos como texto.
Nos cabeçalhos ela é única: repetições idênticas são consolidadas e conflitos são
recusados. Nos itens ela se repete como referência à nota. O DuckDB cria índice
único para cabeçalhos e índice comum para itens, e o agente recebe a obrigação de
usar essa coluna no relacionamento entre as duas granularidades.

Quando o upload é um ZIP, `ServicoImportacoes` lê em memória somente seus membros
com extensão `.csv` e encaminha cada um ao mesmo caso de uso do upload direto.
O contêiner ZIP e arquivos de outros formatos não são catalogados nem gravados.
O fluxo ZIP baseado em caminho de `data/ingest.py` permanece legado e não
participa da interface atual.

### Plotly e Streamlit

Ferramentas LangChain devolvem texto ao modelo; por isso `gerar_grafico` acrescenta
a figura a uma lista lateral pertencente à execução. A interface recebe essa
lista no `ResultadoAgente`, mostra-a após a resposta atual e a descarta quando
começa uma nova pergunta. A especificação Plotly não é persistida.

## Limitações conscientes

- conversas e arquivos são públicos para todas as conexões do mesmo servidor;
- DuckDB e os arquivos são locais, adequados ao protótipo, não a implantação
  distribuída;
- não há timeout estrito e uma consulta de leitura cara ainda pode demorar;
- figuras não sobrevivem ao reinício da sessão ou processo;
- a validação manual com cada provedor requer credenciais configuradas.

## Evidências e demonstração

Os testes em `tests/` exercitam migrations, importações, isolamento de conversa,
política SQL, ferramentas, provedores, composição do serviço e contrato do grafo.
O roteiro de apresentação e a matriz de verificação manual estão em
[roteiro de demonstração](roteiro-demonstracao.md).
