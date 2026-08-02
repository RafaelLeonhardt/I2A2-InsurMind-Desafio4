# Plano 0003 — Agente inteligente e motor de consultas

- **Estado:** implementado
- **Data:** 2 de agosto de 2026
- **Épicos abrangidos:** EP03 e EP04

> A implementação principal deste plano já está no código. A auditoria de 2 de
> agosto de 2026 confirmou o fluxo conversacional, os provedores, o catálogo por
> conversa, o validador SQL e as ferramentas analíticas. As verificações e os
> endurecimentos que ainda impedem considerar o EP04 encerrado estão registrados
> no [plano 0004](0004-conclusao-motor-consultas-analise-ep04.md).

## Objetivo

Habilitar perguntas em linguagem natural sobre os CSVs da conversa ativa. O
agente deverá compreender a pergunta no contexto do histórico da conversa,
inspecionar somente as tabelas importadas nessa conversa, planejar e executar
consultas seguras no DuckDB e produzir uma resposta fundamentada nos resultados.

O plano também habilita a escolha persistente do provedor de LLM da conversa
entre OpenAI e Anthropic Claude. A interface seguirá como referência o seletor
compacto do Codex no VS Code apenas em sua apresentação visual: será um controle
discreto junto ao composer, com o provedor atual visível e abertura das duas
alternativas sob demanda.

## Linha de base do código atual

O repositório já possui partes experimentais do fluxo, mas elas não estão
integradas à aplicação vigente:

- `src/agent/graph.py` cria um agente ReAct com `create_react_agent`, porém
  `ask()` recebe apenas uma pergunta isolada e usa somente `ChatOpenAI`;
- `src/agent/prompts.py` contém um prompt curto em inglês, sem explicar o
  isolamento por conversa, o histórico persistido ou limites operacionais;
- `src/agent/tools.py` oferece descoberta de tabelas, descrição, SQL e gráficos,
  mas recebe o `DuckDBStore` inteiro e não restringe o acesso às importações da
  conversa ativa;
- `DuckDBStore.query()` aceita SQL arbitrário e `list_tables()` não representa o
  catálogo autorizado de uma conversa;
- a tabela `app.mensagens` e sua leitura já existem, mas não há operação de
  persistência para novas mensagens nem atualização da conversa após uma troca;
- os CSVs concluídos já possuem uma tabela física exclusiva e associação com a
  conversa em `app.importacoes`;
- o campo de pergunta e o botão de envio permanecem desabilitados na interface;
- `.env.example` já documenta OpenAI e Anthropic, mas `src/config.py` e as
  dependências só implementam OpenAI;
- a lista lateral e os conteúdos são públicos e globais, conforme as decisões
  vigentes do produto.

Assim, o protótipo legado do agente deverá ser evoluído, e não apenas ativado. A
ativação direta permitiria que uma pergunta acessasse tabelas pertencentes a
outras conversas e produziria um histórico incompleto.

## Decisões confirmadas

- Este plano reúne o agente do EP03 e o motor de consultas e análise do EP04.
- O agente usará o histórico persistido da conversa ativa para compreender
  perguntas de continuação.
- Apenas mensagens de usuário e assistente serão enviadas ao LLM; chamadas e
  resultados internos de ferramentas não serão persistidos no histórico.
- Somente importações no estado `concluida` e associadas à conversa ativa estarão
  disponíveis para descoberta, descrição, SQL e gráficos.
- Nomes físicos de tabela serão obtidos do catálogo `app.importacoes`; o agente
  não presumirá nomes derivados dos arquivos.
- O agente continuará usando LangChain e LangGraph, conforme o ADR 0003.
- OpenAI será o provedor padrão e Claude será a alternativa selecionável,
  conforme o ADR 0005.
- A escolha de provedor será persistida por conversa. Como as conversas são
  públicas, a alteração será observada por qualquer pessoa que abrir a mesma
  conversa.
- O seletor permitirá escolher exclusivamente entre os provedores `OpenAI` e
  `Anthropic Claude`.
