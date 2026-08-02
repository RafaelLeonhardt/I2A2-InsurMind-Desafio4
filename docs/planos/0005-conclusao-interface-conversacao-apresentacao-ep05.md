# Plano 0005 — Conclusão da interface de conversação e apresentação (EP05)

- **Estado:** implementado; rodada visual manual documentada e pendente
- **Data:** 2 de agosto de 2026
- **Épico:** EP05 — Interface de Conversação e Apresentação
- **Dependências:** planos 0001 e 0002 implementados; base conversacional do
  plano 0003 implementada

## Objetivo

Concluir a experiência em que uma pessoa anexa CSVs, faz perguntas e recebe, na
conversa correta, respostas em texto, tabelas, gráficos ou combinação desses
formatos, com estados e mensagens compreensíveis para pessoas não técnicas.

O plano parte da interface Streamlit já funcional e prioriza coerência,
verificação e clareza. Não propõe reconstrução visual nem um frontend separado.

## Diagnóstico da implementação atual

Já estão disponíveis na interface:

- criação, seleção, renomeação e exclusão de conversas persistentes;
- upload múltiplo de CSVs e apresentação do estado de cada importação;
- exclusão de arquivos com remoção dos dados associados;
- composer habilitado quando há dados concluídos;
- histórico persistido de perguntas e respostas;
- seleção persistente entre OpenAI e Anthropic Claude;
- renderização de Markdown e figuras Plotly da execução recente;
- mensagens públicas para falhas esperadas e indicadores de processamento.

As pendências observadas são:

1. o estado vazio ainda afirma que as perguntas serão habilitadas em uma etapa
   futura, embora o recurso já esteja ativo;
2. o guia `docs/user-interface-design.md` ainda descreve anexos e perguntas como
   controles desabilitados e não representa a interface executável;
3. faltam testes ou uma estratégia verificável para os estados principais da
   interface;
4. figuras são transitórias e não são vinculadas a uma mensagem persistida; a
   limitação está no README, mas precisa ser clara também na experiência;
5. falta uma rodada formal de verificação de tabela, gráfico, combinação dos
   formatos, troca de conversa e telas estreitas.

## Escopo

### Incluído

- corrigir textos e orientações obsoletos;
- alinhar o guia visual ao comportamento atual;
- tornar claro quais arquivos formam o contexto da conversa;
- consolidar a apresentação de texto, tabelas Markdown e gráficos;
- verificar estados vazio, importando, consultando, sucesso e erro;
- impedir apresentação de resultado ou figura na conversa errada;
- acrescentar testes de lógica de apresentação onde ela puder ser isolada do
  Streamlit e roteiro manual para o restante;
- atualizar README e documentação de uso.

### Não incluído

- autenticação ou conversas privadas;
- streaming de tokens;
- edição, regeneração ou ramificação de mensagens;
- persistência histórica de figuras Plotly;
- download ou exportação de respostas;
- substituição do Streamlit ou refinamento visual de nível comercial.

## Experiência-alvo

1. A pessoa seleciona ou cria uma conversa.
2. Sem arquivos válidos, vê orientação para anexar CSVs e não consegue enviar.
3. Os arquivos aparecem com nome, situação, linhas e colunas ou erro corrigível.
4. Com ao menos uma importação concluída, o campo aceita a pergunta.
5. Durante a consulta, a interface mostra atividade e evita envio duplicado.
6. A pergunta aparece no histórico e a resposta bem-sucedida pode combinar
   texto, tabela e gráfico.
7. Em caso de falha, a pergunta permanece, nenhuma resposta falsa é criada e a
   interface informa como tentar novamente.
8. Ao trocar de conversa, histórico, arquivos, provedor e figuras acompanham
   exclusivamente o contexto selecionado.

## Etapas de implementação

### 1. Corrigir conteúdo e estados vazios

- substituir textos que anunciam funcionalidades futuras já entregues;
- diferenciar conversa sem arquivos, com importação falha e pronta para
  perguntas;
- oferecer exemplos curtos de perguntas sobre os dados carregados;
- manter linguagem em português brasileiro e evitar jargão técnico.

### 2. Consolidar a apresentação das respostas

