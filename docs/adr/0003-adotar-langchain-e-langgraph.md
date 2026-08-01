# ADR 0003 — Adotar LangChain e LangGraph para a solução com agentes

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

A solução precisa coordenar agentes de inteligência artificial, ferramentas e
etapas de processamento de maneira compreensível e controlável. Foram
consideradas as opções AutoGen, Pydantic AI, LangFlow, LlamaIndex, CrewAI, n8n,
LangChain e LangGraph.

Além da adequação técnica, foi considerada a relevância atual dessas ferramentas
no mercado. Para este projeto, isso representa disponibilidade de documentação,
comunidade, exemplos, integrações e conhecimento útil para aprendizagem e uso
profissional. Essa relevância é um critério sujeito a mudanças e deverá ser
reavaliada se as necessidades do projeto evoluírem.

## Decisão

Serão utilizados LangChain e LangGraph:

- **LangChain** fornecerá abstrações e integrações para modelos de linguagem,
  mensagens e ferramentas que os agentes podem acionar;
- **LangGraph** organizará o fluxo do agente como um grafo, no qual cada nó
  representa uma etapa e as ligações determinam os próximos passos.

A combinação foi escolhida por atender à necessidade de integração com modelos
e ferramentas e, ao mesmo tempo, permitir que o fluxo, o estado e as decisões
do agente sejam representados explicitamente. Também foi considerada a sua
relevância no ecossistema atual de aplicações com modelos de linguagem.

## Alternativas consideradas

- **AutoGen:** oferece conversas e colaboração entre múltiplos agentes.
- **Pydantic AI:** enfatiza tipagem, validação de dados e integração idiomática
  com Python.
- **LangFlow:** permite compor visualmente aplicações baseadas em componentes.
- **LlamaIndex:** tem forte foco em ingestão, indexação e consulta de dados para
  aplicações com modelos de linguagem.
- **CrewAI:** organiza agentes em equipes, papéis e tarefas.
- **n8n:** fornece automação visual de fluxos e integração com diversos serviços.

Essas ferramentas continuam válidas para outros contextos. Não foram escolhidas
porque, para o escopo atual, LangChain e LangGraph oferecem em conjunto o melhor
alinhamento entre integrações, controle explícito do fluxo, material disponível
para aprendizagem e relevância profissional percebida.

## Consequências

### Benefícios

- O fluxo do agente pode ser inspecionado como uma sequência de estados e
  transições, facilitando explicação, teste e manutenção.
- As integrações do LangChain reduzem o trabalho necessário para conectar
  modelos de linguagem e ferramentas.
- O conhecimento adquirido é aplicável a um ecossistema amplamente utilizado em
  projetos de agentes.

### Custos e cuidados

- O projeto fica dependente das APIs e da evolução de dois frameworks.
- A equipe precisará aprender conceitos específicos, como estado, nós, arestas e
  ferramentas de agente.
- Atualizações de versão deverão ser avaliadas e testadas antes da adoção.
- Abstrações dos frameworks não devem esconder regras importantes do negócio;
  essas regras precisam permanecer explícitas e documentadas.

## Relações

- A implementação utiliza a linguagem definida pelo
  [ADR 0004](0004-adotar-python.md).
- Os fluxos e componentes devem seguir o padrão didático do
  [ADR 0002](0002-documentar-artefatos-de-forma-didatica.md).
