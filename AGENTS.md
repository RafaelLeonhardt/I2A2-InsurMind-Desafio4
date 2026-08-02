# AGENTS.md

Este arquivo fornece orientações específicas do projeto para o Codex ao trabalhar neste repositório.

## Projeto

Desafio 4 (curso I2A2): uma aplicação Streamlit que permite ao usuário enviar
um arquivo ZIP com CSVs de notas fiscais — uma tabela de cabeçalhos, uma tabela
de itens e, opcionalmente, um dicionário de dados — e fazer perguntas sobre eles
em linguagem natural. O critério de avaliação é a arquitetura do agente e o uso
correto das ferramentas, não o refinamento visual. Consulte o [README.md](README.md)
para conhecer a justificativa completa da stack.

## Fontes de verdade e precedência

- As ADRs aceitas em `docs/adr/` registram as decisões arquiteturais vigentes e
  devem orientar as alterações de código e documentação.
- Decisões arquiteturais novas ou incompatíveis com uma ADR aceita exigem uma
  nova ADR que substitua ou complemente a anterior. Não apague ADRs antigas.
- Os arquivos em `docs/planos/` descrevem trabalho futuro. Uma estrutura marcada
  como planejada não deve ser tratada como implementada nem prevalecer sobre o
  código atual até que o plano seja executado.
- O `README.md` deve refletir o comportamento executável atual e oferecer a visão
  inicial para quem utiliza ou estuda o projeto.
- Quando código, README, plano e ADR divergirem, preserve o comportamento atual,
  identifique explicitamente a divergência e solicite uma decisão antes de
  realizar uma mudança arquitetural ou de comportamento.

## Comandos

```bash
# configuração inicial
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # depois, defina OPENAI_API_KEY

# executar a aplicação
streamlit run app.py

# testes
pytest                          # suíte completa
pytest tests/test_ingest.py -v  # um único arquivo
pytest tests/test_ingest.py::test_ingest_zip_registers_table  # um único teste
```

Ainda não há ferramentas de lint ou formatação configuradas.

## Arquitetura

Fluxo de dados: **ZIP enviado → `src/data/ingest.py` → `src/data/store.py` (DuckDB) → `src/agent/graph.py` (agente LangGraph) → `app.py` (interface de chat do Streamlit)**.

- `src/data/ingest.py` — extrai os CSVs do ZIP enviado e os encaminha ao
  armazenamento. Cada CSV se torna uma tabela, inclusive o dicionário de dados,
  quando presente. Os nomes das tabelas são derivados do nome de arquivo por
  meio de slugificação (letras minúsculas e caracteres não alfanuméricos
  substituídos por `_`).
- `src/data/store.py` — `DuckDBStore` encapsula uma conexão com o DuckDB. O
  registro de um dataframe cria uma tabela no DuckDB, consultada pelo agente, e
  grava uma cópia em Parquet em `data/processed/`. Este é o único local que
  acessa o DuckDB diretamente. Os nomes de tabela criados aqui são exatamente os
  que a ferramenta SQL do agente encontra por meio de `list_tables` e
  `describe_table`.
- `src/agent/tools.py` — `build_tools(store, figures)` é uma fábrica, não uma
  lista estática: as ferramentas capturam o `DuckDBStore` fornecido pelo chamador
  e uma lista `figures`. Isso é necessário porque as ferramentas do LangChain só
  podem retornar texto ao LLM, mas `plot_data` precisa entregar uma figura Plotly
  ao Streamlit. Para isso, adiciona a figura a `figures` como efeito colateral em
  vez de retorná-la. O `app.py` lê `figures` após a execução do grafo para
  renderizar os gráficos. Preserve esse padrão ao adicionar ferramentas que
  produzam saídas que não sejam texto.
- `src/agent/graph.py` — constrói o agente por meio de
  `langgraph.prebuilt.create_react_agent`, em vez de implementar o grafo
  manualmente. A função `ask()` é o único ponto de entrada chamado pela interface
  e cria uma nova lista `figures` para cada pergunta.
- `app.py` — gerencia o estado da sessão do Streamlit
  (`st.session_state.history`) e o `DuckDBStore` armazenado em cache
  (`@st.cache_resource`, uma instância por processo do servidor, compartilhada
  entre reexecuções). O arquivo nunca acessa o DuckDB diretamente; utiliza apenas
  `ingest_zip` e `ask`.

Os dados de execução (`data/raw/`, `data/processed/` e `*.duckdb`) são ignorados
pelo Git. Eles são derivados dos arquivos enviados pelo usuário em cada sessão e
não fazem parte do código-fonte.

## Organização de arquivos e módulos

- Organize o código por responsabilidade de domínio, mantendo a separação entre
  interface, agentes, ferramentas e processamento ou persistência de dados.
- Mantenha `app.py` como ponto de entrada e composição da aplicação Streamlit.
  Ele pode coordenar a interface, mas não deve conter SQL, regras de persistência,
  transformação de dados ou decisões internas do agente.
