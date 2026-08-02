# Instruções de UI — Interface conversacional (Streamlit)

Guia visual para implementar a interface descrita no plano `0001` com uma
estética próxima ao ChatGPT/Claude: neutra, compacta, sem cores saturadas.
Aplicar via `st.markdown(..., unsafe_allow_html=True)` com CSS customizado,
mantendo toda a lógica de estado, sessões e persistência já definida no plano.

## 1. Paleta e tokens

```css
--bg-sidebar: #F6F5F1;   /* fundo da barra lateral, off-white quente */
--bg-main: #FFFFFF;      /* fundo da área de conversa */
--border: #E4E2DC;       /* bordas sutis */
--border-strong: #D8D5CC;/* bordas de botões/inputs */
--text-primary: #23241F; /* texto principal, quase-preto quente */
--text-secondary: #6E6C64;
--text-tertiary: #9B988D;/* labels, legendas, placeholders */
--accent: #2F6F62;       /* verde-azulado, único acento de cor */
--accent-tint: #EDF2EF;  /* fundo do item ativo / ícone de estado vazio */
--accent-tint-strong: #1F4A40; /* texto do item ativo */
--danger: #B3492F;       /* ação destrutiva (excluir), terracota, nunca vermelho puro */
--danger-tint: #FBEEE9;
```

Fonte: **Public Sans** (Google Fonts, pesos 400/500/600/700) em toda a interface.
Sem serifas, sem negrito pesado em títulos grandes — o app inteiro usa tamanhos
moderados (nada de headings gigantes).

## 2. Layout geral

Duas colunas fixas: barra lateral (272px) + área principal (flex-1).
Usar `st.sidebar` nativo (permite redimensionamento por arraste) estilizado
via CSS para adotar `--bg-sidebar` e remover o padding/branding padrão do
Streamlit.

```
┌─────────────┬──────────────────────────────────────────┐
│ logo + nome │ título da conversa ativa            ⋯    │
│ + Nova conv.│──────────────────────────────────────────│
│ CONVERSAS   │                                          │
│  item ativo │       mensagens ou estado vazio          │
│  item       │                                          │
│  item       │──────────────────────────────────────────│
│  ...        │  [+]  campo de pergunta (desabilitado)  ➤ │
│ aviso público│  Somente arquivos CSV · em breve...      │
└─────────────┴──────────────────────────────────────────┘
```

## 3. Barra lateral

- **Cabeçalho**: quadrado 26×26px `border-radius:7px` com `background: var(--accent)`
  contendo um ícone monoline de documento (branco); ao lado, nome do app em
  14.5px/600, cor `--text-primary`. Sem logotipo colorido nem gradiente.
- **Botão "Nova conversa"**: botão outline (não preenchido, não vermelho),
  `border:1px solid var(--border-strong)`, fundo branco, ícone "+" 15px,
  texto 13.5px/500. Hover: fundo `#FBFAF8`, borda `#C7C3B8`. Largura total da
  sidebar.
- **Rótulo de seção "Conversas"**: 11px, uppercase, `letter-spacing:0.05em`,
  cor `--text-tertiary`, bem discreto — nunca um título grande.
- **Lista de conversas**: linhas compactas (`padding:8px`, sem card, sem
  borda), `border-radius:8px`. Título truncado em uma linha
  (`white-space:nowrap;overflow:hidden;text-overflow:ellipsis`).
  - Item ativo: fundo `--accent-tint`, texto `--accent-tint-strong`,
    peso 600.
  - Item inativo: fundo transparente, texto `--text-secondary`/peso 500;
    hover fundo `#EEECE6`.
  - Ícone de lixeira (18–22px) à direita de cada linha, opacidade 0.45 por
    padrão, 1.0 no hover do próprio ícone; clique abre diálogo de
    confirmação (não excluir diretamente).
- **Aviso de espaço público**: rodapé da sidebar, ícone de "i" circular +
  texto 11.5px cor `--text-tertiary`: "Espaço público — todas as pessoas
  veem e podem excluir estas conversas."

## 4. Cabeçalho da área principal

