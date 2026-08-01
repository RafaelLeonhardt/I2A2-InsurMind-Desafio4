# ADR 0002 — Documentar os artefatos de forma didática e acessível

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

O projeto poderá ser lido por pessoas sem experiência em desenvolvimento de
software. Apenas entregar código funcional não explica o papel de cada parte,
as relações entre os componentes nem os motivos das escolhas realizadas.

Neste registro, **artefato** significa qualquer item produzido para o projeto,
como código-fonte, configuração, fluxo de agentes, teste, modelo de dados ou
documento.

## Decisão

Todo artefato criado será acompanhado de documentação proporcional à sua
complexidade. O conteúdo deverá explicar, em linguagem direta:

- qual problema o artefato resolve;
- como ele participa da solução;
- quais dados recebe e quais resultados produz;
- como utilizá-lo ou executá-lo, quando aplicável;
- quais limitações, riscos ou conceitos técnicos são importantes.

Comentários no código serão usados para esclarecer decisões e comportamentos
que não sejam evidentes, sem repetir literalmente o que uma instrução já diz.
Documentos de visão geral devem conectar os componentes para que uma pessoa não
técnica consiga formar um entendimento mínimo antes de ler o código-fonte.

## Alternativas consideradas

- Documentar somente as APIs públicas e os comandos de execução.
- Produzir documentação apenas ao final do projeto.
- Considerar o próprio código como documentação suficiente.

Essas alternativas foram rejeitadas porque favorecem a perda de contexto,
dificultam a aprendizagem e tornam a manutenção dependente de conhecimento não
registrado.

## Consequências

### Benefícios

- Pessoas não técnicas conseguem compreender a finalidade geral da solução.
- Novas pessoas encontram menos barreiras para contribuir com o projeto.
- Decisões e limitações permanecem disponíveis mesmo quando a equipe muda.
- A escrita da documentação ajuda a identificar responsabilidades pouco claras.

### Custos e cuidados

- Criar e revisar artefatos exigirá tempo adicional de documentação.
- A documentação deverá ser atualizada na mesma alteração que modificar o
  comportamento correspondente.
- O nível de detalhe deverá ser equilibrado: conceitos essenciais serão
  explicados, evitando textos extensos que rapidamente fiquem desatualizados.

## Relações

- Segue a convenção de idioma estabelecida pelo
  [ADR 0001](0001-adotar-portugues-brasileiro.md).
