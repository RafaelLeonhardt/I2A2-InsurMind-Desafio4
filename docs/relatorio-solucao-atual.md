# Relatório da solução atual

## 1. Visão geral

O **Segur.AI — Desafio 4** é uma aplicação conversacional para análise de notas
fiscais e de outros dados tabulares. A pessoa usuária envia arquivos CSV,
diretamente ou dentro de um ZIP, e faz perguntas em linguagem natural. A solução
transforma essas perguntas em consultas analíticas, executa os cálculos no
DuckDB e apresenta respostas textuais, tabelas e, quando necessário, gráficos.

A implementação mantém múltiplas conversas persistentes. Cada conversa possui
histórico, provedor de modelo e arquivos próprios, impedindo que o agente consulte
acidentalmente tabelas pertencentes a outro contexto. Trata-se de um protótipo
local e didático; conversas e arquivos são globais para todas as pessoas que
acessam a mesma instância e, portanto, não devem conter dados sensíveis.

## 2. Framework escolhido

O núcleo de inteligência artificial utiliza **LangChain** e **LangGraph**:

- **LangChain** fornece os contratos de mensagens, a integração com os modelos de
  linguagem e a definição das ferramentas acionadas pelo agente;
- **LangGraph** executa o ciclo de raciocínio e ação por meio de
  `create_react_agent`, uma implementação predefinida do padrão ReAct;
- **Streamlit** implementa a interface web conversacional e o envio de arquivos;
- **DuckDB** executa as consultas analíticas e persiste conversas, mensagens,
  catálogo de importações e tabelas processadas;
- **Pandas**, **PyArrow/Parquet** e **Plotly** apoiam, respectivamente, a leitura e
  transformação tabular, a cópia dos dados processados e a visualização.

O LangGraph foi escolhido como framework do agente por integrar modelos e
ferramentas em um fluxo controlável, testável e adequado ao escopo do desafio.
O uso de `create_react_agent` evita a manutenção de um grafo manual: o framework
coordena as alternâncias entre o modelo e as ferramentas, enquanto as regras de
segurança, isolamento e persistência continuam explícitas no código da aplicação.

A OpenAI é o provedor principal de LLM e utiliza a Responses API. O Anthropic
Claude é a alternativa configurável. A seleção é persistida por conversa e não
há troca automática silenciosa entre provedores. Modelos e credenciais são
obtidos de variáveis de ambiente (.env).

As decisões estão registradas nos ADRs sobre
[LangChain e LangGraph](adr/0003-adotar-langchain-e-langgraph.md),
[provedores de LLM](adr/0005-adotar-openai-com-claude-como-alternativa.md),
[Streamlit](adr/0008-adotar-streamlit-com-interface-conversacional.md) e
[DuckDB](adr/0009-adotar-duckdb-para-persistencia-local.md).

## 3. Arquitetura da solução

A aplicação adota uma arquitetura em camadas, organizada por responsabilidade:

```text
app.py
  └── Interface Streamlit (src/interface/)
       ├── Serviço de conversas (src/conversas/)
       ├── Serviço de importações (src/importacoes/)
       └── Serviço de consultas (src/consultas/)
            └── Agente ReAct (src/agent/)
                 ├── fábrica de provedores de LLM
                 ├── prompt de sistema
                 └── ferramentas analíticas
                      ├── dicionário semântico de NF-e
                      ├── validador estrutural de SQL
                      └── DuckDBStore (src/data/)
                           ├── DuckDB
                           ├── arquivos CSV originais
                           └── cópias Parquet
```

### 3.1. Interface e composição

O `app.py` configura o Streamlit, inicializa o banco por migrations e compõe os
serviços. A apresentação e o estado transitório ficam em `src/interface/`. A
interface não escreve SQL e não acessa diretamente o DuckDB.

### 3.2. Casos de uso

- `ServicoConversas` cria, seleciona, renomeia e exclui conversas, além de
  controlar o histórico e o provedor escolhido;
- `ServicoImportacoes` valida CSVs, expande ZIPs em memória, normaliza dados
  fiscais, cria as tabelas e mantém o catálogo de arquivos por conversa;