- confirmar que Markdown de tabelas permanece legível e contido na área de
  conversa;
- apresentar gráficos imediatamente após a resposta que os originou na
  execução atual;
- não reapresentar gráfico antigo como se pertencesse a uma nova resposta;
- informar de forma discreta que gráficos não são reconstruídos após reinício;
- preservar o texto explicativo no histórico como registro durável.

Não será criada persistência de figuras neste épico. Caso ela se torne requisito,
deverá haver plano próprio para armazenar uma especificação de visualização e
associá-la à mensagem.

### 3. Reforçar contexto e prevenção de mistura

- manter arquivos e metadados visíveis na conversa ativa;
- associar chaves transitórias de consulta, formulário e figuras ao
  `conversa_id` capturado;
- limpar ou ignorar estado transitório inválido após exclusão de conversa ou
  arquivo;
- testar a troca rápida de conversa antes e depois de uma resposta;
- preservar o provedor selecionado por conversa.

### 4. Cobrir os estados de interface

- extrair apenas decisões simples de apresentação para funções testáveis quando
  isso reduzir dependência do runtime do Streamlit;
- cobrir habilitação do composer conforme importações concluídas;
- cobrir mensagens de erro seguras e ausência de resposta falsa;
- verificar upload parcial, com sucessos e falhas no mesmo lote;
- manter testes de interface proporcionais ao protótipo, sem reproduzir o
  Streamlit em mocks frágeis.

### 5. Atualizar o guia visual e o README

- transformar `docs/user-interface-design.md` em retrato do fluxo vigente;
- documentar composer ativo, seletor de provedor, chips de arquivo, mensagens,
  tabelas e gráficos;
- registrar as limitações de publicidade dos dados e transitoriedade das
  figuras;
- confirmar que comandos e variáveis de ambiente correspondem à aplicação.

### 6. Executar verificação manual

Verificar em tela larga e estreita:

- primeira abertura sem conversas persistidas;
- conversa sem CSV, com CSV válido e com CSV inválido;
- upload múltiplo com sucesso parcial;
- pergunta enviada por Enter e pelo botão;
- resposta em texto, tabela, gráfico e texto com gráfico;
- falha de provedor e falha de consulta;
- troca e exclusão de conversa;
- remoção de arquivo;
- reinicialização da aplicação e recuperação do histórico;
- legibilidade, foco, rótulos, contraste e mensagens para pessoa não técnica.

## Critérios de aceite

- [ ] O estado vazio descreve corretamente as funcionalidades disponíveis.
- [ ] O composer só permite perguntas quando existe importação concluída.
- [ ] Arquivos e estados de importação da conversa ativa estão claros.
- [ ] Respostas em texto e tabela Markdown são legíveis no histórico.
- [ ] Gráficos aparecem na resposta recém-executada e não migram entre
  conversas.
- [ ] A limitação de persistência de gráficos é comunicada sem prometer
  reconstrução inexistente.
- [ ] Estados de carregamento, sucesso, ausência de dados e erro são visíveis.
- [ ] Uma falha não aparece como resposta válida do assistente.
- [ ] Histórico, arquivos, provedor e estado transitório não se misturam entre
  conversas.
- [ ] O caminho principal funciona em tela larga e estreita.
- [ ] O guia visual e o README refletem o comportamento executável.
- [ ] A suíte automatizada permanece verde.

## Resultado esperado

O EP05 ficará demonstrável de ponta a ponta no Streamlit: envio dos dados,
pergunta em linguagem natural e apresentação clara de texto, tabelas e gráficos,
com estados coerentes e sem mistura entre conversas.

## Revisão da execução

Implementado em 2 de agosto de 2026: conteúdo dos estados vazios, decisões de
apresentação isoladas e testadas, chaves transitórias por conversa, invalidação
de figuras ao iniciar nova pergunta, aviso de transitoriedade, atualização do
guia visual e roteiro manual. A aplicação iniciou e respondeu no endpoint de
saúde; a inspeção visual interativa e os cenários com provedor real permanecem
na matriz de `docs/roteiro-demonstracao.md`, pois dependem de navegador e
credenciais do ambiente de aceite.
