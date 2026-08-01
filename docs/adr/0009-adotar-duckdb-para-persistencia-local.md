# ADR 0009 — Adotar DuckDB para persistência local em arquivo

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

A aplicação precisa preservar os dados gerados e processados para que possam ser
recuperados depois de seu encerramento. Sem persistência, conversas, mensagens e
arquivos importados existem apenas na memória da sessão e são perdidos quando a
aplicação reinicia.

Além do histórico conversacional, a solução trabalha com dados tabulares
provenientes de arquivos CSV. É conveniente que o mesmo mecanismo permita
registrar informações sobre as importações e disponibilizar os dados processados
para consultas analíticas realizadas pelas ferramentas do agente.

O projeto é um protótipo executado localmente e não exige, neste momento, a
operação de um servidor de banco de dados separado.

## Decisão

Será utilizado **DuckDB** como banco de dados persistente da aplicação. Os dados
serão armazenados em um arquivo com extensão `.duckdb`, cujo caminho será
definido por configuração.

O banco deverá permitir que, após reiniciar a aplicação, sejam recuperados pelo
menos:

- as conversas criadas e seus identificadores;
- as mensagens da pessoa usuária e as respostas do agente;
- os metadados dos arquivos importados, como nome, data de importação, situação
  do processamento e conversa associada;
- os dados extraídos e processados a partir dos arquivos CSV;
- informações necessárias para relacionar conversas, arquivos, tabelas e
  consultas.

O conteúdo binário original dos arquivos não precisa ser armazenado dentro do
banco quando os dados processados e os metadados forem suficientes para o uso da
aplicação. Se houver necessidade de preservar o arquivo original, sua estratégia
de armazenamento e seu vínculo com o registro da importação deverão ser
documentados.

## Organização dos dados

Os dados internos da aplicação, como conversas, mensagens e importações, deverão
ficar separados logicamente das tabelas criadas a partir dos arquivos enviados.
Nomes de esquema, tabelas e colunas deverão permitir identificar claramente a
origem e a responsabilidade de cada conjunto.

Cada registro persistido deverá possuir um identificador estável. Conversas e
arquivos deverão ser relacionados explicitamente para impedir que o agente use
dados de outro contexto por engano.

Uma importação somente será marcada como concluída depois que seus dados e
metadados necessários tiverem sido gravados com sucesso. Operações relacionadas
deverão utilizar transações quando isso evitar estados parciais ou
inconsistentes.

## Inicialização e evolução

Ao iniciar, a aplicação deverá:

1. localizar o caminho configurado para o arquivo `.duckdb`;
2. criar o banco e suas estruturas quando ainda não existirem;
3. verificar se a estrutura existente é compatível com a aplicação;
4. carregar a lista de conversas persistidas sem misturar seus contextos;
5. apresentar erros de abertura ou incompatibilidade de forma compreensível.

Mudanças futuras na estrutura do banco deverão ser controladas por uma estratégia
de versão ou migração. Alterar tabelas manualmente sem registrar a evolução pode
tornar arquivos existentes incompatíveis com versões novas da aplicação.

## Ciclo de vida e proteção do arquivo

O arquivo `.duckdb` contém dados de execução e não deverá ser versionado no
repositório. O `.gitignore` deverá cobrir arquivos locais do banco e arquivos
temporários relacionados.

O caminho do banco não deverá ser construído diretamente a partir de valores não
validados fornecidos pela pessoa usuária. A aplicação deverá fechar conexões de
forma adequada e evitar múltiplas escritas concorrentes sem coordenação.

Como conversas e CSVs podem conter informações sensíveis, acesso ao arquivo do
banco deve ser limitado ao ambiente necessário. Cópias de segurança, retenção e
remoção de dados deverão ser definidas se o protótipo passar a armazenar dados
reais ou for utilizado por mais pessoas.

## Alternativas consideradas

- **Manter os dados somente na memória:** é simples, mas perde todo o estado ao
  reiniciar a aplicação.
- **SQLite:** oferece persistência local madura e seria adequado para dados
  relacionais da aplicação, mas DuckDB se alinha melhor às consultas analíticas
  sobre os dados tabulares importados neste projeto.
- **Arquivos JSON ou Parquet sem catálogo de banco:** podem armazenar partes dos
  dados, porém exigiriam lógica adicional para relacionar conversas, importações
  e tabelas e para garantir atualizações consistentes.
- **Banco de dados com servidor, como PostgreSQL:** oferece recursos úteis para
  múltiplas pessoas e maior concorrência, mas adiciona operação e configuração
  desnecessárias para o escopo local atual.

DuckDB foi escolhido por combinar persistência em um único arquivo, integração
direta com Python e recursos adequados à análise dos dados tabulares da solução.

## Consequências

### Benefícios

- Conversas e dados podem ser recuperados depois de reiniciar a aplicação.
- Dados internos e dados importados podem ser relacionados e consultados no
  mesmo mecanismo de persistência.
- A distribuição e a execução local permanecem simples, sem um serviço de banco
  separado.
- Consultas analíticas sobre os CSVs podem aproveitar os recursos do DuckDB.

### Custos e cuidados

- Será necessário definir e evoluir uma estrutura para os dados internos.
- O arquivo do banco passa a exigir cuidados com acesso, retenção, cópia de
  segurança e informações sensíveis.
- A concorrência de escrita deverá ser controlada, especialmente por causa do
  modelo de execução e reexecução do Streamlit.
- Excluir ou corromper o arquivo pode causar perda de dados; mensagens e
  procedimentos de recuperação deverão ser considerados.
- Caso a solução evolua para múltiplas instâncias ou muitas pessoas simultâneas,
  a escolha de persistência deverá ser reavaliada.

## Relações

- Substitui somente a limitação de persistência em sessão descrita no
  [ADR 0008](0008-adotar-streamlit-com-interface-conversacional.md). As demais
  decisões dessa ADR permanecem válidas.
- Segue a separação de componentes e a proteção de informações definidas pelo
  [ADR 0007](0007-adotar-boas-praticas-de-engenharia.md).
- Apoia a integração entre agentes e dados exigida pelo
  [ADR 0006](0006-orientar-implementacao-pelos-criterios-do-desafio.md).
