# Plano 0002 — Upload, armazenamento e importação de CSV por conversa

- **Estado:** implementado
- **Data:** 2 de agosto de 2026
- **Dependência:** plano 0001 — interface conversacional com múltiplas sessões
  (implementado no código atual)

## Objetivo

Ativar, na interface conversacional, o envio de um ou mais arquivos CSV e
persistir cada arquivo, seus metadados e sua tabela importada em associação
obrigatória com a conversa na qual o upload foi realizado.

Ao selecionar uma conversa, a pessoa deverá enxergar somente os arquivos e os
resultados de importação pertencentes a ela. A associação continuará válida
após reexecuções do Streamlit e reinicializações da aplicação. Esta etapa
preparará um contexto de dados isolado para o agente, mas ainda não habilitará o
envio de perguntas nem a execução do modelo de linguagem.

## Linha de base do código atual

O plano parte dos seguintes contratos já executáveis, que deverão ser
preservados enquanto forem evoluídos:

- `app.py` cria um único `DuckDBStore` em `@st.cache_resource`, instancia
  `RepositorioConversas` e `ServicoConversas` e delega a apresentação a
  `src/interface/pagina_chat.py`;
- `ServicoConversas` inicializa o repositório e concentra criação, seleção,
  renomeação e exclusão de conversas;
- `RepositorioConversas.inicializar()` cria de forma idempotente o esquema
  `app`, as tabelas `app.conversas` e `app.mensagens` e seus índices, ainda sem
  controle de versão de esquema;
- `RepositorioConversas.excluir()` remove mensagens e conversa em uma transação
  DuckDB; esse fluxo ainda não conhece arquivos ou tabelas importadas;
- `DuckDBStore` encapsula a única conexão DuckDB e a protege com `RLock`. Ele
  oferece execução parametrizada, leitura, transações e
  `register_dataframe()`, que usa `CREATE OR REPLACE TABLE` e grava uma cópia
  Parquet em `data/processed/`;
- `src/data/ingest.py` recebe um ZIP, extrai seus CSVs em `data/raw/`, lê cada
  arquivo com as opções padrão de `pandas.read_csv()` e cria tabelas globais
  cujo nome deriva somente do arquivo por `_slugify`;
- a interface mostra conversas e históricos persistidos, permite criar,
  selecionar, renomear e excluir conversas e mantém upload e envio de perguntas
  desabilitados;
- os módulos do agente e a ingestão ZIP continuam no repositório, mas não são
  acionados pela interface atual.

O fluxo ZIP e `register_dataframe()` não oferecem isolamento entre conversas:
arquivos homônimos substituem a mesma tabela e não há metadados que permitam
descobrir sua conversa de origem. A extração atual também deverá ser endurecida
antes de ser reutilizada com entradas não confiáveis, pois não valida contenção
dos caminhos dos membros do ZIP. Este plano não habilitará ZIP na interface.

### Política vigente de seleção inicial

A definição antiga segundo a qual toda nova conexão criaria automaticamente uma
conversa está obsoleta e não deverá orientar esta implementação. Em uma nova
conexão, `inicializar_conexao()` seleciona a conversa persistida mais
recentemente atualizada. Uma conversa nova é criada automaticamente somente
quando não existe nenhuma conversa persistida disponível. Este plano preservará
essa política.

O plano 0001, por sua vez, especifica controles de CSV apenas visuais e
desabilitados. Este plano sucede essa limitação para o fluxo de anexos, sem
alterar as demais decisões do plano 0001. A interface passará a aceitar arquivos
CSV individuais; ZIP não será aceito nesse novo fluxo. A ingestão ZIP existente
deverá permanecer compatível enquanto ainda for usada por testes ou outros
pontos do projeto, ou ser removida somente em uma alteração explicitamente
acordada e documentada.

Não há incompatibilidade com uma ADR aceita. Os ADRs 0008 e 0009 já determinam
que arquivos, importações e dados processados sejam persistidos e isolados por
conversa.

## Decisões confirmadas

- O componente de upload aceitará um ou mais arquivos com extensão `.csv`.
- Cada upload será associado à conversa ativa no momento em que o processamento
  começar; uma troca posterior de seleção não mudará essa associação.