- O modelo não será selecionável nem editável pela interface. Ele continuará
  definido exclusivamente por `OPENAI_MODEL` ou `ANTHROPIC_MODEL` no `.env`, de
  acordo com o provedor escolhido.
- Uma opção sem credencial e modelo válidos aparecerá indisponível com uma
  explicação, sem revelar o valor ou qualquer parte da credencial.
- Respostas numéricas deverão ser calculadas por ferramenta. O modelo não poderá
  apresentar estimativas inventadas como resultados dos dados.
- Consultas geradas pelo agente serão somente leitura, limitadas a uma única
  instrução e às tabelas autorizadas da conversa.
- Resultados textuais, tabelas e figuras serão devolvidos por um contrato de
  aplicação explícito. A figura continuará sendo transportada fora do texto da
  ferramenta, preservando o padrão atual de `figures`.
- A interface salvará a pergunta antes de iniciar o agente e salvará a resposta
  somente após uma execução bem-sucedida. Falhas esperadas serão comunicadas
  como estado de erro, nunca como resposta válida do assistente.
- A conversa será marcada como atualizada quando uma pergunta for registrada,
  uma resposta for concluída ou seu provedor for alterado.

## Relação com as decisões de arquitetura

O plano aplica as ADRs aceitas sem introduzir uma decisão incompatível:

- novos nomes, mensagens e documentação serão escritos em português brasileiro,
  conforme o ADR 0001;
- o fluxo, as ferramentas e suas limitações serão explicados de forma didática,
  conforme o ADR 0002;
- LangChain coordenará mensagens, modelos e ferramentas, e LangGraph manterá o
  ciclo ReAct observável, conforme o ADR 0003;
- a implementação permanecerá em Python, conforme o ADR 0004;
- OpenAI será o padrão e Claude a alternativa configurável, conforme o ADR 0005;
- a solução priorizará um agente demonstrável, fundamentado e compreensível,
  conforme o ADR 0006;
- interface, conversas, agente e persistência permanecerão separados, conforme
  o ADR 0007;
- a conversa continuará sendo apresentada no Streamlit, conforme o ADR 0008;
- mensagens, seleção de provedor e catálogo continuarão persistidos no DuckDB,
  conforme o ADR 0009.

## Escopo

### Incluído

- envio de perguntas na conversa ativa;
- persistência das perguntas e respostas;
- uso do histórico da conversa para perguntas contextuais;
- seleção persistente do provedor por conversa;
- integração com OpenAI e Anthropic Claude por uma fábrica única de modelos;
- descoberta das importações concluídas da conversa;
- descrição do esquema de uma tabela autorizada;
- execução de SQL analítico somente leitura;
- agregações, filtros, ordenações, junções e cálculos suportados pelo DuckDB;
- geração de gráficos de barras, linhas e dispersão a partir de consultas;
- respostas em texto, tabela Markdown e/ou figuras Plotly;
- estados de interface vazio, enviando, consultando, sucesso e erro;
- limites de iterações, tempo e volume de resultado;
- mensagens seguras para ausência de dados, configuração inválida, SQL recusado,
  falha do provedor e resposta não fundamentada;
- migrations, testes automatizados, verificações manuais e atualização do README.

### Não incluído

- autenticação, autorização ou conversas privadas;
- execução simultânea de várias perguntas na mesma conexão;
- edição ou exclusão individual de mensagens;
- regeneração de resposta ou ramificação de conversa;
- streaming de tokens;
- upload de formatos adicionais;
- alteração manual de tipos ou relacionamentos dos dados;
- escrita, atualização ou exclusão de dados por SQL gerado pelo LLM;
- execução de Python, shell ou código arbitrário pelo agente;
- seleção livre de qualquer identificador de modelo;
- roteamento automático entre provedores por custo ou qualidade;
- persistência de raciocínio interno, prompts completos ou credenciais;
- observabilidade externa, telemetria ou avaliação contínua de produção;
- exportação ou download de respostas e gráficos.

## Experiência de uso

