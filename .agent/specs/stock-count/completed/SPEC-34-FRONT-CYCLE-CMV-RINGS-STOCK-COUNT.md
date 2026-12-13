# Stock-Count 34 — Cartão "CMV do ciclo" com os anéis do estoque e da composição (tela)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-13); aprovada pelo usuário em 2026-12-13 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Stock-Count 33 (campos `stock_value`, `stock_cmv_percent` e `composition` no ciclo); Stock-Count 30 e 32 (concluídas) |
| Bloqueia     | — |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 85, 117, 146 e 147; [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.2 e §3; [Stock-Count 33](./SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) §4 e §5; Figma G01i-1 novo (`2064:1373`), em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), "Rodada 5 · bloco 4"; textos trocados e respostas Q1 a Q5 do usuário em 2026-12-13 (§4.3 e §13) |

> **Revisão 1 (2026-12-13), implementação.** Divergências do texto acima, sem mudança de contrato: (a) a frase do anel do estoque usa `formatDecimal` com uma casa fixa, porque `percentText` mostraria "77%" (§10.1); (b) os textos da legenda ficam em `utils/cmv.ts`, com as funções que montam as linhas, e o mapa de cores (`RING_TONE_CLASSES`) em `constants.ts`, porque o anel e o cartão usam os dois (§10.1, D7); (c) "Outros" usa `text-muted`: nem o frame nem a spec definem a cor; (d) as cores da D7 são as da paleta do Tailwind 4, um pouco diferentes do hexadecimal do frame; (e) em 1024 px, com os anéis em duas colunas, a legenda passa para baixo do anel e o "Total" do cartão da esquerda desce de linha, sem rolagem horizontal; (f) fora dos "Arquivos afetados", só teste: `ExecutionsTable.test.ts` ganhou uma espera no helper `menuOf`, porque o menu que fecha devolve o foco um timer depois e fechava o menu seguinte quando o arquivo rodava inteiro. **Em aberto:** `composition.surpluses` negativo (sobra de contagem estornada num ciclo posterior; visto na leitura do código, não reproduzido) não vira linha, e a legenda deixa de fechar com o total. A §12.3 só prevê `surpluses > 0`.

## 1. Objetivo

Refazer o cartão "CMV do ciclo" do relatório da contagem (`/contagem/:executionId/relatorio`) com o frame G01i-1 novo (`2064:1373`):

1. **Equação** do ciclo: saldo inicial + compras − saldo final = CMV total (decisão 85; ADR-003 §3). Compras e saldo inicial nunca são CMV.
2. **Anel do estoque do ciclo**, à esquerda: o total é saldo inicial + compras, dividido em CMV e Estoque final, com as compras marcadas no trecho final do próprio anel.
3. **Anel da composição do CMV**, à direita: o total é o CMV, em fatias Não explicado, Produção, Ajustes, Perdas (e Outros, quando houver); Sobras e partes negativas abaixo de um divisor; Vendas sem valor, porque o módulo de vendas está suspenso (decisão 147).

Saem do cartão: a cascata Consumo / Perdas e ajustes / Abatimentos, a legenda Aumenta/Reduz e a barra "Valor de estoque". Sai também a linha-ponte "Soma dos insumos…" do "Consumo por insumo" (Q4).

**Todo valor exibido vem do backend** (decisão do usuário, Q1-B): estoque do ciclo, percentual e composição chegam prontos pela Stock-Count 33. A tela só calcula a geometria do desenho (frações do anel), nunca um valor em R$ ou um percentual.

## 2. Escopo

**Dentro do escopo**
- Schema zod do ciclo com os campos da Stock-Count 33.
- `CycleCmvCard.vue` (o `WeekCmvCascade.vue` renomeado) com a equação, os dois anéis e a nota do custo médio.
- `CmvRing.vue`: o anel em SVG, sem biblioteca.
- Funções puras em `utils/cmv.ts` que montam os arcos e as linhas da legenda a partir dos campos da API.
- `CountReportView.vue`: troca do componente, sem a prop `raw-items`.
- `ReportConsumptionTable.vue`: sai a linha-ponte (Q4-A).