- A política atual de seleção e criação de conversas não será modificada por
  este plano.
- O arquivo original será armazenado fora do DuckDB, em diretório de execução
  ignorado pelo Git, e o banco guardará seu caminho controlado e seus metadados.
- Os dados tabulares importados e os metadados de importação serão persistidos
  no DuckDB.
- Cada importação terá identificador próprio e nome físico de tabela único, para
  impedir colisões entre arquivos iguais ou conversas diferentes.
- Todo nome físico de tabela continuará sendo produzido por `_slugify`, em
  `src/data/ingest.py`, incluindo os identificadores necessários ao isolamento.
- O nome original será preservado somente como metadado de apresentação; nunca
  será usado diretamente como caminho ou identificador SQL.
- Um arquivo será marcado como concluído somente depois que seu conteúdo e os
  metadados necessários estiverem persistidos.
- Falha em um arquivo não invalidará importações concluídas de outros arquivos
  do mesmo envio. Cada arquivo será uma unidade independente e atômica.
- A conversa e sua lista global serão marcadas como atualizadas quando uma
  importação for concluída.
- Conversas continuam públicas e globais. Portanto, seus arquivos também serão
  visíveis e poderão ser excluídos por qualquer visitante.
- O envio de mensagens, a execução do agente e consultas em linguagem natural
  permanecem fora desta etapa.

## Relação com as decisões de arquitetura

O plano aplica as decisões registradas em `docs/adr/`:

- textos da interface e novos nomes próprios serão escritos em português
  brasileiro, conforme o ADR 0001;
- a implementação e suas limitações serão documentadas de forma didática,
  conforme o ADR 0002;
- a solução continuará em Python, conforme o ADR 0004;
- o fluxo será simples e demonstrável, conforme o ADR 0006;
- interface, regras de importação e persistência permanecerão separadas,
  conforme o ADR 0007;
- a interface Streamlit mostrará os arquivos associados à conversa e estados de
  processamento, conforme o ADR 0008;
- metadados e dados processados serão persistidos em DuckDB, separados
  logicamente e relacionados à conversa, conforme o ADR 0009.

## Escopo

### Incluído

- habilitação do controle `Anexar CSV` na conversa ativa;
- seleção simultânea de um ou mais CSVs;
- validação de nome, extensão, tamanho, conteúdo e estrutura tabular mínima;
- armazenamento durável do arquivo original em caminho gerado pela aplicação;
- importação de cada CSV para uma tabela exclusiva no DuckDB;
- registro persistente do estado e dos metadados de cada importação;
- associação entre conversa, arquivo armazenado e tabela importada;
- listagem dos arquivos da conversa ativa, inclusive após reinicialização;
- exclusão individual de um arquivo pelo botão `×` de seu item;
- estados visuais de aguardando, processando, concluído e falhou;
- isolamento da listagem e das futuras consultas por conversa;
- exclusão dos arquivos, tabelas e metadados associados quando uma conversa for
  excluída;
- tratamento de reruns para que o mesmo arquivo não seja importado novamente
  apenas porque o Streamlit reexecutou a página;
- atualização do README e testes automatizados e manuais do novo fluxo.

### Não incluído

- upload ou extração de ZIP pela nova interface;
- formatos XLSX, JSON, Parquet ou outros formatos não CSV;
- envio de perguntas e persistência de novas mensagens;
- execução do agente, ferramentas SQL, LLM ou geração de gráficos;
- união automática entre arquivos ou inferência de relacionamentos entre
  tabelas;
- edição manual de tipos, colunas ou conteúdo importado;
- pré-visualização integral ou download do arquivo original;
- substituição automática de uma importação anterior com o mesmo nome;
- autenticação, autorização ou privacidade por pessoa;
- proteção completa contra múltiplos processos ou instâncias da aplicação;
- política automática de retenção, expiração ou limpeza de arquivos órfãos
  antigos.

## Experiência de uso

### Envio e processamento

1. A pessoa seleciona uma conversa válida.
2. A área de anexos mostra os arquivos já importados nessa conversa.
3. A pessoa seleciona um ou mais arquivos CSV.
4. A seleção pelo botão `+` do composer inicia o processamento imediatamente,
   sem depender de uma pergunta ou de um segundo botão de confirmação.
