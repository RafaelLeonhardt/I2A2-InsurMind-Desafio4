# Plano 0001 — Interface conversacional com múltiplas sessões

- **Estado:** implementado
- **Data:** 1º de agosto de 2026
- **Tecnologia de interface:** Streamlit

## Objetivo

Criar a estrutura visual e a experiência de uso de uma aplicação conversacional
inspirada no padrão de interação do ChatGPT. A aplicação permitirá criar,
selecionar, visualizar e excluir múltiplas sessões de conversa persistidas, sem
exigir autenticação.

Esta etapa prepara visualmente os pontos de entrada para arquivos CSV e
mensagens, mas não implementa o envio, o processamento ou a execução dessas
ações.

## Decisões confirmadas

- A aplicação será totalmente pública e não terá login ou identificação de
  pessoas.
- Todas as pessoas verão e manipularão o mesmo conjunto global de sessões,
  históricos e, futuramente, arquivos.
- Uma nova sessão será criada automaticamente para cada nova conexão do
  navegador com a aplicação.
- As reexecuções internas do Streamlit não criarão novas sessões.
- Criação, seleção, listagem e exclusão de sessões serão operações reais e
  persistidas em DuckDB.
- A interface apresentará somente suporte visual a arquivos CSV.
- Upload, validação e processamento de CSVs não fazem parte desta etapa.
- Envio e execução de mensagens, agentes e modelos de linguagem não fazem parte
  desta etapa.

## Relação com as decisões de arquitetura

O plano segue as decisões registradas em `docs/adr`:

- o texto da interface e os nomes próprios do código serão escritos em português
  brasileiro, conforme o ADR 0001;
- os novos componentes serão documentados de forma didática, conforme o ADR
  0002;
- a implementação permanecerá em Python, conforme o ADR 0004;
- a solução priorizará um protótipo claro e demonstrável, conforme o ADR 0006;
- interface, regras de sessões e persistência terão responsabilidades separadas,
  conforme o ADR 0007;
- a experiência conversacional será implementada com Streamlit, conforme o ADR
  0008;
- sessões e históricos serão persistidos em DuckDB, conforme o ADR 0009.

## Escopo

### Incluído

- página em layout amplo;
- barra lateral esquerda com histórico global de sessões;
- redimensionamento da barra lateral por arraste;
- criação automática de uma sessão por nova conexão;
- botão para criar uma nova sessão;
- seleção da sessão ativa;
- persistência das sessões em DuckDB;
- carregamento do histórico da sessão ativa na área principal;
- confirmação antes da exclusão;
- exclusão completa da sessão e de seus registros relacionados;
- seleção automática de outra sessão após uma exclusão;
- criação de uma sessão vazia quando a última sessão for excluída;
- estados visuais de vazio, carregamento, sucesso e erro;
- controles visuais desabilitados para anexar CSV e enviar mensagens;
- comportamento básico para telas estreitas.

### Não incluído

- upload de qualquer arquivo;
- validação de extensão, conteúdo ou tamanho de CSV;
- armazenamento ou processamento de arquivos;
- ingestão de dados no DuckDB;
- envio de perguntas;
- execução do agente ou de ferramentas;
- chamadas a modelos de linguagem;
- geração de respostas ou gráficos;
- autenticação, autorização ou separação de dados por pessoa;
- proteção contra alterações feitas simultaneamente por visitantes diferentes.

## Experiência de uso

### Primeira conexão

1. O navegador estabelece uma nova conexão com a aplicação.
2. O estado da conexão ainda não possui o marcador de inicialização.
3. A aplicação cria e persiste uma sessão com o título `Nova conversa`.
4. A nova sessão se torna a sessão ativa daquela conexão.
5. A área principal apresenta uma orientação curta e os controles desabilitados.
6. A aplicação grava no estado da conexão que a inicialização já ocorreu.

Uma reexecução causada por clique, redimensionamento ou outro evento do
Streamlit não deverá criar outra sessão. Uma nova aba ou uma nova conexão criará
uma nova sessão, conforme a decisão de produto.

### Criação manual

1. A pessoa seleciona `Nova conversa` na barra lateral.
2. A aplicação persiste uma nova sessão.
3. A sessão criada se torna ativa para aquela conexão.
4. A lista global é atualizada e a área principal exibe o estado vazio.

### Seleção

1. A pessoa seleciona um item do histórico lateral.
2. O identificador da sessão ativa é atualizado no estado da conexão.
3. A aplicação recupera do DuckDB o histórico relacionado ao identificador.
4. A área central é reconstruída somente com o conteúdo da sessão selecionada.

Como as sessões são globais, visitantes diferentes podem selecionar sessões
diferentes ao mesmo tempo, mas todos enxergam a mesma lista persistida.

### Exclusão

1. A pessoa aciona `Excluir conversa` na sessão ativa.
2. Um diálogo informa que a operação afeta todas as pessoas e não pode ser
   desfeita pela interface.
3. O cancelamento fecha o diálogo sem modificar o banco.
4. A confirmação exclui, em uma transação, a sessão e seus registros associados.
5. A interface seleciona a sessão restante mais recentemente atualizada.
6. Se não existir outra sessão, uma nova sessão vazia é criada e selecionada.

