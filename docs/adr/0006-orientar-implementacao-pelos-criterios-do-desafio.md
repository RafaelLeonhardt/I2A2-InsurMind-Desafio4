# ADR 0006 — Orientar toda implementação pelos critérios de avaliação do desafio

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

Este projeto é uma atividade de aprendizagem avaliada não apenas pelo resultado
final, mas também pela arquitetura, pela documentação e pela compreensão que o
grupo demonstra sobre a solução. Uma implementação pode funcionar tecnicamente
e ainda assim não atender ao propósito do desafio se for difícil de explicar,
usar ou relacionar aos dados carregados.

Também existe o risco de investir esforço em características que não fazem parte
do objetivo, como uma interface sofisticada ou complexidade arquitetural sem
benefício didático. Por isso, os critérios de avaliação e os limites de escopo
precisam orientar as decisões durante todo o desenvolvimento, e não somente na
revisão final.

## Decisão

Toda implementação, alteração e revisão deverá considerar os critérios de
avaliação do desafio. Quando houver escolhas concorrentes, será priorizada a
alternativa que produza um protótipo funcional, bem estruturado, fácil de usar,
claramente documentado e compreendido pelo grupo.

Funcionalidades ou complexidade adicionais somente deverão ser incluídas quando
contribuírem de forma identificável para os critérios abaixo. Essa análise será
proporcional ao tamanho da alteração e poderá ser registrada em documentação,
testes, descrição da mudança ou novo ADR.

## Critérios específicos de avaliação

### Utilização correta de agentes inteligentes

O agente deverá ter uma responsabilidade clara e usar o modelo de linguagem e
suas ferramentas de maneira coerente. O projeto não receberá complexidade
adicional apenas para aparentar uma arquitetura mais avançada.

### Organização da arquitetura da solução

Os componentes deverão possuir responsabilidades compreensíveis, baixo
acoplamento quando possível e relações documentadas. Decisões relevantes serão
registradas como ADRs.

### Clareza da documentação

A documentação deverá permitir que pessoas técnicas e não técnicas entendam o
objetivo, a execução e os principais componentes da solução. Ela deverá evoluir
junto com o código correspondente.

### Qualidade das respostas produzidas

As respostas do agente deverão ser relevantes para a pergunta, baseadas nos
dados carregados e apresentadas de forma clara. Quando os dados não forem
suficientes, o agente deverá comunicar a limitação em vez de inventar uma
resposta.

### Facilidade de utilização da aplicação

O caminho principal — iniciar a aplicação, enviar os arquivos e fazer perguntas
— deverá ser simples, compreensível e acompanhado de orientações e mensagens de
erro úteis.

### Qualidade da integração entre os agentes e os dados

O agente deverá consultar os dados carregados por meio de ferramentas com
responsabilidades explícitas. A integração deverá preservar a relação entre a
pergunta, a consulta realizada e a resposta apresentada, permitindo testes e
investigação de falhas.

## Limites de escopo: o que não é esperado

O objetivo central é o aprendizado. Portanto, não é necessário entregar:

- uma solução comercial pronta para produção;
- uma interface sofisticada;
- uma arquitetura com múltiplos agentes obrigatoriamente;
- respostas perfeitas para todos os cenários.

Esses itens não são proibidos, mas não terão prioridade sobre o funcionamento,
a estrutura, a documentação e o valor didático. Um protótipo funcional e claro
é preferível a uma solução extremamente complexa que o grupo não consiga
explicar ou manter.

## Condições para uma entrega completa

Antes da entrega, o grupo deverá verificar se:

- [ ] o sistema executa corretamente;
- [ ] o envio dos arquivos funciona;
- [ ] o agente responde a perguntas utilizando os dados carregados;
- [ ] o relatório descreve claramente a arquitetura da solução;
- [ ] o código-fonte foi entregue;
- [ ] o grupo consegue explicar e demonstra compreender a arquitetura
  implementada.

Essa lista representa as condições mínimas da entrega. Marcar um item exige uma
evidência compatível, como execução demonstrável, teste, documentação ou
explicação do fluxo pelo grupo.

## Alternativas consideradas

- Consultar os critérios somente ao final do desenvolvimento, o que poderia
  revelar tarde demais lacunas importantes na solução.
- Tratar os critérios apenas como requisitos de documentação, sem influência nas
  decisões técnicas.
- Buscar a maior quantidade possível de funcionalidades, mesmo que isso reduza
  clareza, estabilidade ou compreensão.

Essas alternativas foram rejeitadas porque aumentam o risco de uma solução
complexa, incompleta ou desalinhada com o objetivo educacional do desafio.

## Consequências

### Benefícios

- As prioridades de desenvolvimento ficam alinhadas à forma de avaliação.
- Decisões de escopo podem ser justificadas de maneira objetiva.
- O grupo concentra esforço no funcionamento e na aprendizagem demonstrável.
- A lista de verificação torna a preparação da entrega mais previsível.

### Custos e cuidados

- Alterações relevantes precisarão ser avaliadas também por seu impacto didático
  e documental.
- Será necessário reservar tempo para testes, documentação e preparação da
  explicação da arquitetura.
- A qualidade das respostas possui componente subjetivo; exemplos de perguntas
  e resultados esperados deverão ajudar a tornar a avaliação mais consistente.
- A lista de entrega deverá permanecer atualizada e não substitui testes ou uma
  demonstração real do sistema.

## Relações

- Reforça o padrão de documentação definido pelo
  [ADR 0002](0002-documentar-artefatos-de-forma-didatica.md).
- Orienta a aplicação das escolhas de agentes do
  [ADR 0003](0003-adotar-langchain-e-langgraph.md).
- Orienta a avaliação das integrações de LLM definidas pelo
  [ADR 0005](0005-adotar-claude-com-openai-como-alternativa.md).