### Seleção do provedor

O seletor ficará visualmente integrado ao composer da conversa ativa. Em estado
fechado mostrará somente o provedor atual, `OpenAI` ou `Anthropic Claude`,
acompanhado de um indicador de abertura. O controle deverá ser compacto, com
borda arredondada e sem competir com o campo de pergunta, seguindo a referência
visual do seletor do Codex no VS Code sem copiar marca ou ícones proprietários.
O nome do modelo não será apresentado como uma opção desse controle.

Ao abrir o seletor:

1. a pessoa vê somente OpenAI e Anthropic Claude e identifica a opção atual;
2. não existe lista, campo ou ação para escolher um modelo;
3. uma opção não configurada fica desabilitada e explica qual variável de
   ambiente precisa ser preenchida;
4. a confirmação persiste o provedor na conversa ativa e atualiza sua data;
5. perguntas futuras usam a nova opção; uma execução já iniciada conserva o
   provedor capturado no começo.

Uma troca feita em outra conexão será refletida no próximo rerun. O seletor não
armazenará a chave no `st.session_state` nem permitirá exibi-la.

### Envio de pergunta

1. A pessoa seleciona uma conversa com pelo menos uma importação concluída.
2. Digita uma pergunta e confirma pelo botão, Enter ou formulário do composer.
3. A interface captura `conversa_id`, provedor e texto antes da execução.
4. O serviço valida conversa, pergunta, configuração e disponibilidade de dados.
5. A mensagem do usuário é persistida e passa a integrar o histórico.
6. O serviço constrói o contexto com as mensagens anteriores e as tabelas
   autorizadas da conversa.
7. O agente inspeciona o catálogo e os esquemas necessários antes de consultar.
8. O motor valida e executa o SQL, limitando o resultado entregue ao modelo.
9. O agente redige uma resposta no idioma da pergunta e explicita quando os
   dados não permitem concluir algo.
10. A resposta é persistida e a interface renderiza texto e eventuais figuras.

O campo ficará temporariamente indisponível durante a execução para evitar envio
duplicado na mesma conexão. O texto digitado deverá ser limpo somente depois que
a pergunta tiver sido aceita para persistência.

### Perguntas de continuação

O histórico será enviado em ordem cronológica e manterá os papéis `usuario` e
`assistente`. Uma pergunta como “e no mês seguinte?” poderá reutilizar o contexto
linguístico da resposta anterior, mas todo número da nova resposta precisará ser
recalculado. Respostas antigas não serão tratadas como fonte de verdade quando a
pergunta exigir nova consulta aos dados.

Para controlar custo e tamanho de contexto, haverá um limite configurável de
mensagens recentes. O recorte nunca misturará conversas e preservará pares de
interação completos quando possível. Se o contexto necessário tiver ficado fora
da janela, o agente pedirá que a pessoa reformule com a referência necessária.

### Ausência ou insuficiência de dados

- sem importação concluída, o envio ficará desabilitado e a interface orientará
  a anexar um CSV;
- uma pergunta sem relação verificável com os arquivos receberá uma explicação
  de insuficiência, sem tentativa de conhecimento geral apresentada como dado;
- tabelas vazias ou colunas incompatíveis serão comunicadas de forma objetiva;
- ambiguidades relevantes de coluna, período ou unidade deverão gerar uma
  pergunta de esclarecimento, sem SQL especulativo.

### Falha durante a execução

Se o provedor, o grafo ou uma ferramenta falhar depois da persistência da
pergunta, nenhuma mensagem falsa de assistente será gravada. A interface manterá
a pergunta visível, mostrará uma mensagem corrigível e permitirá novo envio. O
erro técnico detalhado poderá ser registrado localmente, mas não exibirá SQL,
credenciais, caminhos internos ou rastreamento completo à pessoa usuária.

## Contratos propostos

### Contexto da execução

Um objeto de aplicação deverá transportar, no mínimo:

