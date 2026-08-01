# ADR 0004 — Adotar Python como linguagem de programação

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

O projeto precisa de uma linguagem adequada à construção de agentes de
inteligência artificial, integração com modelos de linguagem e manipulação de
dados. Também é importante que o código seja simples de ler e que existam
bibliotecas, exemplos e uma comunidade capazes de apoiar o desenvolvimento.

Python é uma linguagem de propósito geral conhecida por sua sintaxe concisa. É
usada com frequência em ciência de dados, inteligência artificial e projetos de
agentes, incluindo os ecossistemas de LangChain e LangGraph.

## Decisão

Python será a linguagem principal do projeto. A implementação buscará manter
funções pequenas, nomes claros e tipos documentados quando eles ajudarem a
explicar o contrato de entrada e saída.

Código próprio seguirá a convenção de nomes em português brasileiro estabelecida
no ADR 0001. Nomes exigidos por Python e por bibliotecas externas serão mantidos
em sua forma original.

## Alternativas consideradas

- **TypeScript:** possui tipagem estática e é comum em aplicações web, além de
  contar com bibliotecas para modelos de linguagem.
- **Java:** oferece tipagem estática, ferramentas maduras e ampla adoção em
  sistemas corporativos.
- **Outras linguagens:** poderiam atender partes específicas da solução, mas
  adicionariam custos de integração ou teriam um ecossistema menos direto para
  o escopo de agentes adotado.

Python foi escolhido pela combinação de simplicidade de uso, legibilidade,
adoção frequente em projetos de agentes e compatibilidade direta com as
ferramentas selecionadas.

## Consequências

### Benefícios

- A sintaxe favorece exemplos didáticos e leitura por pessoas iniciantes.
- Há amplo suporte para inteligência artificial, dados, testes e integração com
  serviços externos.
- LangChain e LangGraph possuem suporte nativo e material abundante para Python.
- A prototipação e a evolução incremental da solução tendem a ser rápidas.

### Custos e cuidados

- Erros de tipo podem aparecer somente durante a execução; anotações de tipo e
  testes deverão ser usados nos pontos relevantes.
- Dependências e versões precisam ser controladas para garantir reprodução do
  ambiente.
- Trechos que processam grandes volumes de dados podem exigir bibliotecas
  otimizadas ou estratégias específicas de desempenho.

## Relações

- Segue a convenção de idioma do
  [ADR 0001](0001-adotar-portugues-brasileiro.md).
- Dá suporte às ferramentas escolhidas no
  [ADR 0003](0003-adotar-langchain-e-langgraph.md).