**Fora do escopo**
- Backend e contrato: Stock-Count 33.
- Estados sem ciclo fechado (`not_a_closing`, `first_closing`, `incomplete`) e o aviso da contagem parcial (`PartialCountNotice`): seguem como na Stock-Count 32 (Revisões 10, 12 e 13).
- "Consumo por insumo": filtros, colunas e textos seguem como estão (Stock-Count 32 §10.7), menos a linha-ponte.
- Vendas com valor: volta só com o módulo de vendas (147). A tela não lê `revenue` nem `cmv_percent`.
- Página "CMV por período" e detalhe do ciclo: não mudam (só passam a receber os campos novos no schema).

## 3. Arquivos afetados

Conferidos no código em 2026-12-13.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/schemas/cmv.schema.ts` | alterar | `cycleCompositionSchema` e os três campos em `cycleSchema` (§8) |
| `frontend/src/features/stock-count/components/WeekCmvCascade.vue` → `CycleCmvCard.vue` | renomear (`git mv`) e reescrever | §10.1 |
| `frontend/src/features/stock-count/components/WeekCmvCascade.test.ts` → `CycleCmvCard.test.ts` | renomear e reescrever | §17.1 |
| `frontend/src/features/stock-count/components/CmvRing.vue` | criar | §10.2 |
| `frontend/src/features/stock-count/components/CmvRing.test.ts` | criar | §17.2 |
| `frontend/src/features/stock-count/utils/cmv.ts` | alterar | `stockRing`, `cmvComposition`, `ringArcPath` (§12) |
| `frontend/src/features/stock-count/utils/cmv.test.ts` | alterar | §17.3 |
| `frontend/src/features/stock-count/utils/report.ts` e `utils/index.ts` | alterar | apaga `sumMoney`, que fica sem uso (§12.4); reexporta as funções novas |
| `frontend/src/features/stock-count/components/ReportConsumptionTable.vue` e `.test.ts` | alterar | apaga a linha-ponte (`bridge`), o `compareDecimal` e o `sumMoney` importados só por ela, e o caso de teste da ponte |
| `frontend/src/features/stock-count/views/CountReportView.vue` | alterar | usa `CycleCmvCard`, sem `rawCount`; o comentário do topo deixa de dizer "no 'não explicado'" |
| `frontend/src/features/stock-count/views/CountReportView.test.ts` | alterar | `data-part` novo (`cycle-cmv`), §17.4 |
| `frontend/src/features/stock-count/test-support/fixtures/cmv.ts` | alterar | `CYCLE_CT0041` com os campos novos do frame (§4); os ciclos de `CYCLES` e `CYCLE_DETAIL`, que espalham `CYCLE_CT0041`, sobrescrevem os campos novos com valores coerentes com o próprio `total` |
| `frontend/src/features/stock-count/README.md` | alterar | linha `components/`: `CycleCmvCard` e `CmvRing` no lugar de `WeekCmvCascade` |

**Quem mais usa os símbolos tocados** (`grep` em `frontend/src` em 2026-12-13):
- `WeekCmvCascade` só em `CountReportView.vue`, no próprio teste e no README da feature.
- `data-part` `week-cmv`, `cascade-line`, `bar-spent`, `bar-stock`, `stock-total`, `section-subtotal`, `cascade-value` e `cascade-total` só no componente, no teste dele e em `CountReportView.test.ts` (linhas 85 e 102).
- `sumMoney` só em `WeekCmvCascade.vue` e na ponte do `ReportConsumptionTable.vue`. `cmvShare` continua usado pela tabela.
- `cycleSchema` também valida `GET /stock-count/cmv` e o detalhe do ciclo: os campos novos são obrigatórios lá também, e as fixtures de `CYCLES` e `CYCLE_DETAIL` precisam deles.

**Testes existentes que a mudança quebra:**
- `WeekCmvCascade.test.ts`: os casos "shows the closed cycle…" (barra e seções), "adds 'Outros'…" (`cascade-line`) e "does not draw the bar…" deixam de valer. São substituídos pelos casos 1 a 13 da §17.1. Os casos "has no seal of exactness…", "explains the average cost…" e "says why a count has no CMV…" continuam, com os seletores novos.
- `CountReportView.test.ts`: linha 85 (`week-cmv`) e 102 (`cascade-line`) trocam de seletor. A linha 65 (selo "CMV fechado") continua (Q3-A).
- `ReportConsumptionTable.test.ts`: sai o caso "adds up to the cascade in the line of the bridge…"; o caso da parcial deixa de checar a ponte.
- Testes da página "CMV por período" e do detalhe do ciclo: passam a depender das fixtures com os campos novos (sem mudança de asserção).

## 4. Inventário do Figma

Frame **G01i-1 · Relatório do CMV fechado — anéis do estoque e da composição (Admin · Light)**, `2064:1373`, 1280 px, lido pelo Figma MCP em 2026-12-13 (`get_metadata`, `get_design_context` do cartão `2064:1448` e os SVGs dos anéis). Dados fictícios do frame, iguais à fixture `CYCLE_CT0041`: saldo inicial R$ 927,70, compras R$ 80,00, saldo final R$ 232,00, CMV R$ 775,70, estoque do ciclo R$ 1.007,70 (77,0%); composição Não explicado 678,70, Produção 81,80, Ajustes 12,00, Perdas 3,20, Outros 0, Sobras 0.

### 4.1. Cartão "CMV do ciclo" (`2064:1448`)

| Bloco | O que o frame mostra | Tokens |
|-------|----------------------|--------|
| Cabeçalho | "CMV do ciclo" (16 px, semibold); "De 22/11 às 22:40 a 29/11 às 22:48, entre duas contagens completas." (12 px, muted); selo "CMV fechado" com ícone `check` | Como hoje: `BaseBadge tone="success" shape="pill"` |
| Equação | Rótulo "CÁLCULO DO CMV" (11 px, semibold, `tracking-wide`, muted). Quatro blocos (`flex-1`, `rounded-xl`, `px-4 py-3.5`, rótulo 11 px semibold maiúsculo, valor 22 px bold) com "+", "−" e "=" (20 px bold, muted). Último bloco em vermelho | Blocos `border-border bg-surface-muted`; último `border-danger-border bg-danger-soft` com valor `text-primary-hover` (#b91c1c) |
| Anéis | Dois cartões lado a lado (`gap-4`, `p-4`, `rounded-xl`, `border-border`, `bg-surface-muted`), cada um com título 11 px bold muted à esquerda e "Total R$ …" 14 px bold à direita; anel de 184 px à esquerda e legenda (210 px) à direita | §4.2 |
| Rodapé | "Valores pelo custo médio. Uma contagem parcial no meio do ciclo pode mudar o custo médio e, com ele, o valor do CMV." (12 px, muted, à direita) | Como hoje (D8) |

### 4.2. Anéis

Geometria comum (dos SVGs do frame): diâmetro 184 px, raio externo 92, raio interno 62 (espessura 30). Começa no topo (12 h) e segue no sentido horário, sem espaço entre as fatias. Centro com duas linhas de texto.

**Anel do estoque do ciclo** (`2069:1371`)

| Peça | Frame | Cor |
|------|-------|-----|
| Título | "ESTOQUE DO CICLO · INICIAL + COMPRAS" | muted |
| Total | "Total R$ 1.007,70" (`stock_value`) | `text-text` |
| Fatia CMV | de 0 até o CMV (775,70) | #dc2626 (`primary`) |
| Fatia Estoque final | do CMV até o total (232,00) | #cbd5e1 (`border-strong`) |
| Compras | trecho final do anel, do saldo inicial ao total (927,70 a 1.007,70), por cima da fatia de baixo: fundo #e0f2fe, listras a 45° de #0369a1 (opacidade 0,7, 1,2 px, a cada 5 px) e contorno tracejado #0369a1 (1 px). Sem rótulo no anel | `info` (#0369a1); fundo sky-100 sem token |
| Marca no topo | traço branco de 2 px no 12 h, atravessando o anel | branco |
| Centro | "R$ 1.007,70" (14 px bold) e "estoque do ciclo" (9 px, muted) | |
| Legenda | marcador 12 px (raio 3) + nome (12 px bold) + valor à direita (11 px regular): **CMV** R$ 775,70; **Estoque final** R$ 232,00; **Compras** R$ 80,00 (marcador listrado e tracejado). Divisor; "Estoque inicial" R$ 927,70 (11 px, muted). Frase "CMV: 77,0% do estoque do ciclo." (11 px bold, #b91c1c) | Sem percentual nos valores |

**Anel da composição do CMV** (`2069:1477`)

| Peça | Frame | Cor |
|------|-------|-----|
| Título | "COMPOSIÇÃO DO CMV" | muted |
| Total | "Total R$ 775,70" | #b91c1c (`primary-hover`) |
| Fatias, nesta ordem | Não explicado R$ 678,70; Produção R$ 81,80; Ajustes R$ 12,00; Perdas R$ 3,20 | #334155 (slate-700); #0d9488 (teal-600); #f59e0b (amber-500); #e11d48 (rose-600) |
| Vendas | marcador 13 px só com contorno tracejado #6366f1 (indigo-500), valor "–" muted, sem fatia | |
| Centro | "R$ 775,70" (15 px bold, #b91c1c) e "CMV TOTAL" (10 px, muted) | |

As camadas de texto do Figma ainda trazem "R$ 775,70 · 77,0%" e "sem dado" nos nomes, mas o texto desenhado é só o valor e "–". Vale o desenhado (sem percentual). O frame não mostra "Outros" nem "Sobras" (valem zero no exemplo): ver §13, Q2.

### 4.3. Textos trocados pelo usuário (2026-12-13)

Pedidos na conversa, depois do frame; valem sobre o Figma:
- Bloco da equação **"CMV FECHADO" → "CMV TOTAL"** (só na equação: o selo, o subtítulo da página e o subtítulo do "Consumo por insumo" mantêm "CMV fechado", Q3-A).
- Bloco da equação **"COMPRAS · ENTRADA" → "COMPRAS"**.
- Legenda do anel do estoque **"Ficou" → "Estoque final"**.

### 4.4. Sobra de design

- Menu lateral, topo e "Consumo por insumo": já implementados, fora desta spec (salvo a linha-ponte, que sai).
- O frame não tem celular nem tablet: o responsivo segue a D6.

## 5. Estrutura de arquivos

```
features/stock-count/
  components/
    CycleCmvCard.vue        (era WeekCmvCascade.vue)
    CycleCmvCard.test.ts    (era WeekCmvCascade.test.ts)
    CmvRing.vue             (novo)
    CmvRing.test.ts         (novo)
  schemas/cmv.schema.ts     (+ cycleCompositionSchema e três campos no ciclo)
  utils/cmv.ts              (+ stockRing, cmvComposition, ringArcPath)