| Campo | Finalidade |
| --- | --- |
| `conversa_id` | Identifica e limita a conversa da execução |
| `provedor` | Congela a escolha de OpenAI ou Claude para a pergunta |
| `mensagens` | Histórico cronológico já recortado |
| `tabelas_permitidas` | Mapeia importações concluídas para nomes físicos seguros |

Esse contexto será criado pelo serviço de consulta. A interface não montará
prompts, ferramentas ou SQL diretamente.

### Resultado da resposta

O ponto de entrada do agente devolverá um resultado tipado, por exemplo:

| Campo | Finalidade |
| --- | --- |
| `texto` | Resposta final pronta para persistência e apresentação |
| `figuras` | Figuras Plotly criadas durante a execução |
| `provedor` | Provedor efetivamente utilizado |

Tabelas pequenas poderão compor `texto` em Markdown. Figuras continuarão fora
do conteúdo persistido nesta etapa; após um rerun, o histórico conservará a
explicação textual, mas não reconstruirá automaticamente o gráfico antigo. Essa
limitação deverá ser informada no README e poderá ser superada em plano futuro
com a persistência de especificações de visualização.

## Persistência e migration

Uma nova migration versionada adicionará à conversa a configuração necessária:

| Campo em `app.conversas` | Tipo conceitual | Finalidade |
| --- | --- | --- |
| `provedor_llm` | texto não nulo | `openai` ou `anthropic` |

Conversas existentes receberão `openai`, preservando o provedor principal. A
migration deverá adicionar uma restrição compatível com o DuckDB atual ou, se a
alteração de restrição não for segura em bancos existentes, o repositório fará a
validação e a limitação será documentada.

`app.mensagens` continuará armazenando apenas mensagens apresentáveis de usuário
e assistente. O repositório ganhará operações para inserir mensagens, alterar o
provedor e atualizar `atualizada_em` de maneira transacional. A persistência não
guardará chamadas de ferramentas nem conteúdo de resultados intermediários.

O executor de migrations deverá atualizar sua validação estrutural para aceitar
o novo campo sem modificar migrations já aplicadas.

## Descoberta e isolamento dos dados

O catálogo de tabelas do agente não poderá chamar `store.list_tables()` como
fonte de autorização. Para cada execução, o repositório de importações consultará
somente registros com:

```sql
conversa_id = ? AND estado = 'concluida'
```

A ferramenta de listagem apresentará nomes amigáveis dos arquivos e um
identificador estável da tabela autorizada. A descrição aceitará somente um nome
presente nesse conjunto. O SQL poderá referenciar apenas os nomes físicos
previamente autorizados.

Esse controle é obrigatório mesmo em uma aplicação pública: escolher outra
conversa deve alterar o contexto analítico e impedir misturas acidentais. O
caráter público permite que pessoas selecionem qualquer conversa pela interface;
ele não autoriza o agente de uma conversa a consultar silenciosamente outra.

## Motor de consultas

### Validação do SQL

Antes de chegar ao DuckDB, toda consulta gerada deverá passar por um validador
estrutural. A implementação deverá usar um parser SQL mantido, com suporte ao
dialeto DuckDB, em vez de expressões regulares como principal barreira. O
validador deverá:

- aceitar exatamente uma instrução `SELECT` ou `WITH ... SELECT`;
- recusar DDL, DML, `COPY`, `ATTACH`, `DETACH`, `INSTALL`, `LOAD`, `PRAGMA`,
  chamadas de leitura de arquivos e outras operações com efeitos ou acesso
  externo;
- extrair todas as tabelas referenciadas e compará-las à lista autorizada;
- diferenciar aliases e CTEs de tabelas físicas;
- recusar consultas sem análise conclusiva;
- aplicar ou envolver a consulta com um limite máximo de linhas retornadas;
- devolver ao agente uma mensagem segura e corrigível quando houver recusa.

O acesso ao DuckDB continuará encapsulado em `DuckDBStore`. O novo método de
consulta analítica receberá SQL já validado e limites explícitos, sem ampliar o
acesso direto ao banco em outros módulos.

### Limites operacionais