Se outro visitante estiver visualizando a sessão excluída, a próxima reexecução
de sua interface deverá detectar a ausência e selecionar uma sessão válida.

## Estrutura visual

```text
┌──────────────────────┬─────────────────────────────────────────────┐
│ Nome da aplicação    │ Título da sessão ativa        Excluir      │
│                      │                                             │
│ + Nova conversa      │                                             │
│                      │       Histórico da conversa                 │
│ Conversas            │       ou orientação inicial                │
│ ┌──────────────────┐ │                                             │
│ │ Sessão ativa     │ │                                             │
│ ├──────────────────┤ │                                             │
│ │ Outra sessão     │ │                                             │
│ └──────────────────┘ │                                             │
│                      ├─────────────────────────────────────────────┤
│                      │ Anexar CSV   Digite uma pergunta... Enviar │
└──────────────────────┴─────────────────────────────────────────────┘
                ↔ borda redimensionável
```

### Barra lateral

A barra lateral nativa do Streamlit será usada porque sua borda direita já pode
ser arrastada para alterar a largura. Ela conterá:

- nome curto da aplicação;
- botão destacado `Nova conversa`;
- indicação de que as sessões são públicas;
- lista global ordenada por atualização mais recente;
- destaque visual da sessão ativa;
- truncamento de títulos longos;
- mensagem apropriada caso a lista não possa ser carregada.

### Área principal

O cabeçalho apresentará o título da sessão e sua edição inline, com ações para
salvar ou cancelar. A exclusão ficará disponível exclusivamente na lista de
conversas da barra lateral. A região de
conteúdo apresentará mensagens persistidas quando existirem ou um estado inicial
com instruções breves quando estiver vazia.

O rodapé terá a composição visual do futuro fluxo conversacional:

- ação `Anexar CSV` desabilitada;
- indicação `Somente arquivos CSV`;
- campo de pergunta desabilitado;
- ação de envio desabilitada;
- texto breve explicando que essas funções serão ativadas em uma etapa futura.

Controles desabilitados são preferíveis a controles que aparentem funcionar e
não realizem a ação esperada.

## Modelo de dados mínimo

### Tabela `conversas`

| Campo | Tipo conceitual | Finalidade |
| --- | --- | --- |
| `id` | UUID ou texto | Identificador estável da sessão |
| `titulo` | texto | Nome exibido no histórico |
| `criada_em` | data e hora | Registro de criação |
| `atualizada_em` | data e hora | Ordenação por atividade recente |

### Tabela `mensagens`

A tabela será criada ou preparada para permitir a exibição de históricos, mesmo
que a criação de novas mensagens fique fora desta etapa.

| Campo | Tipo conceitual | Finalidade |
| --- | --- | --- |
| `id` | UUID ou texto | Identificador estável da mensagem |
| `conversa_id` | UUID ou texto | Associação obrigatória à sessão |
| `papel` | texto | Origem da mensagem |
| `conteudo` | texto | Conteúdo apresentado |
| `criada_em` | data e hora | Ordenação dentro da conversa |

As tabelas internas da aplicação deverão permanecer logicamente separadas das
tabelas que futuramente serão criadas a partir dos CSVs.

## Organização proposta do código

```text
app.py
src/
├── interface/
│   ├── pagina_chat.py
│   ├── barra_lateral.py
│   ├── painel_conversa.py
│   ├── dialogos.py
│   └── estado_interface.py
├── conversas/
│   ├── modelos.py
│   └── servico_conversas.py
└── data/
    ├── store.py
    └── repositorio_conversas.py
```

- `app.py` configurará a página e iniciará a composição da interface;
- `interface` tratará apresentação, eventos e estado transitório da conexão;
- `servico_conversas.py` coordenará criação, seleção válida e exclusão;
- `repositorio_conversas.py` concentrará as consultas e transações do DuckDB;
- os módulos atuais de ingestão e agente não serão acionados nesta etapa.

A estrutura poderá ser reduzida durante a implementação caso algum arquivo não
represente uma responsabilidade real. O objetivo é separação compreensível, não
fragmentação excessiva.

## Estado do Streamlit

O estado da conexão deverá guardar somente informações transitórias, como:

- `conexao_inicializada`;
- `conversa_ativa_id`;
- eventual estado de abertura do diálogo de exclusão.

O histórico e os dados duráveis não deverão existir apenas no
`st.session_state`. O DuckDB será a fonte de verdade compartilhada entre todas as
conexões.

## Etapas de implementação

### 1. Preparar a persistência de conversas

- definir as tabelas internas e seus índices;
- inicializar as estruturas de forma idempotente;
- implementar criação, listagem, busca e exclusão transacional;
- garantir que registros de conversas não se confundam com tabelas importadas;
- definir retorno claro para conversa inexistente.

### 2. Criar o serviço de conversas

- centralizar regras de criação e título inicial;
- ordenar sessões por atividade mais recente;
- determinar a próxima sessão ativa após exclusão;
- criar uma sessão quando nenhuma permanecer;
- manter a interface independente de SQL.

