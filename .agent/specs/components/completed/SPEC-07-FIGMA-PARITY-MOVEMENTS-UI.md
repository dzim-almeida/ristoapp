# UI-07 — Componentes no padrão do Figma de Movimentações

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | UI-05, UI-06, Transactions 09 |
| Bloqueia     | Transactions 10 (remodelação das telas de Movimentações) |
| Referência   | Documento de remodelação do usuário (2026-10-14); Figma `Movimentações (Light)` (`317-1186`, cards `317:1256` a `317:1327`) e `Entrada de Estoque` / `Saída de Estoque` (cartões de tipo `317:1015` a `317:1046` e `317:432` a `317:467`) ([`LINKS.md`](../../../docs/transactions/figma/LINKS.md)) |

> **Revisão 1 (2026-10-14) — implementação:** (1) O caso 03 confere a ordem (o botão "Fechar" é o primeiro elemento focável do painel): o jsdom não move o foco com Tab. (2) Os casos 08 e 09 passaram de primeira: o tamanho `default` e a navegação do grupo não mudaram. (3) O `suffix` do `BaseStatCard` passou de `text-sm` a `text-xs` (valor de 20 px); o teste da UI-05 revisão 6 foi ajustado. (4) A story `Tones` do `BaseStatCard` ganhou o tom `success` e a largura de 1.200 px (5 cards de 224 px, perto dos 228 px do Figma). (5) Conferido no Storybook contra o Figma pelo Figma MCP: cards (`317:1255`) com 227 × 90 px (o Figma tem 119 px com a linha "vs. ontem", adiada); cartões compactos (`317:1014`) com 202 × 58 px; alternador com texto longo dentro dos 320 px e com `title`; painel aberto com o foco nele, sem a dica, e a dica aparece ao passar o mouse. Axe sem violações em 7 stories.

> **Revisão 2 (2026-10-14) — Transactions 10:** `BaseStatCard` com `gap-2` entre o texto e o ícone (era `gap-4`): na fileira de Movimentações, "ESTORNOS REALIZADOS" saía cortado; com 8 px, os rótulos têm as larguras do Figma.

> **Revisão 3 (2026-10-26) — teste manual do usuário:** dois acréscimos opcionais, sem mudar o visual de quem já usa os componentes: (1) `BaseSegmentedControl` ganhou `tone` (`neutral` padrão; `brand` mostra a opção escolhida no fundo `primary-soft` com borda `primary`), usado só no seletor de tipo do estoque (Inventory 13). (2) `BaseOptionCard` ganhou `emphasis` (`soft` padrão; `strong` desenha a escolha com a borda sólida do tom, como os cartões compactos), usado nos cartões de tipo da ficha (Tech-spec 07). Testes nos dois componentes.

> **Revisão 4 (2026-11-19) — Sales 10:** `BaseStatCard` ganha a prop opcional `caption` (linha de 12 px sob o valor, 12 px de espaço), pedida pelos cartões de Vendas (Sales 10, frame `640:2`); decisão do usuário. Sem `caption`, o cartão não muda.

---

## 1. Objetivo

Levar aos componentes compartilhados o que a remodelação de Movimentações precisa para ficar igual ao Figma:
- o indicador com a tipografia do Figma;
- o cartão de opção compacto, com a seleção forte;
- o tom verde;
- o painel lateral que não abre a dica "Fechar" sozinho;
- o alternador que corta texto longo com "…".

As telas usam isso na Transactions 10.

## 2. Escopo

**Dentro do escopo**
- `BaseSegmentedControl`: texto longo cortado com "…" e completo ao passar o mouse (decisão do usuário, 2026-10-14).
- `BaseDrawer` (`variant="panel"`): o foco inicial vai para o painel, não para o botão de fechar; a dica "Fechar" não abre ao abrir o painel.
- `BaseIconTile`: tom `success` e aparências `soft` (fundo suave, sem borda, cantos de 8 px) e `solid` (fundo cheio, ícone branco).
- `BaseStatCard`: medidas e tipografia do Figma.
- `BaseOptionCardGroup` / `BaseOptionCard`: tamanho `compact` (ícone à esquerda, sem a marca redonda, seleção com borda de 2 px e ícone cheio) e tom `success`.

