# ADR 0010 — Aceitar ZIP como contêiner de arquivos CSV

- **Estado:** aceita
- **Data:** 2 de agosto de 2026

## Contexto

A interface definida no ADR 0008 permitia enviar um ou mais CSVs diretamente.
O desafio também exige o envio de um ZIP com um ou mais CSVs e seu processamento
automático. O contêiner não representa um conjunto de dados consultável e, por
isso, não deve aparecer nem ser persistido como uma importação.

## Decisão

A interface aceitará `.csv` e `.zip`. Ao receber um ZIP, a camada de importações
o abrirá em memória, selecionará exclusivamente membros cuja extensão seja
`.csv`, sem distinção entre maiúsculas e minúsculas, e encaminhará cada membro ao
mesmo fluxo de validação, persistência e criação de tabela usado pelo upload
direto.

O ZIP não será gravado nem inserido no catálogo. Arquivos internos que não sejam
CSV serão ignorados. Um ZIP inválido ou sem CSV produzirá uma mensagem de erro
sem criar uma importação. A leitura de cada membro respeitará o limite de tamanho
já configurado para CSVs.

Esta decisão complementa o ADR 0008 e substitui a restrição do plano 0002 que
mantinha ZIP fora da nova interface.

## Consequências

- Um lote compactado produz um item de catálogo e uma tabela para cada CSV.
- Nomes, estados e erros apresentados pertencem aos CSVs internos, nunca ao ZIP.
- CSVs enviados diretamente continuam compatíveis com o fluxo existente.
- A expansão em memória evita caminhos arbitrários e a persistência temporária
  do contêiner, mas o limite por membro continua necessário contra conteúdo
  descompactado excessivo.

## Relações

- Complementa o [ADR 0008](0008-adotar-streamlit-com-interface-conversacional.md).
- Mantém a persistência por CSV definida no
  [ADR 0009](0009-adotar-duckdb-para-persistencia-local.md).