Serão definidos em configuração compartilhada, com valores padrão documentados:

- quantidade máxima de mensagens de histórico;
- tamanho máximo de uma pergunta;
- máximo de linhas devolvidas por ferramenta;
- máximo de caracteres de um resultado enviado ao LLM;
- máximo de passos ou chamadas de ferramenta do grafo;
- tempo máximo de execução da consulta, quando suportado de forma confiável pela
  versão adotada do DuckDB e pelo modo de execução.

Limites não deverão truncar silenciosamente conclusões. A ferramenta informará
quando o resultado tiver sido limitado e orientará o agente a agregar os dados
em SQL em vez de solicitar todas as linhas.

### Ferramentas do agente

As ferramentas serão construídas por execução e fecharão sobre o contexto da
conversa, preservando a fábrica atual. Os nomes próprios e descrições passarão a
português brasileiro, salvo quando a compatibilidade justificar a manutenção
temporária dos nomes legados.

1. **Listar dados disponíveis:** apresenta somente importações concluídas da
   conversa, com nome de arquivo, tabela autorizada, linhas e colunas.
2. **Descrever tabela:** devolve nomes e tipos das colunas de uma tabela
   autorizada.
3. **Executar consulta:** valida e executa SQL de leitura e retorna uma tabela
   Markdown limitada.
4. **Gerar gráfico:** usa uma consulta validada e cria barras, linhas ou
   dispersão; valida tipo, eixos e colunas antes de produzir a figura.

As ferramentas retornarão erros estruturados ou mensagens claramente marcadas
como falha. O agente não deverá interpretar uma falha como resultado analítico.

## Agente e prompt

O prompt de sistema deverá explicar, em português brasileiro:

- a responsabilidade exclusiva de responder sobre os dados carregados;
- o limite da conversa ativa;
- a obrigação de listar e descrever o esquema antes do primeiro SQL relevante;
- a proibição de presumir nomes, relacionamentos, números ou unidades;
- a necessidade de recalcular perguntas de continuação;
- quando pedir esclarecimento;
- como reagir a ferramentas que falharam ou a resultados truncados;
- como citar os arquivos ou tabelas usados em linguagem compreensível;
- como escolher texto, tabela e gráfico sem gerar visualização desnecessária;
- a resposta no idioma da pergunta e a explicação das limitações encontradas.

O grafo continuará com o agente ReAct predefinido enquanto ele representar com
clareza o fluxo necessário. O limite de passos será explícito. Uma implementação
manual do grafo somente será adotada se testes demonstrarem que o componente
predefinido não permite controlar estados, erros ou contratos exigidos; essa
mudança deverá ser documentada antes da implementação.

## Seleção e construção do provedor

`src/config.py` passará a representar as duas configurações sem espalhar leitura
de ambiente. Uma fábrica na camada do agente receberá o enum de provedor e criará
`ChatOpenAI` ou `ChatAnthropic` com modelo e credencial correspondentes.

A dependência oficial do LangChain para Anthropic será adicionada e fixada de
modo compatível com as versões já usadas. A validação ocorrerá antes da chamada:

- OpenAI exige `OPENAI_API_KEY` e um `OPENAI_MODEL` não vazio;
- Claude exige `ANTHROPIC_API_KEY` e um `ANTHROPIC_MODEL` não vazio;
- ausência de configuração gera mensagem pública útil e não tenta fallback
  silencioso;
- a troca de provedor não altera prompt, ferramentas ou regras de negócio;
- diferenças de tool calling serão cobertas por testes de contrato e por uma
  verificação manual com cada provedor configurado.

## Organização proposta do código

```text
src/
├── agent/
│   ├── graph.py                 # construção e execução do fluxo ReAct
│   ├── modelos.py               # contexto e resultado tipados
│   ├── provedores.py            # fábrica OpenAI/Claude
│   ├── prompts.py               # instruções do agente
│   └── tools.py                 # fábrica de ferramentas por conversa
├── consultas/
│   ├── servico_consultas.py     # caso de uso: perguntar e persistir
│   └── validador_sql.py         # política de SQL somente leitura
├── conversas/
│   └── servico_conversas.py     # histórico e seleção de provedor
├── data/
│   ├── repositorio_conversas.py
│   ├── repositorio_importacoes.py
│   └── store.py
└── interface/
    └── pagina_chat.py
```