**Fora do escopo**
- Cores e ícones dos cards de Movimentações, cabeçalho e card de ajuda, organização do modal, atalhos, aviso amarelo: Transactions 10.
- Tamanho dos campos (`BaseInput`, `BaseSelect`): o Figma do modal usa 40 px e texto de 12 px; o app inteiro usa 44 px e 14 px (pergunta 3 da §12).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseSegmentedControl/BaseSegmentedControl.vue` | alterar | Corte com "…" e `title` (§6.1) |
| `frontend/src/shared/components/BaseDrawer/BaseDrawer.vue` | alterar | Foco inicial no painel (§6.2) |
| `frontend/src/shared/components/BaseIconTile/BaseIconTile.vue` | alterar | Tom `success`; prop `look` (§6.3) |
| `frontend/src/shared/components/BaseStatCard/BaseStatCard.vue` | alterar | Medidas do Figma (§6.4) |
| `frontend/src/shared/components/BaseOptionCardGroup/BaseOptionCardGroup.vue` | alterar | Prop `size` repassada pelo contexto (§6.5) |
| `frontend/src/shared/components/BaseOptionCardGroup/BaseOptionCard.vue` | alterar | Tamanho `compact`; tom `success` (§6.5) |
| `frontend/src/shared/components/BaseOptionCardGroup/option-card-context.ts` | alterar | `size` no contexto |
| Testes e stories dos cinco componentes | alterar | Casos da §11; stories novas (§7) |

**Quem mais usa** (conferido com `grep`):
- `BaseStatCard`: Visão Geral do estoque, detalhe do insumo, Movimentações e Equipe. A mudança vale para os quatro (pergunta 1 da §12).
- `BaseOptionCard`: papéis da Equipe (fica no tamanho atual) e tipos de Movimentações (passa ao `compact` na Transactions 10).
- `BaseIconTile`: `BaseAlert`, `BaseSectionHeader`, `BaseDialog`, `BaseConfirmDialog`, `ReversalHelpCard` e `ForbiddenView`. O `look` padrão é o atual: nenhum muda.
- `BaseDrawer` `panel`: modal "Nova Movimentação" e painel de detalhes. Os dois passam a abrir com o foco no painel.

## 4. Inventário do Figma

| Elemento | Figma | Token / componente |
|----------|-------|--------------------|
| Card de indicador | Borda 1 px slate-200/80, raio 12 px, padding 20 px + borda, sem sombra, fundo branco | `border-border/80`, `rounded-xl`, `p-5`, `bg-surface`; sai o `shadow-field` |
| Rótulo do indicador | Inter 11 px semibold, caixa alta, espaçamento 0,55 px, slate-500 | `text-2xs font-semibold uppercase tracking-wider text-text-muted` |
| Valor do indicador | Inter 20/28 bold, slate-900 | `text-xl font-bold text-text` |
| Ícone do indicador | Quadro de 32 px, raio 8 px, fundo suave do tom, sem borda, ícone de 16 px, no topo à direita | `BaseIconTile size="sm" look="soft"`, `items-start` |
| Cartão de tipo (não escolhido) | Fundo branco, borda 1 px slate-200, raio 12 px, padding 12 px, altura 56 px; ícone de 28 a 32 px em fundo suave à esquerda; título 12 px semibold slate-700; descrição 10 px slate-400 | `border-border`, `p-3`, `gap-2.5`; `BaseIconTile size="sm" look="soft"`; título `text-xs font-semibold text-text`; descrição `text-2xs text-text-muted` (slate-400 tem 2,6:1, abaixo do AA) |
| Cartão de tipo (escolhido) | Borda 2 px do tom (Entrada `#10b981`, Saída `#ef4444`), fundo suave do tom, ícone em quadro cheio com ícone branco, título e descrição na cor do tom | `border-2` + cor do tom; `bg-*-soft`; `BaseIconTile look="solid"`; texto `text-success-text` / `text-danger-text` |
| Grade dos tipos | 2 colunas, espaço de 8 px | `columns=2`, `gap-2` no `compact` |

## 5. Contrato consumido

Nenhum: só componentes.

## 6. Especificação técnica

### 6.1. `BaseSegmentedControl`

- Raiz com `max-w-full`: nunca passa da largura de quem a contém.
- Cada opção com `min-w-0 truncate` e `:title="option.label"`: um texto que não cabe termina em "…", e o nome inteiro aparece ao passar o mouse.
- Com `block`, as opções continuam dividindo a largura (`flex-1`).

### 6.2. `BaseDrawer` (`panel`)

