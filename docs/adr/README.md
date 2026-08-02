# Decisões de Arquitetura

Este diretório reúne os Registros de Decisão de Arquitetura, conhecidos pela
sigla ADR (do inglês *Architecture Decision Record*). Cada registro explica uma
decisão importante do projeto, por que ela foi tomada e quais efeitos ela traz.

Os documentos são numerados para manter um histórico estável. Uma decisão que
deixar de valer não deve ser apagada: um novo ADR deve substituí-la e os dois
documentos devem indicar essa relação. Assim, pessoas técnicas e não técnicas
conseguem acompanhar a evolução do projeto e compreender as razões por trás do
código.

## Decisões registradas

| ADR | Decisão | Estado |
| --- | --- | --- |
| [0001](0001-adotar-portugues-brasileiro.md) | Adotar português brasileiro na documentação e no código próprio | Aceita |
| [0002](0002-documentar-artefatos-de-forma-didatica.md) | Documentar os artefatos de forma didática e acessível | Aceita |
| [0003](0003-adotar-langchain-e-langgraph.md) | Adotar LangChain e LangGraph para a solução com agentes | Aceita |
| [0004](0004-adotar-python.md) | Adotar Python como linguagem de programação | Aceita |
| [0005](0005-adotar-openai-com-claude-como-alternativa.md) | Adotar OpenAI como LLM principal e Claude como alternativa | Aceita |
| [0006](0006-orientar-implementacao-pelos-criterios-do-desafio.md) | Orientar toda implementação pelos critérios de avaliação do desafio | Aceita |
| [0007](0007-adotar-boas-praticas-de-engenharia.md) | Adotar boas práticas de engenharia na solução | Aceita |
| [0008](0008-adotar-streamlit-com-interface-conversacional.md) | Adotar Streamlit com uma experiência de usuário conversacional | Aceita |
| [0009](0009-adotar-duckdb-para-persistencia-local.md) | Adotar DuckDB para persistência local em arquivo | Aceita |
| [0010](0010-aceitar-zip-com-csvs.md) | Aceitar ZIP como contêiner de arquivos CSV | Aceita |
| [0011](0011-usar-chave-de-acesso-como-identificador-da-nota.md) | Usar a chave de acesso como identificador da nota fiscal | Aceita |

## Estrutura dos registros

Cada ADR contém:

- **Contexto:** o problema ou a necessidade que motivou a decisão;
- **Decisão:** o caminho escolhido e como ele será aplicado;
- **Alternativas consideradas:** outras opções avaliadas;
- **Consequências:** benefícios, custos e cuidados decorrentes da escolha.
