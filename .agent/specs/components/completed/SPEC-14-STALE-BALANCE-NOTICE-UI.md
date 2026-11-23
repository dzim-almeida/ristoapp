# UI 14 — Aviso de saldo desatualizado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (`shared/components`, Storybook) |
| Dependências | [UI 10](./SPEC-10-ALERT-INLINE-WARNING-UI.md) (`BaseAlert`) |
| Bloqueia     | Inventory 26 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 30 e 31; Figma "UI-14 - Aviso de saldo desatualizado (componente)" (`663:417`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.9 |

> **Revisão 1 (2026-11-18) — cabeçalho com marcador (Inventory 26):** o `BaseTable` só aceita texto no cabeçalho (`BaseTable.vue:83-84`); para o marcador ao lado de "SALDO" ele ganha o espaço opcional `header-{key}` (§6.7 e caso 16).

> **Revisão 2 (2026-11-20) — implementação:** (1) O lembrete usa o ícone `CircleAlert` do frame (`663:417`), não o triângulo padrão do tom `warning`. (2) O marcador passa `decorative` ao `BaseTooltip`: o `aria-label` já é o mesmo texto, sem repetir por `aria-describedby`. (3) `needsReminder(state)` também é exportada por `stale-balance.ts` (o lembrete e o teste usam a mesma regra); o barrel exporta ainda o tipo `StaleBalanceText`. (4) `index.test.ts`: o barrel passa de 49 para 53 exportações; o marcador entra na lista de componentes sem raiz própria (a raiz é o tooltip) e `describeStaleBalance` como função. (5) O frame desenha a legenda dentro do cartão de saldo; a spec a deixa fora do `BaseStatCard` (D3) e a decisão de onde montá-la fica com a Inventory 26. (6) Stories `Base/StaleBalance` (marcador, legenda e lembrete em cada estado) com axe sem violações. (7) Revisão `code-review`: sem achados.

---

## 1. Objetivo

Os blocos visuais que dizem quando as vendas foram lançadas pela última vez e que, por isso, o saldo do estoque pode estar desatualizado. São **componentes de apresentação puros** (sem chamada de API, sem papel de usuário, sem importar de `features/`): quem os usa lê o estado das vendas e decide quem os vê (Inventory 26).

1. **`StaleBalanceMarker`**: ícone no cabeçalho "SALDO" da tabela, com tooltip;
2. **`StaleBalanceCaption`**: legenda sob o cartão de saldo do detalhe do insumo;
3. **`StaleBalanceReminder`**: lembrete de atraso (alerta âmbar com a ação "Lançar vendas");
4. a função **`describeStaleBalance`** que gera os textos dos três.

## 2. Escopo

**Dentro do escopo**
- Os três componentes, o texto, as stories, os testes e o espaço `actions` no `BaseAlert`.

**Fora do escopo**
- Buscar o estado (`GET /sales/status`) e decidir quem vê: Inventory 26. O aparelho da cozinha e o cozinheiro não veem nada (decisão 31): a regra é de quem usa.
- Trocar o alerta local da página de Vendas (`PostingReminder`, Sales 10) por este componente: opcional, fora da série (§8).

## 3. Inventário do Figma

Folha do componente `663:417` (lida em 2026-11-18). "Dois tons: atrasado (âmbar) e em dia (cinza). Aparece só para quem consulta o saldo e tem acesso às vendas. O cozinheiro e o aparelho da cozinha não veem nada."

| Bloco | Tom atrasado (âmbar) | Tom em dia (cinza) | Sem lançamento |
|-------|----------------------|--------------------|----------------|
| **Marcador** no cabeçalho `SALDO` (ícone de 12 px; `th` de fundo `#F8FAFC`, 11 px, semibold, caixa alta) e **tooltip** (`BaseTooltip`, fundo `#0F172A`, texto branco 12 px) | Ícone âmbar; tooltip "Vendas lançadas até 09/11 · há 9 dias" | Ícone cinza; tooltip "Vendas lançadas até 17/11 · ontem" | Ícone âmbar; tooltip "Nenhuma venda lançada ainda" |
| **Legenda** sob o cartão `SALDO ATUAL` (`19.000 g`, `BaseStatCard`): ícone 12 px e texto de 12 px | "Vendas lançadas até 09/11 · há 9 dias" (âmbar `#B45309`, medium) | "Vendas lançadas até 17/11 · ontem" (cinza `#64748B`, regular) | "Nenhuma venda lançada ainda" (âmbar) |
| **Lembrete** (alerta âmbar, fundo `#FFFBEB`, borda `#FDE68A`, raio 12 px, ícone de 18 px, botão branco à direita) | Título "Última venda lançada há 9 dias"; texto "As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado."; botão "Lançar vendas" | — (em dia não há lembrete) | Título "Nenhuma venda lançada ainda"; texto "O saldo do estoque não considera as vendas. Lance o primeiro período para começar."; botão "Lançar vendas" |

Quem vê o quê (tabela da folha, "ACORDO, DECISÃO 31"): administrador vê marcador, legenda e lembrete; estoquista vê marcador e legenda, **não** o lembrete; cozinheiro e aparelho da cozinha não veem nada.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/StaleBalance/stale-balance.ts` | criar | Tipo `StaleBalanceState` e `describeStaleBalance` (§6.1) |
| `frontend/src/shared/components/StaleBalance/StaleBalanceMarker.vue` | criar | Ícone e tooltip (§6.2) |
| `frontend/src/shared/components/StaleBalance/StaleBalanceCaption.vue` | criar | Legenda (§6.3) |
| `frontend/src/shared/components/StaleBalance/StaleBalanceReminder.vue` | criar | Lembrete (§6.4) |
| `frontend/src/shared/components/StaleBalance/StaleBalance.stories.ts` | criar | Stories (caso 14) |
| `frontend/src/shared/components/StaleBalance/stale-balance.test.ts` | criar | Casos 01 a 05 |
| `frontend/src/shared/components/StaleBalance/StaleBalanceMarker.test.ts` | criar | Casos 06 a 08 |
| `frontend/src/shared/components/StaleBalance/StaleBalanceCaption.test.ts` | criar | Casos 09 e 10 |
| `frontend/src/shared/components/StaleBalance/StaleBalanceReminder.test.ts` | criar | Casos 11 e 12 |
| `frontend/src/shared/components/BaseAlert/BaseAlert.vue` | alterar | Espaço `actions` à direita (§6.5) |
| `frontend/src/shared/components/BaseTable/BaseTable.vue` | alterar | Espaço `header-{key}` no cabeçalho (§6.7) |
| `frontend/src/shared/components/BaseTable/BaseTable.test.ts` | alterar | Caso 16 |
| `frontend/src/shared/components/BaseAlert/BaseAlert.test.ts` | alterar | Caso 13 |
| `frontend/src/shared/components/index.ts` | alterar | Exporta os três componentes e o tipo (§6.6) |
| `frontend/src/shared/components/index.test.ts` | alterar | Os nomes novos na lista de exportações (§8) |
| `frontend/src/shared/components/README.md` | alterar | Linha da pasta `StaleBalance/` (`AGENT.md` §5) |

Conferido no código (2026-11-18):
- `BaseAlert` tem tons `neutral`, `danger`, `success` e `warning` (âmbar: `border-amber-border bg-amber-soft text-amber`, `BaseAlert.vue:36`), `title`, `icon`, `live` e os espaços `default` e `badge`; **não** tem espaço para uma ação à direita (o frame tem o botão "Lançar vendas" ao lado do texto). O `warning` já usa o ícone `TriangleAlert` de 18 px (`size-4.5`).
- `BaseTooltip` recebe `text` e o gatilho no espaço padrão, com `side`, `disabled` e `decorative`; precisa do `BaseTooltipProvider` no app (já existe no `MainLayout`).
- `BaseStatCard` (`label`, `value`, `icon`, `suffix`, `loading`) é um cartão de indicador sem espaço para legenda: a legenda é um bloco **abaixo** do cartão, montado por quem usa (Inventory 26), não parte do `BaseStatCard`.
- O token âmbar existe (`text-amber`, `bg-amber-soft`, `border-amber-border`); o cinza é `text-text-muted`.
- `index.test.ts` confere a lista de exportações de `shared/components/index.ts`.
- Os componentes de `shared/` não importam de `features/` (regra do frontend): por isso recebem o estado por props, e o botão do lembrete é um espaço (slot) preenchido por quem usa.

## 5. API dos componentes

```ts
// stale-balance.ts
export interface StaleBalanceState {
  postedUntil: string | null // YYYY-MM-DD, the period end of the last posting (GET /sales/status)
  daysBehind: number | null // today - postedUntil, never negative
  overdue: boolean
}

export interface StaleBalanceText {
  tone: 'late' | 'ok'
  short: string // "Vendas lançadas até 09/11 · há 9 dias"
  title: string // reminder title
  body: string // reminder body
}
```

| Componente | Props | Espaços (slots) |
|------------|-------|-----------------|
| `StaleBalanceMarker` | `state: StaleBalanceState`, `side?: TooltipSide` (padrão `top`) | — |
| `StaleBalanceCaption` | `state: StaleBalanceState` | — |
| `StaleBalanceReminder` | `state: StaleBalanceState` | `actions` (o botão "Lançar vendas") |

## 6. Especificação técnica

### 6.1. `describeStaleBalance(state: StaleBalanceState): StaleBalanceText`

- `postedUntil === null`: `tone: 'late'`, `short` "Nenhuma venda lançada ainda", `title` "Nenhuma venda lançada ainda", `body` "O saldo do estoque não considera as vendas. Lance o primeiro período para começar.".
- Senão `relative` = "hoje" (0 dias), "ontem" (1) ou `há ${n} dias` (n ≥ 2); `short` = `Vendas lançadas até ${dd/mm} · ${relative}`; `title` = `Última venda lançada ${relative}` ("Última venda lançada há 9 dias", "...ontem", "...hoje"); `body` = `As vendas estão lançadas até ${dd/mm/aaaa}. Até lá, o saldo do estoque pode estar desatualizado.`; `tone` = `late` se `overdue`, senão `ok`.
- Datas lidas como `YYYY-MM-DD` **sem fuso** (separa a string; nunca `new Date(string)`), como o resto do frontend.

### 6.2. `StaleBalanceMarker.vue`

`BaseTooltip` (`text = short`, `side`) em volta de um `span` focável (`tabindex="0"`, `role="img"`, `aria-label = short`) com o ícone `Clock` de 12 px (`aria-hidden`): `late` → `text-amber`; `ok` → `text-text-muted`. O tooltip abre por foco e por passar o mouse (`BaseTooltip`). Não desenha o texto "SALDO": o cabeçalho é de quem usa.

### 6.3. `StaleBalanceCaption.vue`

Linha `flex items-center gap-1.5` com o ícone `Clock` de 12 px e o `short` em `text-xs`: `late` → `text-amber font-medium`; `ok` → `text-text-muted` (regular). Sem `role`: é texto estático.

### 6.4. `StaleBalanceReminder.vue`

`BaseAlert` com `tone="warning"`, `title = title` e o `body` no espaço padrão; o espaço `actions` do componente vai para o espaço `actions` do `BaseAlert`. Renderiza **só** quando o estado pede lembrete: `postedUntil === null` ou `overdue`; em dia, não renderiza nada (o componente decide, para o consumidor não repetir a regra). Não é `live` (aparece na carga da página).

### 6.5. `BaseAlert` — espaço `actions`

Novo espaço opcional `actions?()`, renderizado depois do corpo, à direita: `<div v-if="$slots.actions" data-part="actions" class="ml-auto flex shrink-0 items-center self-center pl-3"><slot name="actions" /></div>`; no celular (< 640 px) o alerta quebra a linha e a ação vai para baixo do texto (`flex-wrap`). Nenhum uso atual muda.

### 6.7. `BaseTable` — espaço `header-{key}`

No `<th>`, o rótulo passa a ser o conteúdo padrão de `<slot :name="`header-${column.key}`" :column="column">`: `hideLabel` continua mostrando só o texto para leitor de tela; sem o espaço o DOM é o de hoje. O marcador do saldo entra por `#header-stock` ao lado do texto (`flex items-center gap-1.5`, a cargo de quem usa).

### 6.6. Exportações

`index.ts`: `StaleBalanceMarker`, `StaleBalanceCaption`, `StaleBalanceReminder` e o tipo `StaleBalanceState` (a função `describeStaleBalance` também, para o teste e para quem precisar só do texto).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Componentes de apresentação puros, estado por props | `shared/` não importa de `features/` e não conhece papéis (regra 2 do frontend); o `sales` e o `inventory` leem o estado |
| D2 | O lembrete decide se renderiza | Uma regra só (`postedUntil` nulo ou `overdue`) em vez de repetir em cada tela |
| D3 | A legenda não faz parte do `BaseStatCard` | O cartão é de indicador (UI-05); a legenda é de quem monta o detalhe do insumo |
| D4 | Datas como texto `YYYY-MM-DD`, sem `Date` | Evita o deslocamento de fuso |
| D5 | Ícone `Clock` nos três | A folha usa um ícone neutro de relógio nos dois tons; o tom vem da cor |
| D6 | Espaço `actions` no `BaseAlert` | O frame tem o botão ao lado do texto; um espaço novo é compatível com os usos atuais |

## 8. Ajustes em outras specs e regras

- **UI 10:** nota de revisão: `BaseAlert` ganha o espaço `actions` (UI 14).
- `frontend/src/shared/components/index.test.ts`: acrescentar os quatro nomes novos à lista esperada (caso 15).
- **Sales 10:** o `PostingReminder` local pode passar a usar o `StaleBalanceReminder` numa revisão futura; fora desta série.
- `docs/components/SUMMARY.md` e `CHANGELOG.md`: ao concluir.
- **Testes existentes:** `BaseAlert.test.ts` continua passando (o espaço é opcional) e `index.test.ts` precisa da lista nova.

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
