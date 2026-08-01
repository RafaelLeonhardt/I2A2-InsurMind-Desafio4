# ADR 0007 — Adotar boas práticas de engenharia na solução

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

O desafio valoriza um protótipo funcional, compreensível e bem estruturado. Para
atingir esse objetivo, não basta que a aplicação produza uma resposta: sua
organização deve permitir que o grupo explique o fluxo, encontre problemas e
evolua cada parte sem alterar desnecessariamente as demais.

As práticas descritas neste registro são recomendadas pelos critérios do desafio
e serão consideradas positivamente durante a avaliação. Elas não exigem uma
arquitetura comercial ou complexa. Devem ser aplicadas sempre que forem
compatíveis com o escopo e proporcionais ao benefício didático e técnico.

## Decisão

A solução adotará as boas práticas a seguir como orientação para implementação,
revisão e documentação. Quando uma prática não for aplicada por uma razão
relevante, a exceção deverá ser consciente e explicável pelo grupo.

### Separar os componentes da aplicação

Interface, agentes, ferramentas e processamento de dados deverão possuir
responsabilidades claramente separadas:

- a **interface** recebe ações da pessoa usuária e apresenta resultados;
- os **agentes** interpretam solicitações e coordenam os próximos passos;
- as **ferramentas** oferecem operações específicas que os agentes podem usar;
- o **processamento de dados** valida, transforma, armazena e consulta os
  arquivos enviados.

Essa separação é lógica e não obriga a criação de serviços independentes. Para o
protótipo, módulos Python com limites claros são suficientes.

### Organizar o projeto em módulos

O código será dividido por responsabilidade e não concentrado em um único
arquivo. Cada módulo deverá ter uma finalidade reconhecível, dependências
necessárias e nomes coerentes com o domínio do projeto.

A divisão deverá permanecer simples: criar módulos sem uma responsabilidade real
também torna a solução mais difícil de navegar.

### Criar prompts claros e objetivos

Os prompts deverão informar ao agente seu objetivo, os dados ou ferramentas
disponíveis, as restrições relevantes e o formato esperado da resposta. Regras
importantes não deverão depender apenas de instruções implícitas.

Prompts serão mantidos em locais identificáveis, documentados e passíveis de
teste. Mudanças relevantes deverão ser avaliadas com perguntas representativas
do desafio.

### Tratar erros de entrada e perguntas inválidas

A aplicação deverá validar entradas antes de processá-las e responder com
mensagens úteis quando não conseguir continuar. Isso inclui, quando aplicável:

- arquivos ausentes, incompatíveis, vazios ou corrompidos;
- estrutura de dados diferente da esperada;
- perguntas vazias, inválidas ou sem relação com os dados;
- falhas de consulta, de ferramenta ou de comunicação com o LLM.

Erros não deverão ser apresentados como respostas corretas nem causar falhas
silenciosas. Detalhes técnicos úteis para diagnóstico poderão ser registrados
separadamente da mensagem simplificada exibida à pessoa usuária.

### Explicar como o agente toma decisões

O relatório deverá descrever o fluxo de decisão do agente: quais informações ele
recebe, como escolhe uma ferramenta, como consulta os dados e como transforma o
resultado em resposta.

Essa explicação se refere à arquitetura e ao comportamento observável do fluxo.
Não é necessário expor raciocínios internos privados do modelo para demonstrar
como a solução foi projetada.

### Manter o código organizado e documentado

Nomes, funções, módulos e comentários deverão ajudar a compreender a intenção do
código. A documentação será atualizada junto com as mudanças correspondentes, e
testes serão usados nos comportamentos relevantes para a entrega.

Formatação e convenções deverão ser consistentes em todo o projeto. Comentários
explicarão decisões ou regras que não sejam evidentes, evitando repetir o código
em linguagem natural.

### Proteger chaves de API e credenciais

Chaves de API, tokens, senhas e outras credenciais não deverão ser gravados no
código-fonte, em documentos, testes, exemplos, registros de execução ou arquivos
versionados.

Esses valores deverão ser fornecidos por variáveis de ambiente ou mecanismo de
segredos equivalente. O projeto poderá incluir um arquivo de exemplo contendo
somente nomes de variáveis e valores fictícios. Arquivos locais com valores reais
deverão ser ignorados pelo controle de versão.

Embora o conjunto de práticas seja recomendado, a proteção de credenciais será
tratada como um cuidado essencial de segurança.

## Aplicação durante o desenvolvimento

Revisões deverão considerar, de forma proporcional à alteração:

- [ ] as responsabilidades de interface, agentes, ferramentas e dados continuam
  claras;
- [ ] o código está no módulo adequado;
- [ ] prompts novos ou alterados são claros e podem ser avaliados;
- [ ] entradas inválidas e falhas esperadas recebem tratamento apropriado;
- [ ] o comportamento do agente está refletido na documentação;
- [ ] código e documentação permanecem organizados e coerentes;
- [ ] nenhuma credencial ou informação sensível foi incluída na alteração.

Essa lista orienta a revisão, mas não exige documentação adicional para mudanças
pequenas e evidentes.

## Alternativas consideradas

- Concentrar a solução em um único arquivo para acelerar o protótipo. A opção
  reduz o esforço inicial, mas dificulta testes, explicação e manutenção conforme
  o projeto cresce.
- Aplicar padrões de arquitetura voltados a sistemas comerciais completos. Essa
  opção adicionaria complexidade incompatível com o objetivo didático.
- Avaliar as práticas somente antes da entrega. Isso permitiria que problemas de
  estrutura e segurança fossem descobertos tarde demais.

As alternativas foram rejeitadas em favor de uma organização modular simples,
aplicada continuamente e adequada ao tamanho do desafio.

## Consequências

### Benefícios

- A arquitetura e o fluxo do agente ficam mais fáceis de explicar e testar.
- Problemas podem ser isolados com maior facilidade.
- A experiência de uso melhora diante de entradas inválidas ou falhas.
- O risco de exposição acidental de credenciais é reduzido.
- A solução mantém seu valor didático sem exigir complexidade de produção.

### Custos e cuidados

- Separar componentes e manter documentação exige disciplina e tempo adicional.
- Prompts e tratamentos de erro precisarão evoluir junto com os casos de uso.
- Modularização excessiva pode prejudicar a leitura; a separação deve seguir
  responsabilidades reais.
- Arquivos ignorados pelo controle de versão não apagam segredos já publicados;
  uma credencial exposta deverá ser revogada e substituída.

## Relações

- Aplica o padrão didático estabelecido pelo
  [ADR 0002](0002-documentar-artefatos-de-forma-didatica.md).
- Organiza os componentes adotados no
  [ADR 0003](0003-adotar-langchain-e-langgraph.md).
- Protege as credenciais necessárias às integrações definidas no
  [ADR 0005](0005-adotar-claude-com-openai-como-alternativa.md).
- Apoia diretamente os critérios de avaliação registrados no
  [ADR 0006](0006-orientar-implementacao-pelos-criterios-do-desafio.md).