- Mantenha em `src/agent/` a coordenação do agente, seus prompts e as ferramentas
  que ele pode acionar:
  - `graph.py` constrói e executa o fluxo do agente;
  - `prompts.py` concentra as instruções enviadas ao modelo;
  - `tools.py` define as operações disponíveis ao agente.
- Mantenha em `src/data/` a ingestão, transformação, persistência e consulta dos
  dados. O acesso direto ao DuckDB deve permanecer encapsulado nessa camada.
- Mantenha configurações compartilhadas em `src/config.py`, obtendo credenciais e
  opções variáveis do ambiente. Não espalhe leitura de variáveis de ambiente
  pelos módulos de domínio.
- Coloque testes automatizados em `tests/`, com nomes `test_*.py`, próximos em
  responsabilidade ao comportamento testado. Novos módulos relevantes devem ter
  testes correspondentes sem depender da interface Streamlit quando a regra puder
  ser testada isoladamente.
- Use `docs/adr/` exclusivamente para decisões arquiteturais duráveis e
  `docs/planos/` para escopo, etapas e critérios de aceite de implementações
  futuras.
- Ao implementar o plano de múltiplas conversas, use a organização proposta no
  plano como direção, não como obrigação mecânica: `src/interface/` deve cuidar
  da apresentação e do estado transitório, `src/conversas/` das regras de
  conversas e `src/data/` dos repositórios e transações. Crie um arquivo apenas
  quando ele representar uma responsabilidade real.
- Evite módulos genéricos como `utils.py`, `helpers.py` ou `common.py` quando
  houver um nome de domínio mais preciso. Não fragmente funções pequenas entre
  vários arquivos sem ganho claro de responsabilidade, teste ou compreensão.
- Dados gerados em execução, bancos locais, caches, arquivos processados e
  credenciais não pertencem aos módulos de código-fonte nem devem ser
  versionados.

## Convenções

- Escreva documentação, textos da interface e novos nomes próprios do projeto em
  português brasileiro. Preserve nomes impostos por Python, bibliotecas,
  frameworks e protocolos externos.
- Ao alterar código próprio já nomeado em inglês, não faça uma renomeação ampla e
  incidental. Preserve compatibilidade e realize a migração de nomes somente
  quando ela fizer parte explícita do escopo da alteração.
- Use funções pequenas, nomes que expressem finalidade e anotações de tipo quando
  elas tornarem claros os contratos de entrada e saída.
- Documente cada artefato de forma proporcional à sua complexidade: explique sua
  finalidade, entradas, resultados, forma de uso e limitações relevantes.
  Atualize a documentação na mesma alteração que modificar o comportamento.
- Use comentários para explicar decisões, restrições ou comportamentos não
  evidentes; não repita em prosa aquilo que o código já expressa claramente.
- Trate entradas inválidas e falhas esperadas com mensagens úteis. Não apresente
  erros de consulta, ferramenta ou LLM como respostas corretas e não silencie
  falhas relevantes.
- Nunca grave chaves, tokens, senhas ou outros segredos no código, na
  documentação, em testes, exemplos ou logs. Use variáveis de ambiente e mantenha
  apenas valores fictícios em `.env.example`.
- Novas tabelas devem sempre ser nomeadas por meio de `_slugify`, em `ingest.py`.
  Não fixe nomes de tabela diretamente em outros locais; descubra-os por meio de
  `store.list_tables()`.
- O prompt de sistema do agente (`src/agent/prompts.py`) determina que o esquema
  seja inspecionado antes da escrita de SQL e que números nunca sejam presumidos.
  Ao adicionar ferramentas, preserve essa disciplina: faça os cálculos por meio
  de `run_sql_query` e não permita que o LLM invente resultados.
- `OPENAI_MODEL` pode ser configurado pelo arquivo `.env` e tem `gpt-5.6-luna`
  como valor padrão. Não fixe um nome de modelo diretamente no código ao
  adicionar chamadas ao LLM.
- OpenAI é o provedor principal de LLM. Anthropic Claude é o provedor
  secundário e utiliza `ANTHROPIC_API_KEY` e `ANTHROPIC_MODEL` quando essa
  alternativa for habilitada.

## Verificação das alterações

- Execute os testes relacionados aos módulos alterados e, quando possível, a
  suíte completa com `pytest`.
- Para mudanças na ingestão ou persistência, verifique casos de arquivos ausentes,
  vazios, incompatíveis ou corrompidos e evite estados parciais no DuckDB.
- Para mudanças no agente, teste perguntas representativas, uso correto das
  ferramentas, consulta do esquema antes do SQL e respostas quando os dados forem
  insuficientes.
- Para mudanças na interface, confirme manualmente o caminho principal, os
  estados vazio, carregando, sucesso e erro e a clareza das mensagens para pessoas
  não técnicas.
- Antes de concluir, confirme que a separação de responsabilidades continua clara,
  que a documentação afetada foi atualizada e que nenhum dado sensível foi
  incluído.