5. Para cada arquivo, o serviço captura o identificador da conversa ativa,
   valida a entrada e cria um registro de importação.
6. O arquivo é salvo em um caminho controlado pela aplicação.
7. Seu conteúdo é lido e gravado em uma tabela física exclusiva no DuckDB.
8. Após o sucesso, a importação é marcada como concluída e passa a aparecer na
   lista da conversa com nome, quantidade de linhas e colunas e horário.
9. Se houver falha, a interface apresenta uma mensagem corrigível e o registro
   fica marcado como falhou, sem expor rastreamento interno nem deixar uma tabela
   parcial disponível.

O controle deverá evitar processamento automático repetido a cada rerun. A
implementação usa uma chave geracional transitória no `st.session_state` para
remontar o seletor após cada lote; o estado durável continuará no DuckDB.

### Seleção de outra conversa

Ao trocar a conversa ativa, a interface descartará apenas a seleção transitória
do componente de upload e consultará no DuckDB as importações da nova conversa.
Arquivos da conversa anterior não deverão aparecer nem ser considerados parte
do novo contexto.

Uma importação já iniciada conservará o `conversa_id` capturado no começo da
operação, mesmo se outra conexão excluir ou alterar a seleção da conversa. Se a
conversa deixar de existir antes da gravação, a operação deverá falhar de modo
controlado e limpar seus artefatos incompletos.

### Arquivos com o mesmo nome

O mesmo nome poderá ser enviado mais de uma vez, na mesma conversa ou em
conversas diferentes. Cada envio criará uma nova importação e uma nova tabela
física. A interface distinguirá as versões pelo horário e pelo estado, sem
substituir silenciosamente dados anteriores.

### Exclusão da conversa

A confirmação de exclusão deverá informar que arquivos e dados importados
também serão removidos. O serviço coordenará a remoção dos metadados, tabelas
físicas e arquivos armazenados antes de selecionar a próxima conversa válida.

Como DuckDB e sistema de arquivos não compartilham uma única transação, a
implementação deverá usar uma estratégia de compensação: resolver previamente
os alvos por identificadores persistidos, remover os objetos de banco em uma
transação e concluir a limpeza dos caminhos estritamente controlados. Uma falha
de limpeza não poderá resultar em dados de outra conversa sendo removidos e
deverá ser registrada ou apresentada como pendência recuperável.

## Validação dos arquivos

Cada arquivo deverá ser rejeitado com mensagem compreensível quando:

- não possuir extensão `.csv`;
- exceder o limite configurado e documentado para upload;
- estiver vazio ou não contiver uma linha de cabeçalho válida;
- não puder ser decodificado com as codificações suportadas;
- não puder ser interpretado com os separadores suportados;
- produzir nomes de colunas inválidos ou duplicados após a leitura;
- não contiver nenhuma coluna ou nenhuma linha de dados;
- provocar erro de persistência ou falta de espaço.

O limite deverá existir em configuração compartilhada, com valor padrão
documentado e coerente com o limite do Streamlit. A leitura suporta UTF-8,
UTF-8 com BOM e Windows-1252, além dos separadores vírgula e ponto e vírgula,
comportamentos comuns nos arquivos do projeto e no contexto brasileiro. Outras
codificações ou heurísticas somente deverão ser adicionadas com testes para
evitar interpretações silenciosamente incorretas.

Mensagens voltadas à pessoa usuária não deverão incluir conteúdo completo do
arquivo, SQL, caminhos internos ou rastreamentos de exceção.

## Modelo de dados proposto

### Tabela `app.importacoes`

| Campo | Tipo conceitual | Finalidade |
| --- | --- | --- |
| `id` | UUID ou texto | Identificador estável da importação |
| `conversa_id` | UUID ou texto | Conversa proprietária da importação |
| `nome_original` | texto | Nome exibido à pessoa usuária |
| `nome_armazenado` | texto | Nome interno seguro do arquivo |
| `caminho_relativo` | texto | Local controlado sob o diretório de dados brutos |
| `tabela_fisica` | texto | Tabela exclusiva criada no DuckDB |
| `tamanho_bytes` | inteiro | Tamanho recebido para validação e exibição |
| `hash_sha256` | texto | Integridade e diagnóstico de duplicidade |
| `quantidade_linhas` | inteiro anulável | Total importado após conclusão |
| `quantidade_colunas` | inteiro anulável | Total de colunas após conclusão |
| `estado` | texto | `recebida`, `processando`, `concluida` ou `falhou` |
| `erro_publico` | texto anulável | Explicação segura de uma falha esperada |
| `criada_em` | data e hora | Início da importação |
| `concluida_em` | data e hora anulável | Término bem-sucedido |

