# Guia visual — interface conversacional vigente

Este documento retrata a interface Streamlit executável. A identidade é neutra,
compacta e didática; as regras de negócio permanecem nos serviços.

## Estrutura

A tela usa barra lateral de 272 px e área principal. A barra reúne marca, criação,
seleção e exclusão confirmada de conversas, além do aviso de dados públicos. Em
telas estreitas, o comportamento recolhível nativo do Streamlit libera a área de
chat.

O cabeçalho mostra o título editável e o provedor persistido da conversa. A área
central possui histórico rolável, limitado antes do rodapé para não invadir os
controles. O rodapé reúne uma faixa horizontal rolável de cards de arquivos e um
composer em formato de pílula com upload múltiplo, pergunta e envio.

## Estados e conteúdo

- Sem arquivos: orienta a anexar CSVs; pergunta e envio ficam desabilitados.
- Importando: informa que os dados estão em preparação.
- Importação falha: mantém o card, destaca a falha e oferece nova tentativa.
- Dados prontos: sugere perguntas por totais, médias ou tendências e habilita o
  composer.
- Consultando: bloqueia novo envio e apresenta apenas etapas públicas reais.
- Erro: preserva a pergunta, não cria resposta do assistente e mostra orientação
  segura para tentar novamente.

Cada card pertence à conversa ativa e mostra nome, estado e, quando disponível,
linhas e colunas. O envio usa o progresso real exposto pelo uploader. A remoção
exige confirmação inline e também remove tabela, original e Parquet; o histórico
anterior permanece visível e as respostas seguintes usam o contexto atualizado.

## Mensagens e resultados

Perguntas usam uma bolha neutra à direita; respostas aparecem à esquerda em
Markdown. Tabelas ficam contidas na região rolável. Uma resposta pode combinar
texto e figura Plotly. A figura é associada por chave à conversa e à execução
mais recente, aparece após a resposta e é invalidada antes de uma nova pergunta.

Texto e tabelas Markdown são persistidos. Uma legenda discreta explica que o
gráfico não é reconstruído após reiniciar a aplicação.

## Composer e provedor

O botão `+` do composer abre o seletor, que aceita vários `.csv` e `.zip`
contendo CSVs. O campo orienta a anexar um CSV ou ZIP até
existir ao menos uma importação concluída e usa “Pergunte sobre seus dados...”
quando está pronto. Enter ou a seta enviam o formulário uma vez. Durante a
execução os dois controles de envio permanecem desabilitados.

O popover do cabeçalho oferece OpenAI e Anthropic Claude. Uma opção só é
habilitada quando chave e modelo estão configurados, e a troca afeta somente a
conversa ativa.

## Identidade e responsividade

Os tokens efetivos estão em `src/interface/pagina_chat.css`: branco e off-white
nos fundos, bordas suaves, texto quase preto, verde-azulado como acento e
terracota em ações destrutivas. A base clara também é declarada em
`.streamlit/config.toml`, para que componentes nativos mantenham contraste mesmo
quando o sistema ou o navegador utiliza o modo escuro. A fonte é Public Sans.
Abaixo de 768 px, a barra lateral é recolhível, os paddings diminuem e histórico
e composer ocupam a largura disponível sem rolagem horizontal da página.

## Limites

Não há autenticação: conversas e arquivos são públicos no servidor. Não existem
streaming de tokens, edição de mensagens, exportação nem persistência histórica
de figuras. O roteiro de estados e larguras a conferir está em
[roteiro-demonstracao.md](roteiro-demonstracao.md).
