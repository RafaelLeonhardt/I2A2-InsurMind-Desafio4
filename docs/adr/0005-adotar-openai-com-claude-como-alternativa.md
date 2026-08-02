# ADR 0005 — Adotar OpenAI como LLM principal e Claude como alternativa

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

A solução utiliza modelos de linguagem de grande porte, também conhecidos pela
sigla LLM (do inglês *Large Language Model*), para interpretar solicitações,
selecionar ferramentas e produzir respostas. Para isso, é necessário definir
qual provedor será usado normalmente e como o sistema continuará operando quando
for conveniente utilizar outro provedor.

Concentrar toda a implementação em uma API específica pode dificultar testes,
comparações, controle de custos e substituições futuras. Por outro lado, tentar
tratar muitos provedores como igualmente prioritários desde o início aumenta a
complexidade sem garantir benefício para o escopo atual.

## Decisão

Os modelos fornecidos pela OpenAI serão a opção principal para as integrações
com LLM. Os modelos Claude, fornecidos pela Anthropic, serão mantidos como opção
secundária.

O provedor e o modelo deverão ser selecionáveis por configuração, sem exigir
alterações nas regras de negócio ou no fluxo principal do agente. A integração
será feita por meio das abstrações do LangChain e do LangGraph sempre que elas
atenderem à necessidade, mantendo detalhes específicos de cada provedor em uma
camada própria.

O uso da alternativa poderá ocorrer em situações como:

- indisponibilidade ou limitação temporária da OpenAI;
- comparação de qualidade, latência ou custo;
- necessidade de um recurso disponível somente nos modelos Claude;
- testes de compatibilidade e prevenção de dependência excessiva de um único
  fornecedor.

A troca de provedor não implica que respostas serão idênticas. Prompts,
ferramentas e formatos de saída deverão ser testados nos dois provedores antes
de uma mudança em ambiente de uso real.

## Alternativas consideradas

- Utilizar apenas modelos da OpenAI, simplificando a configuração, mas criando
  maior dependência de um único fornecedor.
- Adotar Claude como provedor principal, mantendo a OpenAI como alternativa.
- Escolher dinamicamente entre vários provedores em cada solicitação, o que
  adicionaria regras de roteamento, observabilidade e custos operacionais que
  não são necessários neste momento.
- Hospedar um modelo aberto na própria infraestrutura, o que daria maior
  controle, mas exigiria capacidade adicional de operação, avaliação e
  processamento.

## Consequências

### Benefícios

- Existe uma escolha padrão clara para desenvolvimento, testes e operação.
- A alternativa reduz o risco de interrupção ou bloqueio por dependência de um
  único fornecedor.
- É possível comparar resultados e custos sem reescrever as regras de negócio.
- A implementação atual do agente com OpenAI permanece alinhada à arquitetura.
- A separação da integração facilita futuras mudanças de modelo ou provedor.

### Custos e cuidados

- O projeto precisará gerenciar credenciais, configurações e dependências para
  dois provedores.
- Testes relevantes deverão considerar diferenças de comportamento entre os
  modelos, principalmente no uso de ferramentas e na geração de saídas
  estruturadas.
- Custos, limites de uso, políticas de tratamento de dados e modelos disponíveis
  podem mudar e deverão ser avaliados periodicamente.
- A alternativa deverá ser exercitada regularmente; uma integração que nunca é
  testada pode deixar de funcionar sem que a equipe perceba.
- Informações sensíveis não deverão ser enviadas a nenhum provedor sem a análise
  e os controles de segurança apropriados.

## Relações

- A integração será construída com as ferramentas escolhidas no
  [ADR 0003](0003-adotar-langchain-e-langgraph.md).
- A implementação utilizará a linguagem definida pelo
  [ADR 0004](0004-adotar-python.md).
- Configurações e componentes deverão ser explicados conforme o padrão do
  [ADR 0002](0002-documentar-artefatos-de-forma-didatica.md).
