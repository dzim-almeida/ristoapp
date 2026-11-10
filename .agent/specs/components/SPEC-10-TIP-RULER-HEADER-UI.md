# UI 10 — Tip inline, régua de composição e cabeçalho de visão geral (componentes)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript, `shared/components`) |
| Dependências | UI-01 a UI-09 (concluídas) |
| Bloqueia     | Tech-spec 14, Production 11, Production 13, Production 14, Inventory 21 (tip), Tech-spec 12 (tip) |
| Referência   | [acordo da revisão](../../docs/production/revisao/ACORDO.md) decisões R9, R10 e R12 · [PDF](../../docs/production/revisao/ESTOQUE_onlinenotepad.io.pdf) seções "Insumos · 1", "Produções · lotes · 2", "Detalhes da produção · 2" e "Fichas · detalhes · 3" |

## 1. Objetivo

Criar os três componentes que mais de uma tela da revisão precisa, para que o tip, a régua e o cabeçalho tenham uma só implementação:

1. **`BaseTip`**: aviso com ícone, em linha quando couber, em bloco (card) quando não couber, com variante âmbar para avisos de atenção.
2. **`BaseCompositionBar`**: a barra de composição do cartão "Composição do Preço no Cardápio" (CMV, outros custos, lucro; img 4 do PDF), como lista de segmentos com barra proporcional.
2b. **`MarginScale`**: a escala de margem de baixo da mesma print (faixas Crítico < 20%, Regular 20–40%, Meta > 40%, marcador na margem real, chip de faixa e frase de apoio), mantida igual à print (R9, decisão P4 de 2026-11-10).
3. **Cabeçalho de visão geral**: confirma que `BaseSectionHeader` cobre o padrão dos módulos (R10). Se não cobrir, ajusta o componente, sem criar um novo.

## 2. Escopo

**Dentro do escopo**
- `BaseTip` com `variant: 'inline' | 'card'` e `tone: 'neutral' | 'warning'`.
- `BaseCompositionBar` com segmentos (`label`, `percent`, `tone`).
- Ajuste (se necessário) de `BaseSectionHeader` para o padrão de cabeçalho de visão geral.
- Stories e testes dos três.

**Fora do escopo**
- Uso dos componentes nas telas: cada spec de tela consome o componente (Tech-spec 14, Production 11, 13, 14, Inventory 21, Tech-spec 12).
- Régua com interação (arrastar, editar): fora.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseTip/BaseTip.vue` | criar | Componente de tip (§6.1) |
| `frontend/src/shared/components/BaseTip/BaseTip.test.ts` | criar | Casos de §10 |
| `frontend/src/shared/components/BaseTip/BaseTip.stories.ts` | criar | Variantes inline, card, aviso |
| `frontend/src/shared/components/BaseCompositionBar/BaseCompositionBar.vue` | criar | Barra e legenda (§6.2) |
| `frontend/src/shared/components/BaseCompositionBar/BaseCompositionBar.test.ts` | criar | Casos de §10 |
| `frontend/src/shared/components/BaseCompositionBar/BaseCompositionBar.stories.ts` | criar | Três segmentos e um segmento |
| `frontend/src/shared/components/BaseSectionHeader/BaseSectionHeader.vue` | alterar (se preciso) | Padrão de cabeçalho de visão geral (§6.3) |
| `frontend/src/shared/components/index.ts` | alterar | Re-export de `BaseTip` e `BaseCompositionBar` |
| `frontend/src/features/recipes/components/MarginBar.vue` | remover (depois que Tech-spec 14 trocar o uso) | Régua antiga. **Não remover nesta spec**: a remoção é da Tech-spec 14 |

## 4. Contrato consumido

Não se aplica (componentes puros).

## 5. Schemas

```ts
// English identifiers; visible text is passed in by the feature (pt-BR)
export type TipVariant = 'inline' | 'card'
export type TipTone = 'neutral' | 'warning'

