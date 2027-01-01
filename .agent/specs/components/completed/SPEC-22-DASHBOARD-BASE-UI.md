# UI 22 — Base visual do Painel: cores de gráfico, número grande, painel suspenso e painel inferior

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`shared/`) |
| Dependências | [UI-05](./SPEC-05-FORM-INPUTS-UI.md) (`BaseStatCard`), [UI-06](./SPEC-06-DATE-RANGE-COMBOBOX-UI.md) (`BaseDrawer` `panel`, popover do período) |
| Bloqueia     | [Dashboard 07](../../dashboard/completed/SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) em diante |
| Referência   | [`LINKS.md` do Painel](../../../docs/dashboard/figma/LINKS.md), Paleta e Componentes; Figma telas 1, 10, 10-2, 12 e 13 |

> **Revisão 1 (2026-12-31, implementação):** o tom `info` entrou num tipo próprio, `IndicatorTone` (`IconTileTone` + `info`), aceito pelo `BaseIconTile` e pelo `BaseStatCard`. O `BaseOptionCard` pinta o cartão inteiro por tom e não tem desenho para `info`: ficou como estava. O frame 10-2 desenha o puxador com 40 px e o raio com 20 px; valem os 36 e 16 desta spec.

---

## 1. Objetivo

Dar às telas do Painel as cinco peças que faltam nos componentes base, para que nenhuma nasça dentro da feature com cor solta ou com `reka-ui` importado.

## 2. Escopo

**Dentro do escopo:** tokens de gráfico; tamanho `lg` do `BaseStatCard`; tom `info` do `BaseIconTile`; `BasePopover`; lado `bottom` do `BaseDrawer`; `useScreen` em `shared/composables`.
**Fora do escopo:** os gráficos, que são do Painel (Dashboard 09 a 14); trocar cores de telas que já existem.

## 3. Arquivos afetados

| Arquivo (`frontend/src/`) | Ação | O quê |
|---------|------|-------|
| `shared/assets/style.css` | alterar | Tokens da §4.1; animações `drawer-bottom-in` e `drawer-bottom-out` |
| `shared/components/BaseStatCard/BaseStatCard.{vue,test.ts,stories.ts}` | alterar | §4.2 |
| `shared/components/BaseIconTile/BaseIconTile.{vue,test.ts,stories.ts}` | alterar | Tom `info` |
| `shared/components/BasePopover/BasePopover.{vue,test.ts,stories.ts}` | criar | §4.3 |
| `shared/components/BaseDrawer/BaseDrawer.{vue,test.ts,stories.ts}` | alterar | §4.4 |
| `shared/components/{index.ts,index.test.ts,README.md}` | alterar | `BasePopover` no barril |
| `shared/composables/useScreen.{ts,test.ts}`, `README.md` | criar / alterar | §4.5 |
| `features/stock-count/composables/useScreen.ts` | alterar | Só reexporta o de `shared` |

## 4. Especificação técnica

### 4.1. Tokens de gráfico

Pelo tom, não pelo sentido: o mesmo vermelho é Carnes no estoque e perda no caminho. O sentido fica nas constantes da feature (Dashboard 07 §6.2). Cada `--rs-chart-*` ganha o `--color-chart-*` no `@theme inline`.

| Token | Valor | Token | Valor |
|-------|-------|-------|-------|
| `--rs-chart-red` | `#d40505` | `--rs-chart-slate` | `#334155` |
| `--rs-chart-sky` | `#0369a1` | `--rs-chart-cream` | `#fde68a` |
| `--rs-chart-forest` | `#065f46` | `--rs-chart-ice` | `#bae6fd` |
| `--rs-chart-amber` | `#f59e0b` | `--rs-chart-teal` | `#0d9488` |
| `--rs-chart-indigo` | `#4f46e5` | `--rs-chart-gray` | `#64748b` |
| `--rs-chart-mint` | `#34d399` | `--rs-chart-silver` | `#94a3b8` |
| `--rs-chart-lilac` | `#c2a8e6` | `--rs-chart-green` | `#10b981` |

### 4.2. `BaseStatCard` com `size`

`size?: 'md' | 'lg'`, padrão `md` (nada muda nas telas atuais). Em `lg`:

