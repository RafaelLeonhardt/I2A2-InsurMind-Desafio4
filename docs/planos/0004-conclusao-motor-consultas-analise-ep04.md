# Plano 0004 — Conclusão do motor de consultas e análise (EP04)

- **Estado:** implementado
- **Data:** 2 de agosto de 2026
- **Épico:** EP04 — Motor de Consultas e Análise
- **Dependência:** plano 0003, implementado

> Implementação concluída em 2 de agosto de 2026. A suíte automatizada cobre a
> disciplina de inspeção por execução, a matriz adversarial de SQL, operações
> analíticas reais, limites, remoção concorrente e os três tipos de gráfico. A
> validação ponta a ponta com provedores reais permanece manual e opt-in, pois
> depende de credenciais e não integra a suíte offline.

## Objetivo

Encerrar o EP04 com evidência de que a aplicação executa consultas analíticas
seguras sobre os dados da conversa ativa, realiza agregações, filtros, cálculos
e junções e prepara resultados limitados para texto, tabelas e gráficos.

Este é um plano incremental. Ele não recria o motor entregue pelo plano 0003;
trata somente as lacunas identificadas na auditoria do código executável.

## Diagnóstico da implementação atual

Já estão implementados:

- catálogo formado apenas por importações concluídas da conversa;
- validação estrutural com `sqlglot`, aceitando uma única consulta de leitura;
- bloqueio de tabelas não autorizadas, esquemas e funções de acesso externo;
- limite de linhas e caracteres devolvidos ao modelo, com aviso de truncamento;
- ferramentas para catálogo, esquema, SQL e gráficos Plotly;
- isolamento entre conversas no serviço de consultas;
- persistência da pergunta antes da execução e da resposta somente no sucesso;
- testes automatizados de SQL permitido e recusado e do isolamento básico.

A suíte atual passa integralmente, mas ainda não comprova todos os critérios do
EP04. Permanecem as seguintes lacunas:

1. a ordem `listar → descrever → consultar` é instruída no prompt, porém não é
   imposta pelas ferramentas nem verificada por teste do fluxo do agente;
2. agregações, filtros, cálculos e junções são aceitos pelo validador, mas faltam
   testes de execução contra o DuckDB e de formatação do resultado;
3. gráficos de barras, linhas e dispersão não possuem cobertura automatizada de
   criação, validação de eixos e isolamento;
4. faltam casos adversariais de SQL aninhado, CTEs, aliases, identificadores com
   variação de caixa e funções de tabela;
5. o limite de tempo citado no plano 0003 não foi implementado nem formalmente
   descartado para a versão atual do protótipo;
6. a documentação marca o plano anterior como não concluído sem separar aquilo
   que já está entregue das pendências de aceite.

## Escopo

### Incluído

- tornar verificável a inspeção de catálogo e esquema antes do SQL;
- ampliar a matriz de segurança do validador;
- testar a execução analítica real e a preparação dos resultados;
- testar os três tipos de gráfico e suas falhas esperadas;
- definir a política de duração de consultas para o protótipo;
- realizar uma verificação manual com perguntas representativas;
- atualizar o estado dos planos e a documentação afetada.

### Não incluído

- escrita ou alteração de dados pelo agente;
- execução de Python ou código arbitrário;
- criação de um segundo agente;
- otimização automática de consultas;
- suporte a fontes externas ou formatos além dos CSVs já importados;
- observabilidade ou controle de recursos próprios de uma solução de produção.

## Decisões de implementação

- A autorização continuará no código; o prompt nunca será a única barreira.
- `DuckDBStore` continuará sendo o único módulo que acessa o DuckDB diretamente.
- As ferramentas continuarão construídas por execução e associadas ao
  `ContextoExecucao` da conversa.
- A figura continuará sendo entregue pela lista lateral `figures`, conforme o
  contrato vigente com o Streamlit.
- Não será criado um grafo manual apenas para demonstrar complexidade. O agente
  ReAct predefinido será preservado enquanto permitir verificar os contratos.
- Se um timeout seguro não for viável com a versão e a conexão atuais do
  DuckDB, a limitação será documentada explicitamente, acompanhada dos controles
  já existentes de linhas, caracteres e passos do agente.

