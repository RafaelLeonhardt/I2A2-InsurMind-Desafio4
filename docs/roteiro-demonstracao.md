# Roteiro de demonstração e verificação manual

## Demonstração curta

1. Inicie com `streamlit run app.py` e mostre que uma conversa é selecionada ou
   criada sem duplicação.
2. Anexe dois CSVs relacionados. Aponte nome, linhas, colunas e o isolamento na
   conversa ativa.
3. Pergunte por um total que exija junção e agregação. Mostre as etapas públicas,
   a resposta em Markdown e a persistência do histórico.
4. Peça o mesmo agrupamento em gráfico. Explique que a figura da execução é
   transitória, enquanto o texto permanece.
5. Troque de conversa e mostre arquivos, histórico, provedor e figuras distintos.
6. Mostre em `docs/arquitetura.md` onde ficam o ciclo ReAct, o validador SQL e o
   único acesso ao DuckDB.

## Matriz de verificação

Registre data, ambiente e resultado ao executar a rodada de aceite. Cenários de
provedor exigem credenciais fictícias não bastam; use chaves válidas somente no
`.env` local.

| Cenário | Resultado esperado |
| --- | --- |
| Primeira abertura | conversa selecionada e orientação para anexar CSV |
| Sem CSV | composer desabilitado |
| CSV válido | chip concluído com linhas e colunas; composer habilitado |
| CSV inválido | chip de falha com mensagem corrigível; sem resposta falsa |
| Lote parcial | sucessos e falhas permanecem visíveis no mesmo contexto |
| Enter e botão | um único envio e indicador de atividade |
| Texto e tabela | Markdown legível e contido no histórico |
| Gráfico combinado | texto persistido e figura logo após a execução atual |
| Nova pergunta falha | figura anterior não reaparece sob a pergunta nova |
| Troca de conversa | histórico, arquivos, provedor, avisos e figuras isolados |
| Exclusão | confirmação e seleção válida após remover conversa ou arquivo |
| Reinício | histórico recuperado e figuras não reconstruídas |
| Tela estreita | sidebar recolhível, composer utilizável e conteúdo sem corte |
| OpenAI e Claude | mesma disciplina de ferramentas, sem fallback silencioso |
| Falha de provedor | mensagem pública sem segredo ou detalhe interno |

Além do fluxo visual, execute `pytest`. A suíte padrão deve passar sem rede e sem
credenciais reais.