- O `DialogContent` do `panel` ganha `tabindex="-1"` e trata o `@open-auto-focus`: `preventDefault()` e foco no próprio painel.
- O leitor de tela anuncia o título e a descrição, que já estão ligados por `aria-labelledby` e `aria-describedby`. O primeiro Tab leva ao botão de fechar.
- A dica do `BaseIconButton` continua abrindo ao passar o mouse e no foco pelo teclado (Tab). O que muda é que ela não abre mais sozinha quando o painel abre (pergunta 2 da §12).
- A variante `nav` (menu lateral) não muda: o foco já vai para o primeiro item do menu.

### 6.3. `BaseIconTile`

```ts
export type IconTileTone = 'brand' | 'neutral' | 'violet' | 'amber' | 'success'
export type IconTileLook = 'outline' | 'soft' | 'solid'
```

| `look` | Fundo | Borda | Raio | Ícone |
|--------|-------|-------|------|-------|
| `outline` (padrão, o de hoje) | suave do tom (`neutral`: branco) | do tom | `rounded-xl` | cor do tom |
| `soft` | suave do tom (`neutral`: `surface-subtle`) | nenhuma | `rounded-lg` | cor do tom (`neutral`: `text-body`) |
| `solid` | cor forte do tom (`brand`: `primary`; `success`: `success`; `violet`; `amber`; `neutral`: `text-body`) | nenhuma | `rounded-lg` | branco |

Tom `success`: `success-soft` / `success-border` / `success` (ícone `#10b981`, como o Figma; é decorativo, com o significado no texto ao lado).

### 6.4. `BaseStatCard`

```vue
<div class="flex h-full items-start justify-between gap-4 rounded-xl border border-border/80 bg-surface p-5">
  <dl class="flex min-w-0 flex-col gap-1">
    <dt class="truncate text-2xs font-semibold tracking-wider text-text-muted uppercase">{{ label }}</dt>
    <dd class="text-xl font-bold text-text tabular-nums">…</dd>
  </dl>
  <BaseIconTile :icon="icon" :tone="tone" size="sm" look="soft" />
</div>
```

As props não mudam; o `suffix` continua ao lado do valor (`text-xs`).

### 6.5. `BaseOptionCardGroup` / `BaseOptionCard` `compact`

**`BaseOptionCardGroup`:**
- Ganha `size?: 'default' | 'compact'` (padrão `default`), repassado pelo `OPTION_CARD_GROUP`.
- No `compact`, o espaço entre os cartões é `gap-2`, e as 2 colunas começam já no celular (`grid-cols-2`): são 4 cartões curtos.

**`BaseOptionCard` no `compact`:**
- Linha única com `items-center gap-2.5 p-3`: `BaseIconTile size="sm"` à esquerda e, ao lado, o título (`text-xs font-semibold`) com a descrição embaixo (`text-2xs`).
- Sem a marca redonda. O estado escolhido não depende só da cor: a borda passa a ter 2 px, e o ícone passa de suave a cheio. O `aria-checked` continua no item.
- Não escolhido: `border border-border bg-surface hover:border-border-strong`; ícone `look="soft"`; título `text-text`, descrição `text-text-muted`.
- Escolhido: `border-2` (padding reduzido em 1 px para o cartão não crescer); ícone `look="solid"`. Cores por tom:

| Tom | Borda | Fundo | Título e descrição |
|-----|-------|-------|--------------------|
| `success` | `border-success` | `bg-success-soft/70` | `text-success-text` |
| `brand` | `border-primary` | `bg-danger-soft` | título `text-text`, descrição `text-danger-text` |
| `violet` | `border-violet` | `bg-violet-soft` | `text-violet` |
| `amber` | `border-amber` | `bg-amber-soft` | `text-amber` |
| `neutral` | `border-text-body` | `bg-surface-muted` | `text-text` |

O tamanho `default` e o tom `success` no `default` seguem o padrão de hoje: o tom `success` entra nas tabelas `selectedTones` e `radioTones` com `success-border`, `success-soft` e `success`.

## 7. Stories

- `BaseSegmentedControl`: "Texto longo" ("Preço por Caixa de papelão com 24 unidades de 1 kg" / "Valor total das embalagens", numa largura de 320 px).
- `BaseDrawer`: a story do `panel` sem a dica aberta.
- `BaseIconTile`: as três aparências nos cinco tons.
- `BaseStatCard`: os quatro tons, com e sem `suffix`.
- `BaseOptionCardGroup`: "Compacto" com os quatro tipos de movimentação (Entrada `success`, Saída e Perda `brand`, Ajuste `violet`).