- `ServicoConsultas` valida a pergunta, monta um retrato imutável do contexto,
  aciona o agente e persiste a resposta válida.

Esses serviços isolam regras de negócio da interface e permitem testes sem
executar o Streamlit.

### 3.3. Dados e persistência

`DuckDBStore` é o único componente que manipula diretamente a conexão DuckDB. A
conexão é compartilhada no processo do Streamlit e protegida por um bloqueio
reentrante. Migrations versionadas mantêm a estrutura interna do banco.

Cada CSV importado com sucesso gera:

1. um original em `data/raw/<conversa>/<importacao>/arquivo.csv`;
2. uma tabela física exclusiva no DuckDB;
3. uma cópia Parquet em `data/processed/<conversa>/`;
4. um registro de catálogo associado à conversa.

Em arquivos de NF-e, a coluna `CHAVE DE ACESSO` é preservada como texto de 44
dígitos. Ela é o identificador da nota no cabeçalho e a referência nos itens. A
importação rejeita chaves inválidas e conflitos, evita estados parciais e cria
índices apropriados quando a coluna está presente.

### 3.4. Segurança e controle determinístico

O modelo escolhe ferramentas e formula consultas, mas não define sozinho os
limites de segurança. O código impõe que:

- somente tabelas da conversa ativa possam ser consultadas;
- o catálogo seja listado e as tabelas utilizadas sejam descritas antes do SQL;
- apenas uma instrução `SELECT`, incluindo CTEs, seja aceita;
- esquemas, catálogos, comandos de escrita e funções que leem fontes externas
  sejam recusados;
- resultados respeitem limites configuráveis de linhas e caracteres;
- o número de etapas do agente e o tamanho do histórico sejam limitados;
- erros internos sejam convertidos em mensagens públicas sem revelar SQL,
  credenciais ou detalhes de infraestrutura.

O SQL é analisado estruturalmente com `sqlglot` antes de ser encapsulado em uma
consulta com limite e enviado ao DuckDB.

## 4. Agente desenvolvido

A solução atual possui **um agente analítico**, e não uma equipe de múltiplos
agentes. Ele segue o padrão **ReAct** (*Reason + Act*): o modelo avalia a pergunta,
seleciona uma ferramenta, observa o resultado e repete o ciclo até produzir a
resposta final. Os serviços de conversas, importações e consultas são componentes
determinísticos da aplicação; eles não são agentes autônomos.

### 4.1. Responsabilidade do agente

O agente interpreta a intenção da pessoa usuária, identifica os arquivos e
campos necessários, cria consultas SQL, solicita gráficos quando úteis e redige
uma resposta fundamentada nos resultados retornados pelas ferramentas. Ele recebe
o histórico recente, o provedor selecionado e uma lista fechada das tabelas
permitidas para a conversa.

O prompt determina que números nunca sejam presumidos. Perguntas de continuação
devem recalcular os resultados; respostas anteriores servem como contexto, não
como fonte numérica. Para análises fiscais, o agente também deve confirmar o
escopo quando necessário, respeitar a granularidade de cabeçalhos e itens e usar
exclusivamente a chave de acesso para relacioná-los.

### 4.2. Ferramentas disponíveis

| Ferramenta | Responsabilidade |
| --- | --- |
| `consultar_dicionario_dados` | Explica significado, granularidade, conversões e cuidados dos campos de NF-e. |
| `listar_dados_disponiveis` | Apresenta o catálogo completo de arquivos e tabelas da conversa ativa. |
| `descrever_tabela` | Retorna nomes e tipos das colunas de uma tabela autorizada. |
| `executar_consulta` | Valida e executa SQL somente leitura e devolve o resultado em Markdown. |
| `gerar_grafico` | Executa uma consulta autorizada e cria um gráfico Plotly de barras, linhas ou dispersão. |

As ferramentas são construídas para cada execução e capturam o contexto da
conversa. Como ferramentas LangChain retornam texto ao modelo, os gráficos são
adicionados como efeito colateral a uma lista pertencente à execução. O agente
devolve essa lista à interface junto com o texto final. O texto é persistido; as
figuras permanecem somente na sessão atual.