A estrutura é uma direção de responsabilidades. Um arquivo só deverá ser criado
se representar um contrato real; não será criado um módulo genérico de utilidades.

## Estado do Streamlit

O estado transitório poderá guardar:

- texto do composer ainda não confirmado;
- marcador de execução em andamento;
- aviso seguro da última falha;
- figuras da resposta recém-executada;
- chave geracional do formulário, se necessária para limpar o campo.

Histórico, provedor e mensagens continuarão no DuckDB. O estado transitório
sempre será associado ao `conversa_id` capturado para evitar que a troca de
conversa durante um rerun apresente resposta ou gráfico no lugar errado.

## Etapas de implementação

### 1. Evoluir configuração e persistência

- criar enum ou tipo validado para OpenAI e Anthropic;
- ampliar `Settings` para as configurações dos dois provedores;
- adicionar e aplicar a migration de `provedor_llm`;
- atualizar modelos, repositório e validação estrutural das migrations;
- implementar gravação de mensagens e atualização transacional da conversa;
- implementar leitura e alteração persistente do provedor.

### 2. Criar a fábrica de provedores

- adicionar a integração LangChain para Anthropic;
- construir ambos os modelos somente a partir de `Settings`;
- validar credencial e modelo antes da chamada;
- normalizar erros públicos sem ocultar falhas relevantes;
- testar a seleção sem realizar chamadas reais à rede.

### 3. Construir o catálogo autorizado da conversa

- listar somente importações concluídas da conversa capturada;
- criar o mapeamento amigável → físico usado pelas ferramentas;
- validar identificadores vindos do catálogo;
- impedir descoberta ou descrição de tabelas de outra conversa;
- tratar exclusão concorrente de arquivo como falha esperada.

### 4. Implementar e testar o validador SQL

- escolher e adicionar o parser com suporte adequado a DuckDB;
- aceitar apenas uma consulta de leitura;
- extrair e validar tabelas, CTEs e aliases;
- bloquear funções e instruções com acesso externo ou efeito colateral;
- aplicar limites de resultado;
- criar uma matriz de SQL permitido e recusado antes da integração com o LLM.

### 5. Evoluir as ferramentas analíticas

- refatorar a fábrica para receber o contexto autorizado;
- separar descoberta, descrição, consulta e visualização;
- validar todas as entradas antes de tocar o store;
- marcar truncamento e falhas de forma inequívoca;
- preservar a entrega lateral de figuras ao Streamlit;
- testar agregações, filtros, cálculos, junções autorizadas e gráficos.

### 6. Evoluir o agente para histórico e dois provedores

- substituir a pergunta isolada por uma sequência de mensagens da conversa;
- reescrever e documentar o prompt de sistema;
- injetar ferramentas limitadas à conversa;
- configurar limite de passos e tratamento de terminação;
- devolver um resultado tipado independente da interface;
- verificar o contrato de tool calling com OpenAI e Claude.

### 7. Criar o serviço de consultas

- validar conversa, pergunta, provedor e existência de dados;
- capturar uma janela consistente do histórico;
- persistir a pergunta e executar o agente;
- persistir somente uma resposta final bem-sucedida;
- manter `atualizada_em` coerente;
- traduzir exceções esperadas em mensagens públicas;
- impedir associação da resposta à conversa errada após troca de seleção.

### 8. Habilitar o composer e o seletor

- substituir os controles desabilitados por um formulário funcional;
- adicionar o seletor compacto de provedor à conversa ativa;
- apresentar exclusivamente OpenAI e Anthropic Claude e indicar sua
  disponibilidade sem revelar segredos;