```

## 6. Rota e navegação

Sem mudança: `/contagem/:executionId/relatorio`, só admin (guarda da rota, Stock-Count 21).

## 7. Contrato consumido

`GET /api/v1/stock-count/executions/{id}/report` (Stock-Count 30 §6.7), campo `cycle` (`CycleOut`) com os campos da [Stock-Count 33](./SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) §4 e §5, e `cycle_status`. Erros da tela: sem mudança (Stock-Count 32 §11).

Campos usados pelo cartão: `opening_value`, `entries_value`, `closing_value`, `total`, `stock_value`, `stock_cmv_percent`, `composition.*`, `partial_counts`, `start.cut_at`, `end.cut_at`. O cartão não lê mais `parts`.

## 8. Schemas

`schemas/cmv.schema.ts`:

```ts
/** The CMV of a closed cycle as the report card shows it (Stock-Count 33):
 * unexplained + production + adjustments + losses + others − surpluses = total. */
export const cycleCompositionSchema = z.object({
  unexplained: decimalTextSchema,
  production: decimalTextSchema,
  adjustments: decimalTextSchema,
  losses: decimalTextSchema,
  others: decimalTextSchema,
  surpluses: decimalTextSchema,
})

// in cycleSchema, after closing_value:
  /** opening_value + entries_value: the stock of the cycle. */
  stock_value: decimalTextSchema,
  /** total / stock_value × 100, one place; null without stock in the cycle. */
  stock_cmv_percent: decimalTextSchema.nullable(),
  composition: cycleCompositionSchema,