- Altura 58px, `border-bottom:1px solid #EEECE6`, padding horizontal 24px.
- Título da conversa ativa à esquerda, 14.5px/600 — nunca um `<h1>` grande.
- Botão de menu "⋯" (kebab) à direita, 30×30px, hover `#F2F0EA`. Ao clicar,
  abre um dropdown simples (posição absoluta, `box-shadow` suave) com um
  único item: **"Excluir conversa"** em `--danger`, hover `--danger-tint`.
- O dropdown substitui o botão "Excluir conversa" solto do protótipo antigo.

## 5. Diálogo de confirmação de exclusão

Modal centralizado sobre overlay `rgba(24,22,16,0.42)`:
- Card branco, `border-radius:14px`, padding 24px, largura ~380px.
- Título 16px/600: `Excluir "{título da conversa}"?`
- Corpo 13.5px cor `--text-secondary`: explicar que a conversa é pública,
  a exclusão afeta todas as pessoas e não pode ser desfeita (texto do plano
  0001, seção "Exclusão").
- Botões alinhados à direita: "Cancelar" (outline neutro) e "Excluir"
  (preenchido `--danger`, hover mais escuro).

Usar `st.dialog` do Streamlit (ou modal equivalente) para implementar esse
comportamento nativamente.

## 6. Área de mensagens

- Coluna central com `max-width:720px`, margin auto, padding `32px 24px`.
- **Mensagem do usuário**: alinhada à direita, bolha com fundo `#F0EFEA`,
  `border-radius:14px 14px 3px 14px`, texto 14.5px/1.55, `max-width:70%`.
  Se houver arquivo anexado, mostrar um chip acima da bolha (mesmo fundo,
  borda `--border`, ícone de documento + nome do arquivo).
- **Mensagem do assistente**: alinhada à esquerda, sem bolha — apenas um
  quadrado 24×24px `border-radius:6px` cor `--accent` como marcador visual,
  e o texto em `--text-primary`, 14.5px/1.6, `max-width:88%`.
- Scroll vertical independente nesta região; header e composer fixos.

## 7. Estado vazio (conversa sem mensagens)

Centralizado vertical e horizontalmente:
- Ícone (bolha de chat monoline) 20px dentro de um quadrado 40×40px
  `border-radius:10px`, fundo `--accent-tint`.
- Título 19px/600: "Comece uma nova análise".
- Subtexto 14px cor `--text-tertiary`, `max-width:380px`: "Em breve você
  poderá anexar arquivos CSV e fazer perguntas sobre os dados em linguagem
  natural."
- Nada de tipografia grande/pesada aqui — é um estado de espera, não um
  título de página.

## 8. Composer (rodapé)

Um único container em formato de pílula, não dois blocos separados:
- `border-radius:26px`, `border:1px solid var(--border)`, fundo
  `--bg-sidebar`, `padding:8px 10px 8px 14px`, `opacity:0.75` (estado
  desabilitado nesta etapa do plano).
- Da esquerda para a direita, tudo dentro do mesmo container:
  1. Botão circular 32×32px com ícone "+" — anexar CSV (desabilitado).
  2. Campo de texto transparente, sem borda, placeholder "Em breve:
     pergunte sobre seus dados..." (desabilitado).
  3. Botão circular 32×32px preenchido `#C9C6BC` com seta para cima —
     enviar (desabilitado).
- Legenda abaixo, centralizada, 11.5px cor `--text-tertiary`: "Somente
  arquivos CSV · anexos e envio serão ativados em uma etapa futura."
- Manter `max-width:720px` alinhado com a área de mensagens.

## 9. Responsividade

- Abaixo de ~768px: sidebar deve virar um painel recolhível (off-canvas ou
  `st.expander`), nunca sobrepor a área de conversa de forma cortada.
- Composer e mensagens mantêm padding lateral reduzido (16px) em telas
  estreitas.

## 10. O que não mudar

Este documento cobre apenas CSS/HTML/layout. Não alterar:
- lógica de criação/seleção/exclusão de sessões;
- persistência em DuckDB;
- estrutura de estado por conexão (`conexao_inicializada`,
  `conversa_ativa_id`);
- nenhum dos critérios de aceite do plano `0001`.
