# Plano 0006 — Consolidação da arquitetura, framework e integrações (EP06)

- **Estado:** implementado; validação manual dos provedores pendente
- **Data:** 2 de agosto de 2026
- **Épico:** EP06 — Arquitetura, Framework de Agentes e Integrações
- **Dependências:** base implementada pelos planos 0001 a 0003; conclusão
  funcional orientada pelos planos 0004 e 0005

## Objetivo

Consolidar e tornar demonstrável a arquitetura da aplicação: Streamlit na
apresentação, serviços nos casos de uso, LangChain/LangGraph na coordenação do
agente, ferramentas analíticas com contratos explícitos e DuckDB encapsulado na
camada de dados, com OpenAI como provedor principal e Claude como alternativa.

O EP06 não exige adicionar múltiplos agentes. Para o escopo didático, um agente
ReAct com ferramentas bem delimitadas é mais claro e suficiente.

## Diagnóstico da implementação atual

A separação principal já existe:

```text
app.py
  └─ interface/pagina_chat.py
       ├─ conversas/servico_conversas.py
       ├─ importacoes/servico_importacoes.py
       └─ consultas/servico_consultas.py
            └─ agent/graph.py
                 ├─ agent/provedores.py
                 ├─ agent/prompts.py
                 └─ agent/tools.py
                      ├─ consultas/validador_sql.py
                      └─ data/store.py
```

Também já estão implementados:

- agente ReAct criado por `langgraph.prebuilt.create_react_agent`;
- mensagens e ferramentas do LangChain;
- contratos `ContextoExecucao`, `TabelaPermitida` e `ResultadoAgente`;
- fábrica de provedores OpenAI e Anthropic Claude;
- serviços separados para conversas, importações e consultas;
- repositórios e migrations para o estado durável;
- `DuckDBStore` como encapsulamento do acesso ao banco;
- configuração e credenciais centralizadas em `src/config.py`.

As lacunas são principalmente de consolidação e evidência:

1. o README oferece uma visão breve, mas não há um documento único que explique
   componentes, dependências, fluxo do agente e integrações de ponta a ponta;
2. o ADR 0003 descreve nós e transições explícitos, enquanto o código usa o
   agente ReAct predefinido do LangGraph; essa aplicação da decisão precisa ser
   explicada com precisão, sem afirmar que há um grafo manual;
3. faltam testes de contrato do grafo e da composição completa sem chamadas de
   rede;
4. algumas docstrings legadas do store ainda descrevem o fluxo ZIP global e não
   o catálogo atual por conversa;
5. falta uma verificação final de dependências entre camadas e de ausência de
   acessos diretos ao DuckDB, ambiente ou provedores fora dos módulos previstos.

## Escopo

### Incluído

- criar uma visão arquitetural didática e atual;
- documentar o ciclo ReAct e os limites impostos fora do modelo;
- explicar contratos, persistência, isolamento e integrações;
- testar composição, seleção de provedor e propagação de contexto sem rede;
- revisar dependências entre módulos e documentação interna obsoleta;
- registrar divergência arquitetural em nova ADR somente se a implementação
  precisar contrariar uma decisão aceita.

### Não incluído

- decomposição artificial em múltiplos agentes;
- microsserviços, filas ou um servidor de banco separado;
- troca de LangChain/LangGraph por outro framework;
- autenticação, autorização ou isolamento por pessoa;
- telemetria externa, tracing comercial ou infraestrutura de produção;
- mudança do provedor principal definido no ADR 0005.

## Arquitetura-alvo

| Camada | Responsabilidade | Não deve fazer |
| --- | --- | --- |
| `app.py` e `src/interface/` | Compor serviços, receber eventos e apresentar estado | SQL, persistência ou decisão do agente |
| `src/conversas/`, `src/importacoes/`, `src/consultas/` | Executar casos de uso e regras de aplicação | Renderizar Streamlit ou acessar conexão bruta |
| `src/agent/` | Montar contexto do modelo, coordenar ReAct e ferramentas | Escolher tabelas fora do catálogo ou persistir UI |
| `src/consultas/validador_sql.py` | Autorizar estruturalmente SQL somente leitura | Executar consulta ou confiar no prompt |
| `src/data/` | Persistir metadados e dados e controlar transações | Tomar decisões de apresentação ou do agente |
| `src/config.py` | Ler e representar configurações variáveis | Expor segredos ou regras de domínio |

O fluxo principal documentado será:

```text
pergunta no Streamlit
  → ServicoConsultas valida e persiste a pergunta
  → ContextoExecucao captura histórico, provedor e tabelas da conversa
  → LangGraph executa o ciclo ReAct
  → ferramentas listam, descrevem, validam SQL e consultam DuckDB
  → ResultadoAgente separa texto e figuras
  → serviço persiste somente a resposta bem-sucedida
  → Streamlit apresenta histórico e figuras transitórias
```