export type CycleComposition = z.infer<typeof cycleCompositionSchema>
```

Tipos só de desenho, em `utils/cmv.ts`:

```ts
export type RingTone = 'cmv' | 'stock' | 'unexplained' | 'production' | 'adjustments' | 'losses' | 'others'

/** An arc of the ring, as fractions of the turn (0 = 12 o'clock, clockwise). Drawing only. */
export interface RingArc {
  key: string
  from: number
  to: number
  tone: RingTone
}

/** A line of the legend. `value` as the API sends it (text); null shows "–". */
export interface RingLegendLine {
  key: string
  label: string
  value: string | null
  tone: RingTone | 'purchases' | 'sales' | 'muted'
  /** Below the divider: lowers the CMV, shown with "−" and no arc. */
  reduces: boolean
}
```

## 9. Dados

Sem consulta nova: o cartão recebe `cycle` e `status` do `useReport` (como hoje), pela `CountReportView`.

## 10. Componentes

### 10.1. `CycleCmvCard.vue`

Props: `cycle: Cycle | null`, `status: CycleStatus` (sai `rawItems`, que só servia ao "{n} insumos" da cascata). `data-part="cycle-cmv"`.

- **Sem ciclo fechado** (`status !== 'closed'` ou `cycle === null`): igual a hoje (título, `BaseAlert` com os textos da Stock-Count 32 §10.7 e Revisão 10), sem valor.
- **Ciclo fechado:**
  1. Cabeçalho como hoje (título, período `cycle-period`, selo `cycle-seal` "CMV fechado").
  2. Equação (`cycle-equation`): rótulo "Cálculo do CMV"; blocos "Saldo inicial", "Compras", "Saldo final", "CMV total" (maiúsculas pelo CSS, como hoje), valores em `eq-value`. Acima de `md` em linha, abaixo empilhados.
  3. Dois cartões de anel (`ring-stock` e `ring-composition`), em `grid lg:grid-cols-2 gap-4`. Dentro de cada um: título e total (`ring-total`) no topo; abaixo, o `CmvRing` e a legenda (`<dl>`, linhas `legend-line` com `data-line`), lado a lado a partir de `sm` e empilhados abaixo, com o anel centralizado.
  4. Rodapé com a nota do custo médio só com `partial_counts > 0` (`cycle-partial-note`, como hoje).

**Anel do estoque** (`stockRing(cycle)`, §12.2):
- Total do topo e centro: `stock_value` (`ring-center`: valor e "estoque do ciclo").
- Legenda: `cmv` "CMV" (`total`), `stock` "Estoque final" (`closing_value`), `purchases` "Compras" (`entries_value`, marcador listrado e tracejado); divisor; `opening` "Estoque inicial" (`opening_value`, muted). Sem percentual nas linhas.
- Frase `stock-share`: "CMV: {stock_cmv_percent}% do estoque do ciclo.", com o valor da API formatado com vírgula (`percentText`, uma casa: "77,0").
- Sem anel e sem frase (`ring-empty`) quando `stockRing` devolve `drawable: false` (D5); a legenda fica.

**Anel da composição** (`cmvComposition(cycle)`, §12.3):
- Total do topo e centro: `total` (#b91c1c), com "CMV TOTAL" no centro.
- Legenda acima do divisor: `unexplained` "Não explicado", `production` "Produção", `adjustments` "Ajustes", `losses` "Perdas", `others` "Outros" (só se ≠ 0), `sales` "Vendas" com "–".
- Abaixo do divisor (só se houver): "Sobras" e as partes negativas, cada uma com "− R$ …" (Q2-A).

Os textos da legenda e dos rótulos ficam numa constante do componente (texto de tela em PT-BR, identificadores em inglês).

### 10.2. `CmvRing.vue`

Anel em SVG (`viewBox="0 0 184 184"`, `width` e `height` 184), sem biblioteca. Props: `arcs: RingArc[]`, `overlay: { from: number; to: number; under: number } | null` (as compras; `under` é a fração onde termina a fatia do CMV), `tickAtTop: boolean`. Slot `center` para as duas linhas do centro (posicionadas sobre o SVG).

- Cada arco é um `<path>` de setor anular (raios 92 e 62), de `ringArcPath(from, to)` (§12.1), com a cor pelo tom (`TONE_CLASS`, D7). Arco de volta inteira (`to − from = 1`) vira dois meios-arcos, porque o SVG não desenha um arco de 360°.
- Sem arcos: só o trilho, um anel cheio `fill-border` (`data-part="ring-track"`).
- `overlay` (Q5-A): o trecho `from`–`to` recebe as listras (um `<pattern>` com id único por instância, `useId()`) e o contorno `stroke-dasharray="3 2"`. O fundo #e0f2fe só cobre a parte do trecho que fica depois de `under` (sobre o Estoque final); a parte antes de `under` (sobre o CMV) fica só com as listras, com o vermelho visível.
- `tickAtTop`: traço branco de 2 px no 12 h.
- O SVG é `aria-hidden="true"`; o texto acessível é a legenda (`<dl>`), que traz todos os valores.

## 11. Ações e erros

Nenhuma ação nova; o cartão só lê. Erros da página não mudam.

## 12. Especificação técnica

Os valores exibidos são os textos da API, formatados (`formatMoney`, `percentText`). As frações do anel usam `Number` (desenho, não valor exibido).

### 12.1. `ringArcPath(from, to): string`

Setor anular entre `from` e `to` (frações da volta, 0 no topo, sentido horário), raios 92 e 62, centro (92, 92). Ângulo `a = 2π·f − π/2`; ponto `(92 + r·cos a, 92 + r·sin a)`; `large-arc` = `to − from > 0,5`. Devolve `M` externo inicial, `A` externo até o final, `L` interno final, `A` interno de volta (sentido inverso), `Z`.

### 12.2. `stockRing(cycle)`

```ts
export function stockRing(cycle: Cycle): {
  drawable: boolean
  arcs: RingArc[]
  purchases: { from: number; to: number; under: number } | null
  legend: RingLegendLine[]
}
```

- `drawable` só quando `stock_value > 0`, `stock_cmv_percent` não é `null` e `0 ≤ total ≤ stock_value` (D5).
- Arcos: `cmv` de 0 a `total/stock_value`; `stock` de `total/stock_value` a 1 (os de tamanho zero não entram).
- `purchases`: de `opening_value/stock_value` a 1, com `under = total/stock_value`, só com `entries_value > 0`.
- Legenda: `cmv`, `stock`, `purchases`, `opening`, com os valores da API.

### 12.3. `cmvComposition(cycle)`

```ts
export function cmvComposition(cycle: Cycle): { arcs: RingArc[]; legend: RingLegendLine[] }
```

Lê `cycle.composition`, nesta ordem (D2): `unexplained` "Não explicado", `production` "Produção", `adjustments` "Ajustes", `losses` "Perdas", `others` "Outros" (só se ≠ 0), `sales` "Vendas" (`null`, sempre). Regra Q2-A:
- parte > 0: fatia, proporcional à soma das partes positivas, e linha acima do divisor;
- parte = 0: linha acima do divisor com "R$ 0,00" e sem fatia (exceto `others`, que some);
- parte < 0: sem fatia; linha abaixo do divisor, `reduces: true`, com o valor sem sinal e "−" na tela;
- `surpluses > 0`: linha "Sobras" abaixo do divisor, `reduces: true`.
- Sem parte positiva: `arcs` vazio (o `CmvRing` desenha o trilho).

O anel mostra as saídas brutas; o centro mostra o `total`. A legenda fecha a conta: soma das linhas acima − soma das linhas abaixo = `total` (identidade garantida pela Stock-Count 33; testada aqui com a fixture).

### 12.4. `sumMoney`

Sem a cascata e a ponte, `sumMoney` (`utils/report.ts`) fica sem uso no código de produção: apagar a função e a reexportação. Conferir com `grep` antes de apagar.

## 13. Respostas do usuário (2026-12-13)

| # | Pergunta | Resposta |
|---|----------|----------|
| Q1 | Onde calcular "Não explicado"? | **B:** todos os dados vêm do backend. Os campos `stock_value`, `stock_cmv_percent` e `composition` entram no contrato pela Stock-Count 33 |
| Q2 | Sobras, "Outros" e partes negativas na composição | **A:** "Outros" vira fatia; Sobras e partes negativas ficam abaixo de um divisor, com "−" e sem fatia; o anel mostra as saídas brutas e o centro o CMV |
| Q3 | Onde vale a troca "CMV fechado" → "CMV total" | **A:** só no bloco da equação |
| Q4 | A linha-ponte "Soma dos insumos…" | **A:** sai, como no frame |
| Q5 | Compras que cruzam a fatia do CMV | **A:** fundo azul-claro só sobre o Estoque final; sobre o CMV, só listras e contorno |

## 14. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A tela não calcula valor nem percentual: só a geometria do anel | Q1-B |
| D2 | Ordem fixa da composição: Não explicado, Produção, Ajustes, Perdas, Outros, Vendas | Ordem do frame; "Outros" logo antes de Vendas por ser residual |
| D3 | "Produção" = `composition.production` (o semi que saiu) | Termo do usuário; o backend já entrega com esse nome (Stock-Count 33 D2) |
| D4 | O percentual do anel do estoque é o `stock_cmv_percent` da API, base saldo inicial + compras | Pedido do usuário; o arredondamento é do backend (Stock-Count 33 D4) |
| D5 | Anel do estoque só com estoque do ciclo positivo e `0 ≤ CMV ≤ estoque do ciclo`; fora disso, legenda sem anel e sem a frase | CMV negativo (sobra maior que o consumo) ou ciclo sem estoque não cabem num anel de partes |
| D6 | Responsivo: equação em linha a partir de `md`; anéis lado a lado a partir de `lg`; dentro do cartão, anel e legenda lado a lado a partir de `sm` | O frame só tem 1280 px; segue o padrão da Stock-Count 13 |
| D7 | Cores sem token (slate-700, teal-600, amber-500, rose-600, indigo-500, sky-100) pela paleta padrão do Tailwind 4 (`fill-slate-700`, `bg-teal-600`…), num mapa `TONE_CLASS` do componente; com token: `primary`, `border-strong`, `info`, `primary-hover` | A regra do frontend proíbe cor arbitrária (`[#hex]`) quando há token; criar tokens em `shared/assets/style.css` seria mudança fora do módulo |
| D8 | Nota do custo médio continua só com parcial no ciclo | D3 da Stock-Count 32; o frame a mostra sempre, divergência já registrada na Revisão 6 (d) da Stock-Count 32 |
| D9 | Nome do componente `CycleCmvCard` (o `WeekCmvCascade` muda de nome) | Não é mais cascata nem semana; o arquivo é reescrito inteiro |

## 15. Ajustes em outras specs

- **Stock-Count 32** (concluída): nota de revisão ao concluir esta spec: "§10.7: o cartão 'CMV do ciclo' passou a seguir o G01i-1 novo (`2064:1373`), com a equação e os anéis do estoque e da composição, sem a cascata, a barra e a linha-ponte do 'Consumo por insumo' (Stock-Count 34)".

## 16. Critérios de aceite

- [x] Com ciclo fechado, o cartão mostra a equação com "Saldo inicial", "Compras", "Saldo final" e "CMV total" e os valores do ciclo (casos 1 e 2).
- [x] O anel do estoque usa `stock_value` como total, as fatias CMV e Estoque final e as compras listradas no trecho final; a legenda não tem percentual; a frase "CMV: {p}% do estoque do ciclo." usa o `stock_cmv_percent` da API (casos 3, 4, 11, 12, 15 e 18).
- [x] O anel da composição lê `composition`: Não explicado, Produção, Ajustes, Perdas e Vendas com "–" (casos 5, 6 e 17).
- [x] Sobras, "Outros" e partes negativas seguem a Q2-A, e a legenda fecha com o CMV total (casos 7 e 17).
- [x] Nenhum valor em R$ ou percentual é calculado no cliente: o cartão não lê `parts` (caso 13).
- [x] Sem cascata, sem legenda Aumenta/Reduz, sem barra "Valor de estoque", sem "Exato", "faturamento" ou percentual de vendas (caso 8).
- [x] Estados sem ciclo fechado e a nota do custo médio continuam como na Stock-Count 32 (casos 9 e 10).
- [x] O "Consumo por insumo" não tem mais a linha-ponte (caso 21).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam no frontend.
- [x] No navegador (skill `verify`, 1280 px e 375 px), com o backend da Stock-Count 33: o cartão bate com o frame `2064:1373`, com os textos do §4.3, e empilha no celular sem rolagem horizontal.

## 17. Casos de teste

Fixture: `CYCLE_CT0041` (`REPORT.cycle`) de `test-support/fixtures`, com os números do frame (§4).

### 17.1. `components/CycleCmvCard.test.ts`

1. Ciclo fechado: título "CMV do ciclo", período, selo "CMV fechado", rótulos da equação `['Saldo inicial', 'Compras', 'Saldo final', 'CMV total']` e `eq-value` `['R$ 927,70', 'R$ 80,00', 'R$ 232,00', 'R$ 775,70']`.
2. O rótulo da seção é "Cálculo do CMV" e não há "Compras · Entrada" nem "Ficou".
3. Anel do estoque: `ring-total` "Total R$ 1.007,70", centro "R$ 1.007,70" e "estoque do ciclo"; legenda `cmv` R$ 775,70, `stock` "Estoque final" R$ 232,00, `purchases` R$ 80,00, `opening` R$ 927,70, sem "%" nas linhas.
4. Frase `stock-share`: "CMV: 77,0% do estoque do ciclo."; com `stock_cmv_percent: '65.4'` na fixture, "CMV: 65,4% do estoque do ciclo." (o valor vem da API, não da conta).
5. Anel da composição: `ring-total` "Total R$ 775,70", centro "R$ 775,70" e "CMV TOTAL"; legenda na ordem `['unexplained', 'production', 'adjustments', 'losses', 'sales']` com `['R$ 678,70', 'R$ 81,80', 'R$ 12,00', 'R$ 3,20', '–']`.
6. Vendas sempre "–", mesmo com `revenue` preenchido (147).
7. Com `composition.surpluses: '10.00'`, `composition.others: '-5.00'` e `total: '760.70'`: abaixo do divisor, "Sobras − R$ 10,00" e "Outros − R$ 5,00"; nenhuma das duas tem fatia.
8. Sem cascata, barra ou legenda antiga: nenhum `cascade-line`, `bar-spent`, "Aumenta o CMV", "Reduz o CMV", "Exato", "faturamento".
9. `first_closing`, `incomplete` e `not_a_closing`: só o aviso, sem `R$` (textos da Stock-Count 32).
10. Nota do custo médio só com `partial_counts > 0`.
11. Ciclo sem estoque (`stock_value: '0.00'`, `stock_cmv_percent: null`): `ring-empty` no estoque, sem `stock-share`; a composição mostra o trilho.
12. CMV negativo (`total: '-30.00'`, `stock_cmv_percent: '-3.0'`): sem anel do estoque e sem frase; a legenda mostra os valores.
13. Com `parts` zerados na fixture e `composition` intacta, o cartão mostra os mesmos valores do caso 5 (não lê `parts`).

### 17.2. `components/CmvRing.test.ts`

14. Desenha um `path` por arco, com a classe do tom, e o traço do topo só com `tickAtTop`.
15. Com `overlay`, um `pattern` com id único por instância (duas instâncias na mesma página não repetem o id) e o contorno tracejado; com `under` dentro do trecho, o fundo azul-claro só cobre a parte depois de `under`.
16. Sem arcos, só o `ring-track`.

### 17.3. `utils/cmv.test.ts`

17. `cmvComposition`: com a fixture, linhas acima − linhas abaixo = `cycle.total`; idem com sobras, "Outros" negativo e ajuste negativo (casos fixos coerentes).
18. `stockRing`: arcos `cmv` 0 → 0,7698 e `stock` 0,7698 → 1; `purchases` de 0,9206 a 1 com `under` 0,7698; `drawable` falso com `stock_value` 0 e com CMV < 0; sem `purchases` com compras 0.
19. `ringArcPath`: meia volta usa `large-arc` 0, mais de meia volta usa 1; volta inteira sai em dois arcos (pelo `CmvRing`).
20. `cycleSchema` aceita o ciclo com `composition`, `stock_value` e `stock_cmv_percent` `null`, e recusa o ciclo sem `composition`.

### 17.4. `views/CountReportView.test.ts`

21. Ciclo fechado: monta o `cycle-cmv` e o "Consumo por insumo", sem `bridge`.
22. Parcial: sem `cycle-cmv`, com o aviso e a tabela (como hoje).