O banco deverá criar índice para `conversa_id` e para a ordenação por data. A
integridade da associação deverá ser garantida pelo repositório e, quando
compatível com a evolução do banco existente, por chave estrangeira ou validação
transacional equivalente. Como `app.mensagens` não possui chave estrangeira no
esquema atual, a adoção de restrições deverá considerar explicitamente bancos já
criados e não poderá pressupor integridade referencial preexistente.

O estado não será usado como substituto de integridade: somente registros
`concluida` poderão ser apresentados como tabelas disponíveis para futuras
consultas. A inicialização deverá reconhecer bancos existentes do plano 0001 e
criar a nova estrutura de forma idempotente.

## Evolução do banco e migrations

A inclusão de `app.importacoes` altera o esquema persistente e, portanto, deverá
ser entregue como uma migration versionada. Chamadas isoladas a `CREATE TABLE IF
NOT EXISTS` não serão consideradas uma estratégia suficiente para evoluir bancos
existentes, pois não detectam colunas, índices ou restrições incompatíveis.

O projeto deverá manter uma tabela interna de controle, por exemplo
`app.schema_migrations`, com pelo menos:

| Campo | Tipo conceitual | Finalidade |
| --- | --- | --- |
| `versao` | inteiro | Ordem única e crescente da migration |
| `nome` | texto | Identificação legível da alteração |
| `checksum` | texto | Detecção de alteração posterior em migration aplicada |
| `aplicada_em` | data e hora | Registro da execução bem-sucedida |

As migrations deverão ser imutáveis depois de aplicadas. Uma correção posterior
será uma nova versão, nunca a edição silenciosa de uma versão já registrada.

### Inicialização e compatibilidade

Antes de construir repositórios ou atender operações da interface, a aplicação
deverá:

1. abrir o arquivo DuckDB configurado;
2. criar o esquema `app` e o controle de migrations quando ainda não existirem;
3. inspecionar a versão atual;
4. validar o checksum das versões já aplicadas;
5. executar, em ordem, somente as migrations pendentes;
6. validar a estrutura resultante antes de liberar leituras e escritas.

Para um banco novo, a sequência criará tanto as estruturas do plano 0001 quanto
as deste plano. Para um banco existente, criado pelo
`RepositorioConversas.inicializar()` antes do controle de migrations, uma etapa
de adoção deverá inspecionar `app.conversas`, `app.mensagens` e os índices
atuais, validar tipos e colunas essenciais e registrar a versão-base somente
quando a estrutura for reconhecida. Um banco parcialmente compatível ou
desconhecido não deverá ser marcado automaticamente como atualizado.

Depois da adoção das migrations, a criação das estruturas internas deixará de
ser responsabilidade de chamadas dispersas a `CREATE ... IF NOT EXISTS` no
repositório. A inicialização deverá ocorrer uma única vez na composição da
aplicação, antes da construção dos repositórios, preservando `DuckDBStore` como
fronteira de acesso ao banco.

A migration deste plano criará `app.importacoes`, seus índices e as restrições
compatíveis com a versão do DuckDB usada pelo projeto. Caso uma chave estrangeira
não possa ser acrescentada com segurança a um banco existente, a integridade
será validada transacionalmente pelo repositório e a limitação será documentada.

### Execução segura

- cada migration será executada em uma transação DuckDB sempre que todas as suas
  instruções forem transacionais;
- o registro em `app.schema_migrations` ocorrerá na mesma transação da alteração;
- o bloqueio já centralizado em `DuckDBStore` deverá impedir migrations e
  operações normais simultâneas dentro do processo;
- migrations não deverão manipular os arquivos CSV originais; mudanças que
  envolvam banco e sistema de arquivos exigirão uma fase explícita e
  reiniciável, com compensação;