## Etapas de implementação

### 1. Fechar a disciplina de inspeção

- registrar, no escopo de uma execução, se o catálogo já foi listado;
- registrar quais tabelas autorizadas já tiveram o esquema descrito;
- recusar consulta ou gráfico que tente usar uma tabela ainda não descrita;
- devolver uma falha corrigível que indique a próxima ferramenta necessária;
- testar que uma nova pergunta começa com um novo estado de inspeção.

O estado será transitório e local à fábrica de ferramentas. Ele não será salvo
no histórico nem compartilhado entre conversas.

### 2. Ampliar a matriz do validador SQL

- cobrir subconsultas, CTEs múltiplas, aliases e junções;
- cobrir identificadores com variação de caixa sem relaxar a autorização;
- recusar esquemas, catálogos, tabelas internas e fontes externas em qualquer
  nível da árvore;
- recusar instruções múltiplas mesmo quando separadas por comentários;
- confirmar que SQL inválido ou inconclusivo nunca chega ao store;
- manter o limite externo de `limite + 1`, usado para detectar truncamento.

### 3. Testar o motor com dados reais locais

- criar tabelas pequenas e determinísticas em DuckDB durante os testes;
- executar soma, média, contagem, filtro, ordenação, expressão calculada e
  junção entre duas tabelas autorizadas;
- verificar Markdown, resultado vazio, limite de linhas e limite de caracteres;
- simular remoção concorrente da tabela e confirmar a falha pública segura;
- assegurar que tabela de outra conversa não possa ser consultada ou descrita.

### 4. Cobrir a preparação de gráficos

- testar barras, linhas e dispersão com consultas autorizadas;
- confirmar que cada figura é adicionada uma única vez a `figures`;
- recusar tipo desconhecido, eixos inexistentes e resultado vazio;
- aplicar ao gráfico a mesma inspeção, autorização e limitação da consulta
  textual;
- confirmar que uma falha não deixa figura parcial na lista.

### 5. Definir o limite de duração

- verificar a forma suportada pela versão adotada do DuckDB para interrupção ou
  timeout sem corromper a conexão compartilhada;
- implementar um limite configurável somente se houver cancelamento confiável;
- caso contrário, registrar no README a ausência de timeout estrito e o risco
  residual, sem prometer uma proteção inexistente;
- não usar threads abandonadas que continuem consumindo a conexão após a falha
  apresentada à pessoa usuária.

### 6. Verificar o fluxo representativo

Com um conjunto pequeno de cabeçalhos e itens de notas fiscais, verificar:

- total e média por período;
- filtro por fornecedor ou produto;
- cálculo derivado de quantidade e valor unitário;
- junção entre cabeçalho e itens;
- resultado tabular limitado;
- gráfico solicitado explicitamente;
- pergunta ambígua ou sem dados suficientes;
- tentativa de acesso a tabela fora da conversa.

Executar a suíte completa depois dos testes relacionados. Chamadas reais aos
provedores serão manuais ou opt-in e nunca farão parte da suíte padrão.

## Critérios de aceite

- [x] Consulta e gráfico são recusados até que catálogo e esquemas necessários
  tenham sido inspecionados na mesma execução.
- [x] Agregações, filtros, cálculos, ordenações e junções são executados no
  DuckDB e possuem testes de resultado.
- [x] SQL de escrita, múltiplas instruções, fontes externas, esquemas internos e
  tabelas de outra conversa são recusados antes da execução.
- [x] Resultado excedente é limitado e identificado sem ser apresentado como
  completo.
- [x] Barras, linhas e dispersão são criados somente com consultas e eixos
  válidos.
- [x] Falhas de SQL e de gráfico são distinguíveis de resultados analíticos.
- [x] A política de duração está implementada ou sua limitação está registrada
  com clareza no README.
- [x] Perguntas representativas produzem resultados fundamentados nos dados.
- [x] A suíte automatizada passa sem rede e sem credenciais.
- [x] O plano 0003 e o índice refletem o estado final alcançado.

## Resultado esperado

O EP04 poderá ser demonstrado não apenas pela existência das ferramentas, mas
por testes e exemplos que comprovem consultas analíticas corretas, isolamento e
preparação segura dos resultados para o agente.