## Etapas de implementação

### 1. Criar a visão arquitetural

- adicionar documento de arquitetura referenciado pelo README;
- incluir diagrama de componentes e sequência da pergunta;
- explicar por que há um único agente e como ele escolhe ferramentas;
- distinguir controle determinístico em código de instrução probabilística no
  prompt;
- explicar o uso de `create_react_agent` como grafo predefinido do LangGraph;
- relacionar cada escolha às ADRs aceitas.

### 2. Documentar as integrações

- OpenAI e Claude: fábrica, configuração, disponibilidade e ausência de fallback
  silencioso;
- DuckDB: conexão compartilhada, lock, migrations, catálogo e transações;
- CSV/Parquet: origem, tabela física, metadados e exclusão;
- Plotly/Streamlit: transporte lateral das figuras e limitação de persistência;
- LangChain/LangGraph: mensagens, ferramentas, ciclo e limite de passos.

Nenhuma credencial, prompt interno de provedor ou raciocínio privado do modelo
será incluído na documentação.

### 3. Verificar fronteiras dos módulos

- procurar usos diretos de `duckdb`, `os.getenv`, clientes de LLM e componentes
  Streamlit fora das camadas designadas;
- mover somente violações reais, evitando refatoração cosmética;
- atualizar docstrings e comentários legados que contradigam o fluxo por
  conversa;
- confirmar que `app.py` permanece apenas como composição e entrada;
- manter SQL de persistência nos repositórios e SQL do agente atrás do
  validador e do store.

### 4. Adicionar testes de integração arquitetural

- compor os serviços com banco temporário e executor de agente falso;
- comprovar o caminho `pergunta → contexto → resultado → persistência`;
- comprovar que o provedor selecionado chega ao agente correto sem rede;
- testar conversão dos papéis do histórico para mensagens LangChain;
- testar resultado vazio, limite de passos e erro do grafo com mensagens
  públicas seguras;
- confirmar que ferramentas recebem exclusivamente o catálogo capturado;
- evitar testes acoplados a detalhes internos desnecessários do framework.

### 5. Revisar dependências e execução reproduzível

- conferir compatibilidade das versões declaradas no `requirements.txt`;
- documentar setup mínimo e variáveis de ambiente;
- executar a suíte em ambiente limpo quando possível;
- confirmar que a suíte padrão não usa rede nem exige chaves;
- validar manualmente uma consulta com cada provedor configurado.

### 6. Preparar a explicação da entrega

- relacionar cada épico aos módulos e evidências correspondentes;
- preparar um roteiro curto de demonstração do upload à resposta;
- listar limitações conscientes: dados públicos, concorrência local, ausência de
  timeout estrito se aplicável e figuras não persistidas;
- assegurar que README, documento arquitetural, ADRs e código descrevem o mesmo
  comportamento.

## Critérios de aceite

- [ ] Existe uma visão arquitetural referenciada pelo README, com componentes e
  sequência da consulta.
- [ ] O uso do agente ReAct predefinido está descrito sem alegar um grafo manual.
- [ ] Interface, serviços, agente, ferramentas e dados mantêm responsabilidades
  separadas e verificáveis.
- [ ] O acesso ao DuckDB permanece encapsulado em `src/data/store.py`.
- [ ] Configurações e credenciais são lidas somente pela camada de configuração.
- [ ] OpenAI e Claude obedecem ao mesmo contrato e são testados sem rede.
- [ ] O contexto da conversa percorre a integração sem misturar tabelas ou
  histórico.
- [ ] Falhas do framework ou provedor são traduzidas para mensagens seguras.
- [ ] Documentação e docstrings não descrevem o fluxo ZIP legado como caminho
  principal.
- [ ] Nenhuma nova decisão contradiz uma ADR aceita; se contradizer, uma ADR
  complementar ou substituta é criada.
- [ ] A suíte completa passa sem credenciais reais.
- [ ] O grupo dispõe de um roteiro que explica a arquitetura observável de ponta
  a ponta.

## Resultado esperado

O EP06 ficará sustentado pelo código e por documentação coerente: uma aplicação
modular, com um agente LangGraph claramente delimitado, ferramentas seguras,
integrações substituíveis por contrato e persistência DuckDB isolada da
interface.

## Revisão da execução

Implementado em 2 de agosto de 2026: visão arquitetural e sequência ponta a
ponta, explicação precisa do grafo ReAct predefinido, integrações e limites,
revisão automatizada das fronteiras, atualização da documentação do store e
testes offline do contrato do grafo. A suíte e `pip check` passam sem
credenciais. A consulta manual em OpenAI e Claude continua como etapa de aceite,
sem fallback silencioso e sem incluir chaves no repositório.