- se uma migration falhar, a aplicação não deverá continuar gravando em um
  esquema parcialmente atualizado;
- a interface apresentará uma mensagem segura de incompatibilidade, preservando
  o erro técnico para diagnóstico sem expor SQL ou caminhos desnecessários;
- antes de uma migration destrutiva futura, deverá ser definida uma estratégia
  de cópia de segurança e restauração do arquivo `.duckdb`.

Não é necessário adotar um framework externo de migrations nesta etapa. Uma
implementação pequena, ordenada e testável é suficiente, desde que versão,
checksum, transação e validação sejam explícitos.

### Nome e localização dos artefatos

Uma organização possível é:

```text
data/
├── raw/
│   └── <conversa_id>/
│       └── <importacao_id>/
│           └── arquivo.csv
└── processed/
    ├── warehouse.duckdb
    └── <conversa_id>/
        └── <importacao_id>.parquet
```

Os segmentos de diretório serão gerados a partir dos UUIDs persistidos, nunca do
nome fornecido no upload. Antes de qualquer escrita ou exclusão, o caminho
resolvido deverá ser validado como descendente do diretório configurado.

O nome físico da tabela deverá combinar identificadores estáveis e uma forma
legível do nome original, por exemplo conceitualmente
`csv_<conversa>_<importacao>_<arquivo>`, sempre passando a composição completa
por `_slugify`. O tamanho final deverá respeitar o limite de identificadores do
banco sem perder a parte que garante unicidade.

As tabelas internas permanecerão no esquema `app`. As tabelas analíticas
importadas deverão permanecer separadas logicamente e só serão descobertas por
meio dos metadados da conversa, não por uma listagem global sem filtro.

## Consistência e atomicidade

Para cada arquivo, a importação deverá seguir uma máquina de estados explícita:

```text
recebida → processando → concluida
                       ↘ falhou
```

- a conversa será verificada antes da criação do registro;
- a gravação do arquivo usará nome temporário e movimentação atômica quando o
  sistema de arquivos permitir;
- a tabela física será criada com nome definitivo somente dentro da operação
  controlada de persistência;
- metadados finais e atualização da conversa ocorrerão na mesma transação do
  banco sempre que possível;
- em falha, tabela e arquivos parciais serão removidos por compensação;
- uma falha não poderá deixar uma importação marcada como concluída sem tabela
  consultável;
- estados interrompidos em `recebida` ou `processando` deverão ser detectáveis
  na inicialização e convertidos em falha recuperável ou retomados por uma regra
  documentada.

Não será usada uma transação única para o lote completo: arquivos válidos
continuarão disponíveis mesmo quando outro arquivo do mesmo envio falhar.

## Organização proposta do código

```text
app.py
src/
├── interface/
│   ├── estado_interface.py
│   └── pagina_chat.py
├── conversas/
│   ├── modelos.py
│   └── servico_conversas.py
├── importacoes/
│   ├── modelos.py
│   └── servico_importacoes.py
└── data/
    ├── ingest.py
    ├── migrations.py
    ├── migrations/
    │   ├── 0001_estrutura_conversas.sql
    │   └── 0002_importacoes_por_conversa.sql
    ├── store.py
    └── repositorio_importacoes.py
```

- `pagina_chat.py` apresentará o uploader no botão `+`, disparará a ação do serviço e
  renderizará estados e arquivos da conversa ativa;
- `estado_interface.py` continuará guardando apenas seleção e marcadores
  transitórios da conexão;
- `servico_importacoes.py` coordenará validação, armazenamento, importação,
  compensação e regras de associação à conversa;
- `modelos.py` representará importações e seus estados sem depender do
  Streamlit;
- `repositorio_importacoes.py` concentrará metadados, transações e descoberta
  das tabelas pertencentes a uma conversa;
- `migrations.py` descobrirá a versão do banco, validará checksums e aplicará em
  ordem as migrations ainda pendentes antes da criação dos serviços;
- `migrations/` conterá alterações SQL versionadas e imutáveis; migrations que
  exigirem lógica Python deverão manter o mesmo protocolo de versão e registro;