- manter os modelos fora da interface e obtê-los somente da configuração;
- bloquear duplicidade enquanto a execução estiver ativa;
- renderizar histórico, tabelas Markdown e figuras recém-geradas;
- implementar estados de ausência de arquivo, envio, execução, sucesso e erro;
- preservar o upload e a exclusão de arquivos já implementados.

### 9. Documentar e verificar

- atualizar README, `.env.example` e textos da interface;
- explicar isolamento, histórico, provedores e limitações dos gráficos;
- registrar dependências e comandos de configuração;
- executar testes relacionados e a suíte completa;
- verificar manualmente perguntas representativas nos dois provedores;
- confirmar que nenhum segredo, dado de execução ou SQL interno foi versionado.

## Testes previstos

### Automatizados — persistência e domínio

- migration atribui OpenAI às conversas existentes;
- criação de conversa recebe o provedor padrão;
- alteração de provedor atualiza somente a conversa escolhida;
- provedor inválido é recusado;
- pergunta e resposta são ordenadas e associadas à conversa correta;
- pergunta persistida permanece quando o agente falha;
- falha não cria mensagem de assistente;
- atualização de mensagem ou provedor altera `atualizada_em`;
- recorte do histórico não mistura conversas e preserva ordem e papéis.

### Automatizados — isolamento e SQL

- catálogo inclui apenas importações concluídas da conversa;
- tabela de outra conversa não pode ser descrita, consultada ou plotada;
- arquivo excluído concorrentemente gera falha controlada;
- `SELECT`, CTE, filtro, agregação e junção autorizada são aceitos;
- múltiplas instruções são recusadas;
- `INSERT`, `UPDATE`, `DELETE`, `DROP`, `COPY`, `ATTACH`, `PRAGMA`, leitura de
  arquivo e extensão são recusados;
- tabela não autorizada e esquema `app` são recusados;
- alias e CTE não são confundidos com tabela física;
- resultado excedente é limitado e identificado;
- SQL inválido nunca chega ao método de execução do store.

### Automatizados — agente e provedores

- fábrica seleciona `ChatOpenAI` e `ChatAnthropic` corretamente;
- provedor sem credencial ou modelo falha antes da chamada;
- histórico é convertido para mensagens LangChain com papéis corretos;
- ferramentas são construídas com a lista autorizada da execução;
- agente lista/descreve antes de consultar em cenários controlados;
- resultado de ferramenta com erro não é apresentado como número válido;
- pergunta de continuação provoca novo cálculo;
- limite de passos encerra o fluxo com erro público seguro;
- figuras são devolvidas separadamente do texto.

Os testes de unidade usarão modelos e ferramentas falsos; a suíte padrão não
dependerá de credenciais nem fará chamadas faturáveis. Testes reais de provedor
serão opt-in e claramente identificados.

### Manuais de interface

- conversa sem CSV orienta a anexar dados e não envia pergunta;
- seletor compacto exibe somente o provedor atual;
- interface não oferece seleção nem edição do modelo;
- opção não configurada aparece indisponível e explica a configuração;
- troca de provedor persiste após rerun e nova conexão;
- envio por botão e Enter não duplica mensagens;
- estado de execução impede segundo envio na mesma conexão;
- histórico reaparece após reiniciar a aplicação;
- pergunta de continuação usa a conversa atual;
- troca de conversa não reaproveita histórico, tabelas ou figura da anterior;
- resposta com tabela é legível;
- gráfico solicitado aparece junto da resposta recém-gerada;
- erro do LLM, SQL recusado e arquivo excluído concorrentemente são compreensíveis;
- OpenAI e Claude conseguem chamar as ferramentas com suas configurações válidas;
- a interface continua utilizável em tela estreita.

## Critérios de aceite

