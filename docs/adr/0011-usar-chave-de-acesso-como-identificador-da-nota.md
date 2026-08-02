# ADR 0011 — Usar a chave de acesso como identificador da nota fiscal

- **Estado:** aceita
- **Data:** 2 de agosto de 2026

## Contexto

Os arquivos de cabeçalhos e itens repetem atributos como ano, série e número,
mas somente a chave de acesso identifica de forma estável a mesma nota entre as
duas granularidades. Relacionar as tabelas por período cria junções
muitos-para-muitos, torna os totais incorretos e pode produzir bilhões de linhas
intermediárias.

Os arquivos recebidos também podem repetir integralmente uma linha de cabeçalho.
Essa repetição não representa outra nota, enquanto linhas diferentes com a mesma
chave representam uma inconsistência que não pode ser resolvida silenciosamente.

## Decisão

Quando um CSV contiver `CHAVE DE ACESSO`, a importação deverá:

- ler a coluna como texto desde o parser, preservando zeros à esquerda;
- normalizar seu nome para `CHAVE DE ACESSO` e exigir exatamente 44 dígitos em
  todas as linhas;
- tratar a chave como identificador único nos cabeçalhos;
- consolidar cabeçalhos integralmente iguais com a mesma chave e recusar
  registros conflitantes;
- tratar a chave repetida nos itens como referência à respectiva nota;
- criar índice único nos cabeçalhos e índice não único nos itens.

A presença da coluna de número do produto distingue tabelas de itens das tabelas
de cabeçalho. CSVs genéricos ou dicionários sem chave de acesso continuam sendo
importados sem essa transformação.

O agente deverá relacionar cabeçalhos e itens exclusivamente por `CHAVE DE
ACESSO`. Ano, período, número da nota e posição não são chaves de relacionamento.
Quando precisar apenas comparar totais independentes, deverá agregar cada
entidade antes de combinar os resultados.

## Alternativas consideradas

- **Relacionar por ano ou período:** rejeitada porque não identifica uma nota e
  produz junções muitos-para-muitos.
- **Relacionar por número da nota:** rejeitada porque o número pode se repetir
  entre séries, modelos e emitentes.
- **Manter duplicatas idênticas no cabeçalho:** rejeitada porque viola a
  unicidade e multiplica itens nas consultas.
- **Exigir a chave em todo CSV:** rejeitada para preservar dicionários de dados e
  outros conjuntos tabulares aceitos pela aplicação.

## Consequências

- Junções entre notas e itens passam a possuir uma relação determinística.
- Zeros à esquerda e os 44 dígitos da chave são preservados.
- O catálogo registra a quantidade processada de notas após a consolidação.
- Arquivos com chave inválida ou cabeçalhos conflitantes falham sem deixar
  tabela, original ou Parquet parcial.
- A integridade entre arquivos enviados separadamente continua sendo observada
  nas consultas; a importação independente de cada CSV não cria uma chave
  estrangeira física entre tabelas dinâmicas.

## Relações

- Complementa o [ADR 0009](0009-adotar-duckdb-para-persistencia-local.md).
- Mantém a importação por CSV do
  [ADR 0010](0010-aceitar-zip-com-csvs.md).