- `ingest.py` evoluirá suas operações de leitura e slugificação para CSV
  individual, preservando temporariamente o contrato ZIP existente quando
  necessário;
- `store.py` continuará sendo o único componente com acesso direto ao DuckDB e
  ganhará operações seguras para criar e remover tabelas dentro das transações
  necessárias;
- `servico_conversas.py` coordenará a exclusão dos recursos associados sem
  incorporar SQL ou manipulação direta de arquivos.

O `RepositorioConversas` continuará responsável somente pelo catálogo de
conversas e mensagens. A coordenação entre sua exclusão e os recursos de uma
importação ficará na camada de serviço, evitando dependência circular entre
repositórios.

Essa estrutura é uma direção de responsabilidade, não uma obrigação de criar
arquivos vazios ou abstrações sem uso. A interface não deverá ler CSV com pandas,
montar caminhos nem executar SQL diretamente.

## Estado do Streamlit

O estado da conexão poderá guardar somente informações transitórias, como:

- arquivos atualmente selecionados no componente;
- identificador do último lote disparado naquela conexão;
- aviso de sucesso ou falha a apresentar após um rerun.

Metadados, estados de processamento e associações com conversas não deverão
existir apenas no `st.session_state`. O banco será a fonte de verdade após o
início do processamento.

## Etapas de implementação

### 1. Definir e inicializar o catálogo de importações

- criar o executor e a tabela de controle de migrations;
- mover a inicialização do esquema para a composição da aplicação, antes dos
  repositórios, sem deixar `ServicoConversas.__init__()` como responsável final
  pela evolução do banco;
- representar exatamente a estrutura criada hoje por
  `RepositorioConversas.inicializar()` como versão-base;
- definir a adoção segura de bancos legados sem histórico de migrations;
- criar uma migration versionada para `app.importacoes` e seus índices;
- criar o modelo e os estados permitidos;
- implementar criação, atualização, busca e listagem por conversa;
- impedir que uma importação referencie uma conversa inexistente;
- interromper a inicialização diante de versão, checksum ou estrutura
  incompatível.

### 2. Tornar o armazenamento isolado e seguro

- gerar diretórios somente com identificadores internos;
- preservar o nome original apenas nos metadados;
- calcular tamanho e SHA-256 durante o armazenamento;
- usar arquivo temporário e promoção segura para o caminho definitivo;
- validar contenção de caminhos e implementar limpeza compensatória.

### 3. Implementar validação e leitura de CSV individual

- validar extensão, limite, vazio, cabeçalho, codificação e separador;
- produzir erros de domínio adequados à interface;
- manter `_slugify` como único gerador de nomes de tabela;
- adaptar a leitura existente sem quebrar inadvertidamente `ingest_zip`;
- manter as opções explícitas do novo leitor independentes dos padrões atuais de
  `pandas.read_csv()` usados pelo contrato ZIP;
- obter contagens e esquema somente a partir dos dados realmente lidos.

### 4. Persistir a tabela de forma atômica

- gerar nome físico único por importação;
- criar a tabela e, se mantida, a cópia Parquet em localização isolada;
- concluir os metadados somente após a tabela estar disponível;
- atualizar `app.conversas.atualizada_em` no sucesso;
- compensar tabela, arquivo e Parquet diante de falhas.

### 5. Implementar o serviço de importações

- capturar e validar a conversa no início da operação;
- processar cada arquivo de um lote independentemente;
- devolver resultados estruturados de sucesso e falha;
- listar somente importações pertencentes à conversa solicitada;
- impedir acesso por associação fornecida apenas pela interface.

### 6. Ativar os controles da interface

- habilitar upload múltiplo somente para CSV;
- iniciar a importação ao selecionar arquivos pelo botão `+` do composer;
- desabilitar nova submissão enquanto o lote estiver em processamento;
- apresentar progresso por arquivo e resumo do lote;
- listar importações persistidas da conversa ativa;
- manter o campo de pergunta e o botão `Enviar` desabilitados.

### 7. Integrar a exclusão de conversas

- incluir importações no texto do diálogo de confirmação;
- resolver arquivos e tabelas exclusivamente pelos metadados persistidos;
- remover dados relacionados sem afetar outras conversas;
- implementar compensação e mensagem para limpeza incompleta;
- testar exclusão concorrente e conversa removida durante uma importação.