### 3. Implementar o estado por conexão

- detectar a primeira execução de uma nova conexão;
- criar exatamente uma sessão automática por conexão;
- preservar a seleção durante reruns;
- recuperar-se quando outra conexão excluir a sessão ativa.

### 4. Construir a barra lateral

- usar `st.sidebar` para obter redimensionamento nativo;
- adicionar criação manual;
- renderizar a lista global;
- destacar e selecionar a sessão ativa;
- comunicar claramente que o conteúdo é público e compartilhado.

### 5. Construir a área principal

- renderizar cabeçalho, histórico e estado vazio;
- manter a rolagem do conteúdo compreensível;
- incluir os controles desabilitados de CSV e mensagem;
- evitar qualquer chamada aos módulos de ingestão ou agente.

### 6. Implementar a exclusão

- exibir diálogo de confirmação;
- explicar o impacto global da operação;
- executar exclusão transacional;
- selecionar uma sessão válida após a operação;
- tratar exclusão concorrente sem quebrar a página.

### 7. Aplicar acabamento visual e acessibilidade

- usar identidade visual própria, sem copiar marca do ChatGPT;
- manter contraste e foco visível nos controles;
- incluir rótulos claros e textos sem jargões;
- validar títulos extensos e telas estreitas;
- limitar CSS personalizado ao necessário.

### 8. Documentar e verificar

- atualizar o README principal com o novo fluxo;
- explicar a natureza pública e compartilhada dos dados;
- documentar como executar a interface;
- adicionar testes automatizados para regras de conversas;
- realizar verificação manual do layout e do redimensionamento.

## Testes previstos

### Automatizados

- inicialização idempotente das tabelas;
- criação e recuperação de conversa;
- ordenação por atualização mais recente;
- seleção por identificador;
- exclusão de conversa vazia;
- exclusão de conversa com mensagens;
- remoção transacional de registros associados;
- escolha da próxima conversa após exclusão;
- criação automática quando nenhuma conversa permanecer;
- recuperação diante de identificador inexistente.

### Manuais de interface

- nova conexão cria exatamente uma sessão;
- rerun não cria sessões adicionais;
- nova aba cria outra sessão;
- criação manual atualiza e seleciona a nova sessão;
- visitantes enxergam a mesma lista após atualização;
- troca de sessão atualiza o painel central;
- cancelamento do diálogo preserva a sessão;
- confirmação remove a sessão para todos;
- exclusão concorrente apresenta recuperação compreensível;
- barra lateral pode ser redimensionada por arraste;
- controles de CSV e mensagem não executam ações;
- interface continua utilizável em largura reduzida.

## Critérios de aceite

- [x] Uma nova conexão cria e persiste exatamente uma sessão.
- [x] Reruns da mesma conexão não criam novas sessões automaticamente.
- [x] O botão `Nova conversa` cria, persiste e seleciona uma sessão.
- [x] Todas as conexões visualizam a mesma lista global de sessões.
- [x] A sessão ativa aparece destacada na barra lateral.
- [x] A seleção carrega somente o histórico associado à sessão escolhida.
- [x] A barra lateral pode ser redimensionada por arraste.
- [x] A exclusão exige confirmação e comunica seu efeito global.
- [x] A exclusão remove a sessão e os registros associados em uma transação.
- [x] A interface se recupera quando outra conexão exclui a sessão ativa.
- [x] A exclusão da última sessão resulta em uma nova sessão vazia.
- [x] Upload de CSV e envio de mensagens aparecem apenas como controles
  desabilitados.
- [x] Nenhum fluxo de ingestão, agente ou LLM é executado nesta etapa.
- [x] A documentação explica as limitações de privacidade da aplicação pública.

## Riscos e cuidados

### Ausência de privacidade

Todas as sessões e seus conteúdos são globais. Qualquer visitante poderá ver e
excluir informações adicionadas por outra pessoa. A interface deverá informar
isso claramente antes que o upload seja implementado. Dados sensíveis não devem
ser usados nesse ambiente.

### Exclusões concorrentes

Duas pessoas podem tentar selecionar ou excluir a mesma sessão. As operações de
persistência deverão ser transacionais e a interface deverá tratar uma sessão
já removida como uma alteração esperada, não como uma falha fatal.

### Crescimento de sessões vazias

Cada nova conexão cria uma sessão, inclusive visitas que não continuem a
interação. O protótipo poderá acumular sessões vazias. Limpeza automática ou
política de retenção ficará para um plano futuro, pois não foi solicitada nesta
etapa.

### Limitações do DuckDB compartilhado

O DuckDB atende ao protótipo local definido nas ADRs, mas escritas simultâneas e
múltiplas instâncias exigem cuidado. Se a aplicação pública crescer ou for
executada em mais de um processo, a estratégia de persistência deverá ser
reavaliada.

## Resultado esperado

Ao concluir este plano, a aplicação terá uma interface conversacional navegável
e persistente, adequada para validar o fluxo de múltiplas sessões. A estrutura
estará pronta para planos posteriores implementarem upload exclusivo de CSV e
execução de mensagens sem concentrar essas responsabilidades na camada visual.