## 8. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Cartão compacto como `size` do grupo, não componente novo | O comportamento (teclado, desabilitado, grupo) é o mesmo; só muda o desenho |
| D2 | Descrição do cartão e rótulo do indicador em `text-muted` (slate-500), não slate-400 | Slate-400 em fundo branco tem 2,6:1, abaixo do AA para texto pequeno |
| D3 | Descrição do cartão escolhido de Saída em `text-danger-text` | O vermelho do Figma (`#dc2626`) sobre `#fef2f2` dá 4,4:1 em 10 a 11 px, abaixo do AA |
| D4 | `look` novo no `BaseIconTile`, com `outline` como padrão | Os usuários atuais (diálogos, alertas, cabeçalhos) não mudam |
| D5 | Sem marca redonda no `compact`; a borda de 2 px e o ícone cheio indicam a escolha | Como o Figma; o estado não fica só na cor |
| D6 | Foco inicial no próprio painel (`tabindex="-1"`) | Padrão de diálogo acessível: o leitor anuncia título e descrição, e nada abre sozinho |

## 9. Ajustes em outras specs

- **UI-05:** nota de revisão — "`BaseStatCard` com a tipografia do Figma de Movimentações (UI-07 §6.4); `BaseSegmentedControl` corta texto longo (UI-07 §6.1)."
- **UI-06:** nota de revisão — "`BaseDrawer` `panel` abre com o foco no painel (UI-07 §6.2)."
- **UI-04:** nota de revisão — "`BaseOptionCard` ganha o tamanho `compact` e o tom `success`; `BaseIconTile` ganha `look` e o tom `success` (UI-07)."

## 10. Critérios de aceite

- [x] Alternador com texto longo não passa da largura e mostra o texto inteiro no `title`.
- [x] Painel lateral abre sem a dica "Fechar"; a dica aparece ao passar o mouse.
- [x] Indicador, ícone e cartão compacto com as medidas da §4, conferidos no Storybook contra o Figma pelo Figma MCP (skill `design` §3).
- [x] Papéis da Equipe e ícones dos diálogos sem mudança visual.
- [x] Axe sem violações nas stories novas e alteradas.
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes.

## 11. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `BaseSegmentedControl.test.ts` | Opção com texto longo | Classe `truncate` e `title` com o texto inteiro; raiz com `max-w-full` |
| 02 | `BaseDrawer.test.ts` | `panel` aberto | `document.activeElement` é o `[role="dialog"]`; nenhum `[role="tooltip"]` no documento |
| 03 | `BaseDrawer.test.ts` | Tab depois de abrir | O foco vai para o botão "Fechar" |
| 04 | `BaseIconTile.test.ts` | `look` `soft` e `solid` no tom `success` | `bg-success-soft` sem borda e `rounded-lg`; `bg-success` com ícone `text-white` |
| 05 | `BaseIconTile.test.ts` | Sem `look` | Classes de hoje (`rounded-xl`, borda) |
| 06 | `BaseStatCard.test.ts` | Rótulo, valor e ícone | Rótulo `text-2xs uppercase`; valor `text-xl`; ícone `look="soft"` `size="sm"` |
| 07 | `BaseOptionCardGroup.test.ts` | Grupo `compact` com Entrada `success` escolhida | Sem `[data-part="mark"]`; cartão escolhido com `border-2 border-success`; ícone `bg-success` |
| 08 | `BaseOptionCardGroup.test.ts` | Grupo sem `size` | Marca redonda presente; desenho de hoje |
| 09 | `BaseOptionCardGroup.test.ts` | Setas no `compact` | Mesma navegação do `default` (escolhe o próximo, pula o desabilitado) |

## 12. Respostas do usuário (2026-10-14)

1. **`BaseStatCard` no app inteiro: sim**, nas quatro telas (Visão Geral, detalhe do insumo, Movimentações e Equipe). O tom verde (`success`) entra só em Movimentações; as outras telas mantêm os tons de hoje.
2. **Dica "Fechar":** aparece ao passar o mouse e no foco pelo Tab; nunca sozinha ao abrir o painel.
3. **Campos:** continuam com 44 px e texto de 14 px.
4. O corte com "…" (§6.1) é para o nome da embalagem no alternador de preço da Entrada (Transactions 09).