A exclusão atual de `RepositorioConversas` não deverá ser chamada antes da
resolução dos artefatos da importação. O serviço deverá coordenar a ordem e usar
operações transacionais expostas pelos repositórios, sem acessar a conexão
DuckDB diretamente.

### 8. Documentar e verificar

- atualizar o README com o fluxo CSV e suas limitações;
- documentar diretórios, limite padrão e formatos aceitos;
- registrar claramente que arquivos são públicos neste protótipo;
- ampliar testes unitários e de integração;
- verificar manualmente estados vazio, carregando, sucesso parcial e erro;
- confirmar que nenhum arquivo de execução foi versionado.

## Testes previstos

### Automatizados

- migrations criam toda a estrutura em um banco novo;
- banco legado válido do plano 0001 recebe a versão-base e a migration 0002;
- banco legado com as tabelas atuais, mas sem chaves estrangeiras, é adotado sem
  perda de conversas ou mensagens;
- reaplicar a inicialização não executa novamente migrations concluídas;
- migrations pendentes são aplicadas estritamente em ordem;
- falha em uma migration executa rollback e não registra sua versão;
- checksum divergente ou esquema legado desconhecido bloqueia a inicialização;
- banco já atualizado preserva conversas e mensagens existentes;
- inicialização idempotente de `app.importacoes` em banco novo e existente;
- importação válida de CSV com vírgula e com ponto e vírgula;
- leitura de UTF-8 e UTF-8 com BOM;
- rejeição de extensão inválida, arquivo vazio, sem dados, corrompido e acima do
  limite;
- rejeição de cabeçalhos inválidos ou duplicados;
- criação de arquivo original, tabela e metadados coerentes;
- nome físico gerado por `_slugify` e exclusivo por importação;
- arquivos homônimos na mesma conversa não se sobrescrevem;
- arquivos homônimos em conversas diferentes permanecem isolados;
- listagem retorna somente importações da conversa solicitada;
- rerun não repete o mesmo processamento confirmado;
- falha de leitura não cria tabela nem arquivo definitivo parcial;
- falha de DuckDB executa a compensação do arquivo armazenado;
- falha em um item do lote preserva os demais itens concluídos;
- importação atualiza a data de atividade da conversa;
- exclusão de conversa remove metadados, tabelas, Parquets e originais
  associados;
- exclusão de uma conversa não modifica artefatos de outra;
- conversa inexistente ou excluída durante o fluxo produz falha controlada;
- interrupções deixam estado detectável e recuperável;
- o contrato ZIP legado continua funcionando enquanto permanecer suportado;
- a inicialização de uma conexão continua selecionando uma conversa existente e
  só cria outra quando nenhuma conversa válida estiver disponível.

### Manuais de interface

- conversa sem arquivo mostra orientação e uploader habilitado;
- seleção múltipla processa o lote imediatamente e apresenta seu resultado;
- processamento apresenta estado visível sem duplicar importações em reruns;
- sucesso mostra nome, linhas, colunas e horário;
- sucesso parcial identifica claramente quais arquivos falharam;
- troca de conversa substitui a lista de arquivos sem mistura de contexto;
- recarregar a aplicação recupera as importações persistidas;
- nomes longos ou iguais continuam distinguíveis;
- exclusão informa e remove também os arquivos associados;
- mensagens de erro não exibem caminhos, SQL ou rastreamentos internos;
- campo de pergunta e botão de envio continuam desabilitados;
- interface permanece utilizável em tela estreita.

## Critérios de aceite

- [ ] A pessoa pode selecionar e importar um ou mais arquivos `.csv` na conversa
  ativa.
- [ ] Cada importação possui identificador, estado e associação persistente com
  uma conversa existente.
- [ ] O original é armazenado em caminho interno seguro e ignorado pelo Git.
- [ ] Cada CSV concluído corresponde a uma tabela DuckDB exclusiva e
  consultável.
- [ ] Arquivos homônimos nunca substituem silenciosamente dados existentes.
- [ ] A conversa ativa exibe somente seus próprios arquivos e importações.
- [ ] A associação e a listagem sobrevivem a reruns e reinicializações.
- [ ] Um banco novo e um banco legado válido chegam ao mesmo esquema por meio de
  migrations versionadas.