## 5. Fluxo de funcionamento da aplicação

### 5.1. Inicialização e seleção da conversa

1. A aplicação abre a conexão local com o DuckDB e aplica migrations pendentes.
2. Os serviços de conversas, importações e consultas são construídos e mantidos
   em cache pelo Streamlit.
3. A interface recupera as conversas persistidas, mantém uma seleção válida e
   cria uma conversa vazia apenas quando nenhuma existe.
4. A pessoa pode criar, selecionar, renomear ou excluir uma conversa e escolher
   OpenAI ou Anthropic Claude entre os provedores configurados.

### 5.2. Importação dos dados

1. A pessoa seleciona um ou mais arquivos `.csv` ou `.zip`.
2. ZIPs são abertos em memória e somente seus membros CSV são encaminhados para
   importação; o contêiner não é persistido nem catalogado.
3. Cada CSV é validado quanto a extensão, tamanho, codificação, delimitador,
   cabeçalho e presença de dados.
4. As regras específicas da chave de acesso são aplicadas quando a coluna existe.
5. Original, tabela DuckDB, Parquet e metadados são gravados de forma compensável:
   se uma etapa falhar, os artefatos parciais são removidos.
6. A interface mostra sucesso, dimensões da tabela ou uma mensagem útil de erro.

### 5.3. Pergunta, análise e resposta

```text
Pergunta em linguagem natural
        │
        ▼
Validação da conversa, do provedor e dos arquivos
        │
        ▼
Persistência da pergunta e montagem do contexto isolado
        │
        ▼
Agente ReAct ──► catálogo ──► esquema ──► dicionário semântico
        ▲                                      │
        └──────── observação do resultado ◄────┤
                                               ▼
                                    validação e execução SQL
                                               │
                                  texto/tabela e gráfico opcional
                                               │
                                               ▼
                               persistência e apresentação da resposta
```

1. `ServicoConsultas` verifica a conversa, o texto, o provedor e a existência de
   pelo menos uma importação concluída.
2. A pergunta é persistida antes da chamada externa. Se o modelo falhar, nenhuma
   resposta artificial do assistente é gravada.
3. O serviço recorta o histórico conforme a configuração e cria um
   `ContextoExecucao` contendo somente as tabelas autorizadas da conversa.
4. O LangGraph monta e executa o agente ReAct com limite de etapas.
5. Antes do SQL, o agente inspeciona o catálogo completo, descreve as tabelas
   relevantes e consulta o dicionário semântico para os campos utilizados.
6. O validador confirma a política de leitura e isolamento; só então o DuckDB
   executa a consulta.
7. O agente pode iterar com novas ferramentas, agregar resultados ou gerar um
   gráfico antes de redigir a resposta final.
8. Uma resposta textual não vazia é persistida e apresentada no histórico. Os
   gráficos da execução atual são renderizados pelo Streamlit.

Durante a execução, a interface apresenta etapas de progresso produzidas pela
aplicação, pelo LangChain, pelo modelo e pelas ferramentas. Essas mensagens não
expõem o raciocínio interno, SQL ou credenciais e não são persistidas.

## 6. Limitações atuais

- Não há autenticação nem isolamento por pessoa usuário; o conteúdo é global na
  instância do servidor.
- A persistência local em DuckDB não foi projetada para implantação distribuída.
- Não existe timeout estrito para consultas; uma leitura computacionalmente cara
  ainda pode demorar, embora haja limites de resultados e etapas.
- Gráficos Plotly não são reconstruídos após o reinício da sessão ou do processo.
- A execução real com OpenAI ou Claude depende de credenciais válidas e pode
  apresentar diferenças de comportamento entre modelos.

## 7. Referências do projeto

- [README](../README.md)
- [Visão detalhada da arquitetura](arquitetura.md)
- [Decisões de arquitetura](adr/README.md)
- [Roteiro de demonstração](roteiro-demonstracao.md)

