# ADR 0008 — Adotar Streamlit com uma experiência de usuário conversacional

- **Estado:** aceita
- **Data:** 1º de agosto de 2026

## Contexto

A aplicação será utilizada também por pessoas não técnicas. Essas pessoas
precisam carregar arquivos CSV, fazer perguntas sobre os dados e acompanhar as
respostas sem conhecer comandos, bancos de dados ou detalhes da arquitetura de
agentes.

Uma interface inspirada na experiência de uso do ChatGPT oferece um modelo de
interação já conhecido: a pessoa seleciona ou inicia uma conversa, escreve uma
pergunta em linguagem natural e recebe uma resposta no mesmo histórico. Esse
formato ajuda a demonstrar de maneira concreta como o agente utiliza os dados.

O desafio valoriza facilidade de uso e clareza, mas não exige uma interface
comercial sofisticada. A tecnologia escolhida deve permitir a criação rápida de
um protótipo didático e integrado ao restante da solução em Python.

## Decisão

Será utilizado **Streamlit** para construir a interface da aplicação. A
experiência será conversacional e inspirada no ChatGPT, sem a intenção de copiar
sua identidade visual ou reproduzir todas as suas funcionalidades.

A interface deverá oferecer:

- criação de uma nova conversa;
- visualização e seleção entre múltiplas conversas, inclusive após reiniciar a
  aplicação;
- histórico das perguntas e respostas de cada conversa;
- envio de um ou mais arquivos CSV;
- indicação clara dos arquivos associados à conversa;
- campo para perguntas em linguagem natural;
- apresentação das respostas do agente no contexto da conversa;
- estados visíveis de carregamento, sucesso, ausência de dados e erro;
- orientações breves para que uma pessoa não técnica consiga iniciar o uso.

Cada conversa terá seu próprio contexto lógico. O histórico, os arquivos
carregados e as referências aos dados de uma conversa não deverão ser misturados
com os de outra. Antes de responder, a aplicação deverá deixar claro quais dados
estão disponíveis no contexto selecionado.

As conversas, mensagens, importações e dados processados serão persistidos em
DuckDB conforme o [ADR 0009](0009-adotar-duckdb-para-persistencia-local.md). Ao
reiniciar a aplicação, a interface deverá recuperar as conversas existentes e
permitir que a pessoa continue utilizando seus respectivos históricos e dados.
A interface deverá distinguir claramente dados já persistidos de operações que
ainda estejam em processamento ou tenham falhado.

## Experiência principal de uso

O caminho esperado será:

1. A pessoa inicia a aplicação, que recupera as conversas persistidas, e vê uma
   orientação curta sobre sua finalidade.
2. Ela cria uma conversa ou seleciona uma conversa recuperada.
3. Ela envia os arquivos CSV que deseja consultar.
4. A aplicação valida e processa os arquivos, informando o resultado.
5. A pessoa escreve uma pergunta em linguagem natural.
6. O agente consulta os dados associados à conversa.
7. A resposta é apresentada no histórico, junto da pergunta correspondente.
8. A pessoa pode continuar o assunto ou iniciar outra conversa independente.

Esse fluxo deverá ser demonstrável sem que a pessoa usuária precise conhecer a
implementação interna.

## Separação de responsabilidades

O Streamlit será responsável somente pela interação com a pessoa usuária e pela
apresentação do estado da aplicação. A interface não deverá concentrar regras de
persistência, processamento de dados ou decisão do agente.

- a camada de interface encaminhará arquivos e perguntas;
- a camada de persistência armazenará e recuperará conversas, mensagens,
  importações e dados processados;
- o processamento de dados validará, transformará e disponibilizará os CSVs;
- o agente decidirá quais ferramentas utilizar para responder;
- as ferramentas executarão operações específicas sobre os dados;
- a interface apresentará resultados e erros em linguagem compreensível.

Essa separação permitirá testar o comportamento central sem depender da tela e
trocar a interface no futuro sem reescrever toda a solução.

## Acessibilidade para pessoas não técnicas

Textos da interface deverão evitar jargões desnecessários. Quando um termo
técnico for indispensável, ele deverá ser explicado de forma breve. Mensagens de
erro deverão informar o que aconteceu e, quando possível, como corrigir o
problema.

A interface deverá apresentar exemplos de perguntas e indicar limitações
relevantes, como a necessidade de carregar dados antes de consultá-los. Nomes de
arquivos e informações básicas do conjunto carregado ajudarão a pessoa a
confirmar que está consultando o conteúdo correto.

## Alternativas consideradas

- **Gradio:** permite criar rapidamente interfaces para aplicações de
  inteligência artificial, incluindo experiências conversacionais.
- **Aplicação web própria:** uma interface separada em tecnologias como React ou
  Vue ofereceria maior controle visual, mas exigiria mais código, integração e
  conhecimento especializado.
- **Jupyter Notebook:** seria útil para exploração técnica, mas menos adequado a
  uma experiência simples para pessoas não técnicas.
- **Interface de linha de comando:** teria implementação direta, porém exigiria
  familiaridade com terminal e tornaria o envio de arquivos menos intuitivo.

Streamlit foi escolhido por sua integração direta com Python, seus componentes
para chat e envio de arquivos e sua adequação à construção rápida de um
protótipo didático.

## Consequências

### Benefícios

- Pessoas não técnicas encontram um formato de interação familiar.
- O histórico ajuda a compreender a relação entre perguntas, contexto e
  respostas.
- Conversas e dados podem ser retomados depois que a aplicação é reiniciada.
- O envio de CSVs e a consulta dos dados acontecem em um único ambiente.
- A implementação permanece no ecossistema Python adotado pelo projeto.
- A demonstração dos critérios do desafio se torna mais simples e visual.

### Custos e cuidados

- O modelo de reexecução do Streamlit exige cuidado na administração do estado
  apresentado na interface e em sua sincronização com o banco de dados.
- Conversas deverão possuir identificadores próprios para impedir mistura de
  históricos e dados.
- Arquivos grandes ou numerosas conversas podem consumir memória e espaço em
  disco; limites e mensagens apropriadas poderão ser necessários.
- Conteúdo dos arquivos não deverá ser exibido ou registrado sem necessidade.
- Uma experiência inspirada no ChatGPT não significa reproduzir recursos de uma
  plataforma comercial nem tornar o protótipo pronto para produção.
- A persistência local não equivale a uma solução para múltiplas pessoas.
  Autenticação e compartilhamento ficam fora do escopo inicial.

## Relações

- Utiliza a linguagem definida pelo [ADR 0004](0004-adotar-python.md).
- Deve cumprir os critérios de facilidade de uso e integração com dados do
  [ADR 0006](0006-orientar-implementacao-pelos-criterios-do-desafio.md).
- Aplica a separação entre interface, agentes, ferramentas e dados estabelecida
  pelo [ADR 0007](0007-adotar-boas-praticas-de-engenharia.md).
- Apresenta e recupera os dados persistidos conforme o
  [ADR 0009](0009-adotar-duckdb-para-persistencia-local.md).
