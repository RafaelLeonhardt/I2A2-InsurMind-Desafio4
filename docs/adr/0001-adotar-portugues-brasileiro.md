# ADR 0001 — Adotar português brasileiro na documentação e no código próprio

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

O projeto será desenvolvido e consultado principalmente por pessoas que falam
português brasileiro. Usar o mesmo idioma na documentação e nos elementos do
código criados pela equipe reduz ambiguidades e facilita a participação de
pessoas com diferentes níveis de conhecimento técnico.

Bibliotecas externas possuem nomes definidos por seus autores. Traduzir esses
nomes impediria ou dificultaria seu uso e tornaria exemplos da documentação
oficial menos reconhecíveis.

## Decisão

Toda a documentação será escrita em português brasileiro. Nomes próprios do
projeto, como métodos, funções, classes e variáveis, também serão escritos em
português brasileiro e deverão expressar claramente sua finalidade.

Serão preservados os nomes originais exigidos pelas bibliotecas, pelos
frameworks, pela linguagem Python e por protocolos externos. Por exemplo, uma
chamada fornecida por uma biblioteca permanece com seu nome original, enquanto
uma função criada pelo projeto recebe um nome em português.

## Alternativas consideradas

- Escrever todo o projeto em inglês, seguindo a prática frequente da indústria.
- Manter a documentação em português e escrever todo o código em inglês.
- Permitir que cada pessoa escolha livremente o idioma, sem uma convenção comum.

Essas opções foram rejeitadas porque aumentariam a barreira de leitura para o
público principal ou criariam inconsistência entre partes do projeto.

## Consequências

### Benefícios

- A documentação e o código próprio ficam mais acessíveis ao público-alvo.
- Uma terminologia comum reduz dúvidas durante o desenvolvimento e a revisão.
- Pessoas não fluentes em inglês conseguem reconhecer mais facilmente a intenção
  dos componentes criados pela equipe.

### Custos e cuidados

- A equipe deverá distinguir nomes próprios do projeto de nomes obrigatórios de
  bibliotecas e da linguagem.
- Contribuições precisam ser revisadas também quanto à consistência do idioma.
- Termos técnicos sem tradução clara podem permanecer no idioma original, mas
  devem ser explicados na primeira ocorrência.

## Relações

- Complementada pelo [ADR 0002](0002-documentar-artefatos-de-forma-didatica.md),
  que define como tornar o conteúdo acessível a pessoas não técnicas.