export interface CompositionSegment {
  key: string
  label: string
  percent: number // 0 to 100, two decimals already rounded by the caller
  tone: 'primary' | 'accent' | 'muted'
}
```

## 6. Especificação técnica

### 6.1. `BaseTip` (R12)

- Props: `variant` (padrão `card`), `tone` (padrão `neutral`), `icon` (opcional).
- Slot padrão: texto do tip.
- `inline`: ícone e texto na mesma linha, com `flex` e `min-w-0`. Quebra de linha só se o texto não couber. **Não mede texto em JS**: a aparência de uma linha vem do CSS (`flex items-center gap-2`), e o texto quebra sozinho quando passa da largura.
- `card`: bloco com borda, padding e fundo. `tone="warning"` usa a cor âmbar do tema (token existente de aviso; não criar cor nova).
- Acessibilidade: `role="note"`; o ícone é `aria-hidden`.

Regra de uso: quem chama escolhe `variant`. O tip "vira inline quando cabe" por CSS: o componente é `inline` por padrão quando a classe pai for de linha única. Essa decisão fica no chamador para não criar medição.

### 6.2. `BaseCompositionBar` (R9)

- Props: `segments: CompositionSegment[]`, `price: string` (texto formatado do preço, opcional), `titleId`.
- Renderiza uma barra com um bloco por segmento (`width: <percent>%`) e, abaixo, uma lista de legenda com nome e percentual.
- Soma dos percentuais: o chamador garante 100. Se a soma passar de 100 em mais de 0,01, o componente mostra o aviso "Composição não fecha em 100%" e não quebra a tela.
- Acessibilidade: `role="list"` na legenda; a barra tem `aria-hidden` (a informação está na legenda).

### 6.3. Cabeçalho de visão geral (R10)

O padrão é o usado pelos módulos já concluídos (título, descrição, ícone). Passo: comparar `BaseSectionHeader` com o cabeçalho da visão geral de Estoque. Se a diferença for só de props, a tela usa as props certas (sem mudar o componente). Se a diferença for de estrutura, o componente recebe a variante que falta.

**Pendente:** o usuário apontou que o cabeçalho da visão geral de produção "não tem aquela especificação" dos outros módulos. A diferença exata só aparece lado a lado no navegador: esta spec tem o passo de comparação como primeiro item da implementação.

## 7. Decisões desta spec

1. O tip é um componente novo, não um estilo em cada tela (R12). Motivo: são quatro telas com o mesmo aviso.
2. "Inline quando cabe" é CSS, sem medição em JS (R12). Motivo: medir texto gera salto de layout e código frágil.
3. A barra de composição vira `BaseCompositionBar`, no formato da img 4. A escala de margem fica igual à print, como `MarginScale` (R9, decisão P4 de 2026-11-10).
4. O cabeçalho reusa `BaseSectionHeader` (R10), sem componente novo, se a diferença couber nele.

## 8. Ajustes em outras specs

- Tech-spec 14 troca `MarginBar.vue` por `BaseCompositionBar` e remove o arquivo antigo.
- Inventory 21 e Tech-spec 12 usam `BaseTip`.

## 9. Critérios de aceite

- [ ] `BaseTip` renderiza nas duas variantes e nos dois tons, com `role="note"`.
- [ ] `BaseCompositionBar` renderiza a barra e a legenda; soma fora de 100 mostra o aviso e não quebra.
- [ ] `BaseSectionHeader` (ou a tela) mostra o cabeçalho no padrão de Estoque; a comparação está documentada no CHANGELOG da UI.
- [ ] Stories das três partes compilam (`npm run storybook` sobe sem erro de setup).
- [ ] Testes de §10 passam; `vue-tsc` e lint limpos ao fim da rodada.

## 10. Casos de teste

`BaseTip.test.ts`
1. Variante `card` renderiza borda e padding; `inline` não renderiza borda.
2. `tone="warning"` aplica a classe de aviso do tema.
3. `role="note"` e ícone `aria-hidden`.

`BaseCompositionBar.test.ts`
4. Três segmentos: três blocos na barra com a largura certa e três itens na legenda.
5. Soma 100: sem aviso.
6. Soma 101,5: aviso "Composição não fecha em 100%" e os segmentos continuam visíveis.
7. Segmento de 0%: aparece na legenda, com barra de largura 0.

`BaseSectionHeader.test.ts` (se alterado)
8. O padrão de cabeçalho de visão geral renderiza título, descrição e ícone.

**Testes existentes a revisar:** `shared/components/index.test.ts` (lista de exports).