- [ ] Uma pergunta válida é persistida e respondida na conversa ativa.
- [ ] A resposta bem-sucedida é persistida e reaparece após reinicialização.
- [ ] O histórico da conversa é usado em perguntas de continuação.
- [ ] Toda conclusão numérica é fundamentada em consulta executada.
- [ ] O agente inspeciona catálogo e esquema antes do SQL relevante.
- [ ] Somente importações concluídas da conversa ativa podem ser acessadas.
- [ ] Nenhuma consulta consegue ler tabelas internas ou de outra conversa.
- [ ] SQL com escrita, efeitos colaterais, acesso externo ou múltiplas instruções
  é recusado antes de chegar ao DuckDB.
- [ ] Agregações, filtros, cálculos e junções entre tabelas autorizadas funcionam.
- [ ] Resultados grandes são limitados de modo explícito.
- [ ] Gráficos de barras, linhas e dispersão podem ser gerados com dados reais.
- [ ] OpenAI e Claude são selecionáveis por conversa quando configurados.
- [ ] A seleção do provedor persiste sem expor credenciais.
- [ ] Nenhum modelo pode ser selecionado ou editado pela interface; cada modelo
  é obtido exclusivamente das variáveis do `.env`.
- [ ] A ausência de configuração bloqueia a opção com mensagem útil.
- [ ] Falha após uma pergunta não grava uma resposta falsa do assistente.
- [ ] A troca de conversa não mistura histórico, tabelas, respostas ou figuras.
- [ ] A suíte automatizada não exige rede nem credenciais reais.
- [ ] README e `.env.example` refletem o comportamento executável.
- [ ] A suíte completa de testes passa.

## Riscos e cuidados

### Vazamento entre conversas

O maior risco funcional é uma ferramenta consultar uma tabela física fora do
catálogo da conversa. A lista autorizada e a análise estrutural do SQL deverão
ser aplicadas em todas as ferramentas, inclusive gráficos. Instrução no prompt
não substitui esse controle em código.

### SQL gerado pelo modelo

Mesmo uma consulta classificada como leitura pode consumir muita memória, usar
funções de acesso externo ou produzir volume excessivo. O parser, a lista de
operações bloqueadas, os limites e os testes adversariais serão tratados como
parte do motor, não como acabamento opcional.

### Concorrência e histórico

Como a aplicação é global, duas pessoas podem perguntar na mesma conversa ao
mesmo tempo. A ordem de persistência pode intercalar mensagens. Este protótipo
garantirá associação, timestamps e operações atômicas, mas não prometerá turnos
serializados entre conexões. Se a avaliação exigir coerência conversacional sob
concorrência real, será necessário um mecanismo posterior de fila ou bloqueio
por conversa.

### Custo e latência

Histórico longo, resultados extensos e ciclos repetidos de ferramentas aumentam
custo e latência. Janela de histórico, agregação no SQL, limites de resultado e
máximo de passos manterão o comportamento previsível. A interface deverá mostrar
atividade sem estimar um prazo que não possa cumprir.

### Diferenças entre provedores

OpenAI e Claude podem escolher ferramentas ou formatar argumentos de formas
diferentes. A fábrica oferece o mesmo contrato, mas não garante respostas
idênticas. Ambos deverão ser exercitados com as mesmas perguntas representativas
antes da conclusão.

### Injeção por dados e perguntas

Nomes de arquivos, cabeçalhos e valores podem conter texto parecido com
instruções. Eles serão tratados como dados não confiáveis. Autorização e SQL
serão controlados em código, e não por obediência do modelo ao prompt.

### Gráficos históricos

Figuras serão apresentadas na execução atual, mas não persistidas. O histórico
textual continuará correto após rerun; a ausência do gráfico antigo deverá ser
uma limitação conhecida e documentada, não uma falsa promessa da interface.

## Resultado esperado

Ao concluir este plano, cada conversa poderá receber perguntas contextuais sobre
seus próprios CSVs. O agente usará OpenAI ou Claude conforme a seleção persistida,
inspecionará o esquema, acionará um motor SQL restrito e responderá com texto,
tabelas e gráficos fundamentados nos dados. A implementação demonstrará de forma
clara a separação entre interface, histórico, orquestração do agente, ferramentas
e acesso ao DuckDB, cobrindo conjuntamente os objetivos do EP03 e do EP04.