| | A partir de 1024 px | Abaixo de 1024 px | Abaixo de 640 px |
|---|---|---|---|
| Espaço interno | 18 px | 18 px | 14 px |
| Rótulo → valor | 4 px | 4 px | 4 px |
| Valor | 24/32 px, bold | 24/32 px | 20/28 px |
| Ícone (quadro de 32 px) | no topo, à direita | sem ícone | sem ícone |

Com `fit`, valor com mais de 13 caracteres desce um tamanho (24 → 20; 20 → 16). O esqueleto de `loading` acompanha a altura da linha do valor.

### 4.3. `BasePopover`

```ts
const open = defineModel<boolean>('open', { default: false })
const { label, align = 'end', width = 'w-110' } = defineProps<{
  /** Accessible name of the floating panel. */
  label: string
  align?: 'start' | 'center' | 'end'
  /** Tailwind width class of the panel. */
  width?: string
}>()
defineSlots<{ trigger(): unknown; default(): unknown }>()
```

- `PopoverRoot`, `PopoverTrigger as-child`, `PopoverPortal` e `PopoverContent` do `reka-ui`, como no `BaseDateRangePicker`: 8 px do botão, 8 px da borda da janela, `z-50`, animações `popover-in` e `popover-out`, `motion-reduce:animate-none`.
- Painel: fundo `surface`, borda `border`, raio 14 px, `shadow-popover`, 10 px de espaço interno. Altura máxima = `--reka-popover-content-available-height`, com rolagem dentro.
- `role="dialog"` com `aria-label` = `label`. `Esc` e clique fora fecham, e o foco volta ao botão.

### 4.4. `BaseDrawer` com `side="bottom"`

Só com `variant="panel"`. Ocupa a largura toda, colado embaixo, altura máxima de `85dvh`, cantos de cima com raio 16 px e um puxador decorativo de 36×4 px (`border-strong`, `aria-hidden`) acima do título. Entra de baixo para cima (200 ms) e sai (160 ms). Corpo rolável e rodapé fixo, como hoje, com `env(safe-area-inset-bottom)` somado ao último espaço. `width` não vale nesse lado. O puxador não arrasta: fecha pelo X, `Esc` ou toque fora.

### 4.5. `useScreen`

O arquivo do `stock-count` sobe inteiro para `shared/composables/useScreen.ts` (`usePhone`, `useTablet`, `useCompact` e as três consultas), sem mudar o comportamento. O antigo vira `export * from '@/shared/composables/useScreen'`, e nenhum import da Contagem muda.

## 5. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Tokens pelo tom. Um token por sentido repetiria o mesmo hex até quatro vezes |
| D2 | `size="lg"` no `BaseStatCard`, em vez de um cartão novo |
| D3 | `BasePopover` genérico: `reka-ui` só pode ser importado em `shared/components` (regra do lint) |
| D4 | Painel inferior sem arrastar: o `Drawer` do Reka ainda é alfa (UI-03 R3) |

## 6. Critérios de aceite

- [x] Nenhuma tela atual muda: `BaseStatCard` e `BaseDrawer` sem as opções novas geram o mesmo HTML.
- [x] Os 14 tokens existem e respondem como classe (`bg-chart-red`).
- [x] `BasePopover` abre, prende a altura à janela, fecha com `Esc` e devolve o foco.
- [x] `BaseDrawer side="bottom"` com título, corpo rolável e rodapé fixo em 390 px.
- [x] Stories de cada peça nova. `check_harness.py` sem achados.

## 7. Casos de teste

**`BaseStatCard.test.ts`**
1. Sem `size`: as classes de hoje. `size="lg"`: valor em 24 px e ícone oculto abaixo de `lg`.
2. `lg` com `fit` e "R$ 1.216.500,00": o valor desce um tamanho e não quebra.

**`BaseIconTile.test.ts`**
3. Tom `info` com `look="soft"`: fundo `surface-subtle`, ícone `info`.

**`BasePopover.test.ts`**
4. Fechado: só o botão. Clique: o painel com `role="dialog"` e o nome.
5. `Esc` fecha, emite `update:open` e devolve o foco ao botão.
6. `v-model:open` abre e fecha de fora.

**`BaseDrawer.test.ts`**
7. `side="bottom"`: classes de baixo, puxador `aria-hidden`, corpo e rodapé.
8. `side="right"`: sem puxador, como hoje.

**`useScreen.test.ts`**
9. Os casos que hoje cobrem o composable passam no endereço novo; sem `matchMedia`, `false`.