- [ ] Uma migration aplicada registra versão e checksum e não é executada
  novamente.
- [ ] Falha ou incompatibilidade de migration impede novas gravações sem deixar
  uma versão parcialmente registrada.
- [ ] Extensão, tamanho e conteúdo inválidos são rejeitados com mensagem útil.
- [ ] Uma falha não deixa a importação marcada como concluída nem tabela parcial
  disponível.
- [ ] Falha em um arquivo não desfaz os outros arquivos concluídos do lote.
- [ ] A exclusão de uma conversa remove seus metadados e artefatos de dados sem
  afetar outra conversa.
- [ ] O fluxo não confia no nome original para construir caminhos ou SQL.
- [ ] `_slugify`, em `ingest.py`, continua sendo usado para todo novo nome de
  tabela importada.
- [ ] O Streamlit não contém regras de leitura, persistência ou SQL.
- [ ] A política executável atual de criação e seleção de conversas permanece
  inalterada.
- [ ] Envio de perguntas, agente, ferramentas e LLM continuam desabilitados.
- [ ] README e testes refletem o comportamento implementado e os arquivos de
  execução permanecem fora do controle de versão.

## Riscos e cuidados

### Ausência de privacidade

Como as conversas são globais, os CSVs também serão globais para qualquer pessoa
que selecione a conversa correspondente. A interface deverá repetir o aviso de
que dados sensíveis não devem ser enviados. Esse risco não é resolvido pelo
isolamento lógico entre conversas.

### Uso de disco e memória

Armazenar original, tabela DuckDB e eventualmente Parquet multiplica o espaço
consumido. A leitura completa por pandas também pode usar muito mais memória que
o tamanho do arquivo. Limite de upload, mensagens de falta de espaço e uma futura
política de retenção serão necessários. Importação em streaming ou diretamente
pelo DuckDB poderá ser avaliada depois, sem misturar essa otimização ao primeiro
fluxo funcional.

### Inferência de tipos e dialeto

Inferência automática pode interpretar códigos, zeros à esquerda, datas ou
valores decimais de modo indesejado. Esta etapa deverá tornar o comportamento
determinístico e testado para os dialetos suportados. Configuração manual de
tipos e separadores poderá ser objeto de plano posterior.

### Consistência entre banco e sistema de arquivos

DuckDB não transaciona alterações do sistema de arquivos. Interrupções podem
deixar temporários ou órfãos. Nomes internos únicos, estados explícitos,
compensação e reconciliação na inicialização reduzem o risco, mas não substituem
uma solução transacional distribuída.

### Compatibilidade de migrations

Versões diferentes da aplicação podem tentar abrir o mesmo arquivo DuckDB. O
executor deverá rejeitar versões futuras desconhecidas e checksums divergentes,
em vez de presumir compatibilidade. Migrations destrutivas ou que reescrevam
grandes tabelas podem exigir espaço adicional e cópia de segurança; elas não
deverão ser introduzidas como simples efeito colateral da inicialização.

### Concorrência

O `RLock` atual coordena somente chamadas dentro de uma instância de
`DuckDBStore`. Duas conexões Streamlit compartilham a instância em um processo,
mas múltiplos processos não têm a mesma proteção. O protótipo deverá manter
operações curtas e transacionais; uma evolução para várias instâncias exigirá
reavaliar a persistência, conforme o ADR 0009.

### Descoberta futura pelo agente

O agente atual lista tabelas globalmente. Ele não deverá ser habilitado sobre as
novas importações antes de receber um catálogo filtrado pela conversa ativa.
Este plano persiste a relação necessária, mas a adaptação das ferramentas e do
prompt pertence à etapa futura de envio de perguntas.

## Resultado esperado

Ao concluir este plano, a interface permitirá anexar CSVs reais, acompanhar sua
importação e recuperar a lista de dados de cada conversa. Originais, metadados e
tabelas serão persistidos com identificadores próprios e sem colisão entre
conversas. A aplicação estará preparada para uma etapa posterior conectar o
agente exclusivamente às tabelas da conversa ativa, sem ainda executar perguntas
ou modelos de linguagem.
