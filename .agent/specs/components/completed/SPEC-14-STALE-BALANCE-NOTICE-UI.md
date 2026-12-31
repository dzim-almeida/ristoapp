# UI 14 — Aviso de saldo desatualizado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (`shared/components`, Storybook) |
| Dependências | [UI 10](./SPEC-10-ALERT-INLINE-WARNING-UI.md) (`BaseAlert`) |
| Bloqueia     | Inventory 26 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 30 e 31; Figma "UI-14 - Aviso de saldo desatualizado (componente)" (`663:417`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.9 |

> **Revisão (2026-12-31), implementada ([acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) 266, P3):** os componentes `StaleBalance*` e `describeStaleBalance` foram removidos, sem uso desde 2026-12-03 e com texto que deixou de valer ([Sales 43](../../sales/completed/SPEC-43-CLEANUP-SALES.md)). As props `actions` do `BaseAlert` e `header-*` do `BaseTable` ficam.

**Revisões:**

- **Rev. 1 (2026-11-18, Inventory 26):** o `BaseTable` só aceitava texto no cabeçalho (`BaseTable.vue:83-84`); para o marcador ao lado de "SALDO" ganha o espaço opcional `header-{key}` (§6.7, caso 16).
- **Rev. 2 (2026-11-20, implementação):**
  - O lembrete usa o ícone `CircleAlert` do frame (`663:417`), não o triângulo padrão do tom `warning`.
  - O marcador passa `decorative` ao `BaseTooltip` (o `aria-label` já é o mesmo texto).
  - `needsReminder(state)` também é exportada por `stale-balance.ts` (lembrete e teste usam a mesma regra); o barrel exporta o tipo `StaleBalanceText`.
  - `index.test.ts`: o barrel passa de 49 para 53 exportações; o marcador entra na lista de componentes sem raiz própria (a raiz é o tooltip) e `describeStaleBalance` como função.
  - O frame desenha a legenda dentro do cartão de saldo; a spec a deixa fora do `BaseStatCard` (D3) e a decisão de onde montá-la fica com a Inventory 26.
  - Stories `Base/StaleBalance` (marcador, legenda e lembrete em cada estado) com axe sem violações. Revisão `code-review`: sem achados.

---

## 1. Objetivo

Blocos visuais que dizem quando as vendas foram lançadas pela última vez e que o saldo do estoque pode estar desatualizado. **Componentes de apresentação puros** (sem API, sem papel de usuário, sem importar de `features/`): quem os usa lê o estado das vendas e decide quem os vê (Inventory 26).

1. **`StaleBalanceMarker`**: ícone no cabeçalho "SALDO" da tabela, com tooltip.
2. **`StaleBalanceCaption`**: legenda sob o cartão de saldo do detalhe do insumo.
3. **`StaleBalanceReminder`**: lembrete de atraso (alerta âmbar com a ação "Lançar vendas").
4. **`describeStaleBalance`**: gera os textos dos três.

## 2. Escopo

**Dentro:** os três componentes, o texto, stories, testes e o espaço `actions` no `BaseAlert`.

**Fora:** buscar o estado (`GET /sales/status`) e decidir quem vê (Inventory 26; o aparelho da cozinha e o cozinheiro não veem nada, decisão 31); trocar o `PostingReminder` local da página de Vendas (Sales 10) por este componente (opcional, fora da série, §8).

## 3. Inventário do Figma

Folha `663:417` (lida em 2026-11-18): dois tons, atrasado (âmbar) e em dia (cinza); só para quem consulta o saldo e tem acesso às vendas.

| Bloco | Tom atrasado (âmbar) | Tom em dia (cinza) | Sem lançamento |
|-------|----------------------|--------------------|----------------|
| **Marcador** no cabeçalho `SALDO` (ícone de 12 px; `th` `#F8FAFC`, 11 px, semibold, caixa alta) e **tooltip** (`BaseTooltip`, fundo `#0F172A`, texto branco 12 px) | Ícone âmbar; tooltip "Vendas lançadas até 09/11 · há 9 dias" | Ícone cinza; tooltip "Vendas lançadas até 17/11 · ontem" | Ícone âmbar; tooltip "Nenhuma venda lançada ainda" |
| **Legenda** sob o cartão `SALDO ATUAL` (`19.000 g`, `BaseStatCard`): ícone 12 px e texto 12 px | "Vendas lançadas até 09/11 · há 9 dias" (âmbar `#B45309`, medium) | "Vendas lançadas até 17/11 · ontem" (cinza `#64748B`, regular) | "Nenhuma venda lançada ainda" (âmbar) |
| **Lembrete** (alerta âmbar, fundo `#FFFBEB`, borda `#FDE68A`, raio 12 px, ícone de 18 px, botão branco à direita) | Título "Última venda lançada há 9 dias"; texto "As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado."; botão "Lançar vendas" | — (em dia não há lembrete) | Título "Nenhuma venda lançada ainda"; texto "O saldo do estoque não considera as vendas. Lance o primeiro período para começar."; botão "Lançar vendas" |

**Quem vê o quê** (decisão 31): administrador vê marcador, legenda e lembrete; estoquista vê marcador e legenda, **não** o lembrete; cozinheiro e aparelho da cozinha não veem nada.

## 4. Arquivos afetados

Em `frontend/src/shared/components/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `StaleBalance/stale-balance.ts` | criar | Tipo `StaleBalanceState` e `describeStaleBalance` (§6.1) |
| `StaleBalance/StaleBalanceMarker.vue` | criar | Ícone e tooltip (§6.2) |
| `StaleBalance/StaleBalanceCaption.vue` | criar | Legenda (§6.3) |
| `StaleBalance/StaleBalanceReminder.vue` | criar | Lembrete (§6.4) |
| `StaleBalance/StaleBalance.stories.ts` | criar | Stories (caso 14) |
| `StaleBalance/stale-balance.test.ts` | criar | Casos 01 a 05 |
| `StaleBalance/StaleBalanceMarker.test.ts` | criar | Casos 06 a 08 |
| `StaleBalance/StaleBalanceCaption.test.ts` | criar | Casos 09 e 10 |
| `StaleBalance/StaleBalanceReminder.test.ts` | criar | Casos 11 e 12 |
| `BaseAlert/BaseAlert.vue` | alterar | Espaço `actions` à direita (§6.5) |
| `BaseTable/BaseTable.vue` | alterar | Espaço `header-{key}` no cabeçalho (§6.7) |
| `BaseTable/BaseTable.test.ts` | alterar | Caso 16 |
| `BaseAlert/BaseAlert.test.ts` | alterar | Caso 13 |
| `index.ts` | alterar | Exporta os três componentes e o tipo (§6.6) |
| `index.test.ts` | alterar | Os nomes novos na lista de exportações (§8) |
| `README.md` | alterar | Linha da pasta `StaleBalance/` (`AGENT.md` §5) |

Conferido no código (2026-11-18): `BaseAlert` tem tons `neutral`, `danger`, `success` e `warning` (âmbar: `border-amber-border bg-amber-soft text-amber`, `BaseAlert.vue:36`), `title`, `icon`, `live` e os espaços `default` e `badge`, **sem** espaço para ação à direita; o `warning` usa `TriangleAlert` de 18 px (`size-4.5`). `BaseTooltip` recebe `text` e o gatilho no espaço padrão, com `side`, `disabled` e `decorative`, e precisa do `BaseTooltipProvider` (já no `MainLayout`). `BaseStatCard` é um cartão de indicador sem espaço para legenda: a legenda é um bloco **abaixo** do cartão, montado por quem usa (Inventory 26). Token âmbar existe (`text-amber`, `bg-amber-soft`, `border-amber-border`); o cinza é `text-text-muted`. Componentes de `shared/` não importam de `features/`: recebem o estado por props, e o botão do lembrete é um espaço (slot) preenchido por quem usa.

## 5. API dos componentes

`StaleBalanceState`: `postedUntil: string | null` (`YYYY-MM-DD`, fim do período do último lançamento, `GET /sales/status`); `daysBehind: number | null` (hoje − `postedUntil`, nunca negativo); `overdue: boolean`. `StaleBalanceText`: `tone: 'late' | 'ok'`; `short` ("Vendas lançadas até 09/11 · há 9 dias"); `title` (título do lembrete); `body` (corpo do lembrete).

| Componente | Props | Espaços (slots) |
|------------|-------|-----------------|
| `StaleBalanceMarker` | `state: StaleBalanceState`, `side?: TooltipSide` (padrão `top`) | — |
| `StaleBalanceCaption` | `state: StaleBalanceState` | — |
| `StaleBalanceReminder` | `state: StaleBalanceState` | `actions` (o botão "Lançar vendas") |

## 6. Especificação técnica

### 6.1. `describeStaleBalance(state: StaleBalanceState): StaleBalanceText`

- `postedUntil === null`: `tone: 'late'`; `short`, `title` "Nenhuma venda lançada ainda"; `body` "O saldo do estoque não considera as vendas. Lance o primeiro período para começar.".
- Senão `relative` = "hoje" (0 dias), "ontem" (1) ou `há ${n} dias` (n ≥ 2); `short` = `Vendas lançadas até ${dd/mm} · ${relative}`; `title` = `Última venda lançada ${relative}`; `body` = `As vendas estão lançadas até ${dd/mm/aaaa}. Até lá, o saldo do estoque pode estar desatualizado.`; `tone` = `late` se `overdue`, senão `ok`.
- Datas lidas como `YYYY-MM-DD` **sem fuso** (separa a string; nunca `new Date(string)`).

### 6.2. `StaleBalanceMarker.vue`

`BaseTooltip` (`text = short`, `side`) em volta de um `span` focável (`tabindex="0"`, `role="img"`, `aria-label = short`) com o ícone `Clock` de 12 px (`aria-hidden`): `late` → `text-amber`; `ok` → `text-text-muted`. Tooltip por foco e mouse. Não desenha o texto "SALDO" (o cabeçalho é de quem usa).

### 6.3. `StaleBalanceCaption.vue`

Linha `flex items-center gap-1.5` com o ícone `Clock` de 12 px e o `short` em `text-xs`: `late` → `text-amber font-medium`; `ok` → `text-text-muted`. Sem `role` (texto estático).

### 6.4. `StaleBalanceReminder.vue`

`BaseAlert` com `tone="warning"`, `title = title` e o `body` no espaço padrão; o espaço `actions` vai para o `actions` do `BaseAlert`. Renderiza **só** quando `postedUntil === null` ou `overdue` (em dia, nada; o componente decide, para o consumidor não repetir a regra). Não é `live`.

### 6.5. `BaseAlert` — espaço `actions`

Espaço opcional `actions?()` depois do corpo, à direita: `<div v-if="$slots.actions" data-part="actions" class="ml-auto flex shrink-0 items-center self-center pl-3"><slot name="actions" /></div>`; abaixo de 640 px o alerta quebra a linha e a ação vai para baixo do texto (`flex-wrap`). Nenhum uso atual muda.

### 6.7. `BaseTable` — espaço `header-{key}`

No `<th>`, o rótulo vira o conteúdo padrão de `<slot :name="`header-${column.key}`" :column="column">`: `hideLabel` segue só para leitor de tela; sem o espaço o DOM é o de hoje. O marcador do saldo entra por `#header-stock` ao lado do texto (`flex items-center gap-1.5`, a cargo de quem usa).

### 6.6. Exportações

`index.ts`: `StaleBalanceMarker`, `StaleBalanceCaption`, `StaleBalanceReminder`, o tipo `StaleBalanceState` e `describeStaleBalance`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Componentes de apresentação puros, estado por props | `shared/` não importa de `features/` nem conhece papéis; `sales` e `inventory` leem o estado |
| D2 | O lembrete decide se renderiza | Uma regra só (`postedUntil` nulo ou `overdue`), sem repetir em cada tela |
| D3 | A legenda não faz parte do `BaseStatCard` | O cartão é de indicador (UI-05); a legenda é de quem monta o detalhe do insumo |
| D4 | Datas como texto `YYYY-MM-DD`, sem `Date` | Evita o deslocamento de fuso |
| D5 | Ícone `Clock` nos três | A folha usa um relógio neutro nos dois tons; o tom vem da cor |
| D6 | Espaço `actions` no `BaseAlert` | O frame tem o botão ao lado do texto; compatível com os usos atuais |

## 8. Ajustes em outras specs e regras

- **UI 10:** nota de revisão: `BaseAlert` ganha o espaço `actions` (UI 14) (feita: UI 10 Rev. 2).
- `index.test.ts`: acrescentar os quatro nomes novos à lista esperada (caso 15). `BaseAlert.test.ts` continua passando (espaço opcional).
- **Sales 10:** o `PostingReminder` local pode passar a usar o `StaleBalanceReminder` numa revisão futura; fora desta série.
- `docs/components/SUMMARY.md` e `CHANGELOG.md`: ao concluir.

## 9. Critérios de aceite

- [x] Os três componentes mostram os textos e os tons do §3 e usam `describeStaleBalance`.
- [x] O marcador tem tooltip por foco e por mouse e nome acessível; o lembrete não renderiza em dia.
- [x] `BaseAlert` aceita `actions` e `BaseTable` aceita `header-{key}` sem mudar nenhum uso atual.
- [x] Stories no tema claro (o único desenhado) com `axe` sem violações; nenhuma importação de `features/`.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `stale-balance.test.ts` | `{ postedUntil: '2026-11-09', daysBehind: 9, overdue: true }` | `short` "Vendas lançadas até 09/11 · há 9 dias"; `title` "Última venda lançada há 9 dias"; `body` com "09/11/2026"; `tone` `late` |
| 02 | `stale-balance.test.ts` | `{ '2026-11-17', 1, false }` | `short` "Vendas lançadas até 17/11 · ontem"; `tone` `ok` |
| 03 | `stale-balance.test.ts` | `daysBehind` 0 | "hoje" |
| 04 | `stale-balance.test.ts` | `{ null, null, false }` | "Nenhuma venda lançada ainda" nos três textos; `tone` `late` |
| 05 | `stale-balance.test.ts` | Data sem deslocamento de fuso (teste com `TZ` de oeste, `2026-11-09`) | "09/11" |
| 06 | `StaleBalanceMarker.test.ts` | Atrasado, em dia e sem lançamento | Classe `text-amber`, `text-text-muted` e `text-amber`; `aria-label` igual ao `short` |
| 07 | `StaleBalanceMarker.test.ts` | Foco no marcador | O tooltip abre com o texto |
| 08 | `StaleBalanceMarker.test.ts` | Teclado | O marcador é focável (`tabindex 0`) |
| 09 | `StaleBalanceCaption.test.ts` | Atrasado | Texto âmbar medium |
| 10 | `StaleBalanceCaption.test.ts` | Em dia e sem lançamento | Cinza regular; âmbar com "Nenhuma venda lançada ainda" |
| 11 | `StaleBalanceReminder.test.ts` | Atrasado e sem lançamento | `BaseAlert` `warning` com título e texto do §3; o espaço `actions` renderizado |
| 12 | `StaleBalanceReminder.test.ts` | Em dia | Não renderiza nada |
| 13 | `BaseAlert.test.ts` | Com e sem o espaço `actions` | Com: `data-part="actions"` à direita; sem: o DOM de antes |
| 14 | `StaleBalance.stories.ts` | Stories do marcador (3 estados), da legenda (3) e do lembrete (2) | `axe` sem violações |
| 15 | `index.test.ts` | Lista de exportações | Contém os quatro nomes novos |
| 16 | `BaseTable.test.ts` | Coluna com e sem o espaço `header-stock`; coluna `hideLabel` | Com: o conteúdo do espaço no `<th>`; sem: o rótulo como hoje; `hideLabel` continua `sr-only` |
