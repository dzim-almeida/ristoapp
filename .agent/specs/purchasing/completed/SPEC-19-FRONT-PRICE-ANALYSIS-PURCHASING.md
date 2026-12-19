# Purchasing 19 — Análise de preços da compra Concluída (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 08](./SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) e [09](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) de frontend (`PurchaseReceive`, a compra Concluída em leitura); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (base da série); backend [Purchasing 13](./SPEC-13-PRICE-ANALYSIS-PURCHASING.md) **com a Revisão 1** (`quantity_effect`, `without_reference_paid`, `not_received_estimated`, `estimated_total` por linha) |
| Bloqueia     | — (a Purchasing 18 liga para a vista pelo menu ⋯; funciona antes desta spec abrindo a compra) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 9, 10, 16, 17, 21 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) A-01 a A-03; decisão 7 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [aprendizado do contrato](../../../docs/purchasing/learn/2026-12-19-design-field-without-contract-check-first.md). Frame **Compra 07 · Análise de preços (compra Concluída)** (`2149:2717`). **Sem frame:** redução de preço, nada recebido, `PURCHASE_NOT_COMPLETED`, celular |


> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Gate:** não verificada contra a pilha real até a Purchasing 13 (backend, com a Revisão 1) estar implementada. Até lá, `axios-mock-adapter` e API simulada no navegador.

> **Desenhos mínimos a aprovar:** os textos sem frame (§8.3, marcados "proposta") e os estados do §9.6.

---

## 1. Objetivo

Na compra **Concluída**, um alternador **"Entregas · Análise de preços"** mostra a comparação entre o **preço de referência** congelado no "Feito" e o **preço pago** em cada entrega (A-01 a A-03): um resumo com **Estimado**, **Pago** e **Diferença**, uma **barra** estimado × pago, um **texto** que separa o efeito do preço ("Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados.") do **resto da diferença** (insumo sem referência, o que não veio, a quantidade), e um **cartão por Pedido** com a tabela por insumo. É só leitura.

## 2. Escopo

**Dentro do escopo**
- Alternador na compra Concluída (`?vista=analise` na URL), entre o cabeçalho e o conteúdo.
- Leitura `GET /purchases/{id}/price-analysis`, schema e `usePriceAnalysis`.
- Resumo (três valores, barra, legenda, explicação) e os cartões por Pedido (cabeçalho com os totais, tabela, rodapé com o efeito do preço no Pedido).
- Textos montados só com os campos da resposta, sem refazer a conta (identidade da Purchasing 13 §6.3).
- Estados: carregando, erro, `PURCHASE_NOT_COMPLETED`, nada recebido, redução de preço, celular.

**Fora do escopo**
- Análise de compra Feita ou Cancelada: não existe (A-01).
- Histórico de preço do insumo, gráficos, ordenação, busca, paginação, detalhe expandido (estoque, mínimo, custo médio): fora (Purchasing 13 §2; `LINKS.md`, "Divergências em relação aos frames antigos").
- Imprimir ou exportar: fora.

---

## 3. Inventário do Figma

Frame **Compra 07 · Análise de preços (compra Concluída)** (`2149:2717`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy). **Comparação visual: não verificada contra o frame.**

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Breadcrumb | "Início › Compras › CP-0041" | "Início › Compras › Compra" (título estático, Purchasing 06 §5) |
| Cabeçalho | "Voltar para Compras"; nome + selo "Concluída"; "CP-0041 · Feita em 12/12/2026 às 09:10 por Marina Lopes · Concluída em 16/12/2026" | O cabeçalho da Purchasing 09, sem mudança |
| Alternador | `BaseSegmentedControl` "Entregas" · "Análise de preços" | Igual (`legend` "Visão da compra", tom `brand`) |
| Resumo (`BaseCard`) | Três blocos com divisória: "Estimado na compra" R$ 236,00 · "Pago" R$ 255,70 · "Diferença" +R$ 19,70 | Igual; legendas no §9.2 (D6) |
| Barra | "Estimado" (833 px de 902) + "Diferença (a mais)" (69 px, vermelho) | Barra própria de dois segmentos (§9.3) |
| Legenda | ● "Estimado R$ 236,00" · ● "Pago a mais R$ 19,70" · "Pago R$ 255,70 · 108,3% do estimado" | Igual |
| Explicação | Ícone; "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados."; "O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio." | Igual (§8.3) |
| Cartão por Pedido | `BaseIconTile` (`Truck`), nome do fornecedor, "4 insumos"; à direita "Estimado R$ 95,80", "Pago R$ 114,90", "Diferença +R$ 19,10" | Igual; "Sem fornecedor" por último |
| Colunas | INSUMO · RECEBIDO · REFERÊNCIA · PAGO · DIFERENÇA POR UN. · IMPACTO | Igual |
| Linha comparada | "Tomate italiano" / "H-008 · Hortifrúti"; "9 kg"; "R$ 5,20/kg"; "R$ 5,60/kg" e "R$ 50,40"; "+R$ 0,40/kg" e "+7,7%"; selo "+R$ 3,60" | Igual |
| Linha sem referência | Selo "Sem referência"; pago "R$ 4,20/kg" e "R$ 42,00"; "—" e "—" | Igual |
| Linha que não veio | Selo "Não veio" (`X`) em RECEBIDO; referência "R$ 2,50/maço"; pago "—"; o motivo "Fornecedor sem estoque na semana"; "fora dos totais" | Igual (§9.4) |
| Linha corrigida | Selo "Valor corrigido" (`Pencil`) sob o nome | Igual (`corrected`) |
| Rodapé do Pedido | Ícone + "Os preços subiram R$ 2,10 (+3,0%) neste Pedido" | Igual |

### 3.1. Campo do frame × campo da API (Purchasing 13 §5, com a Revisão 1)

| Texto do frame | Campo | Situação |
|----------------|-------|----------|
| Estimado na compra, Pago, Diferença | `totals.estimated_total`, `paid_total`, `difference` | Existe |
| "Pago a mais R$ 19,70" e a barra | `difference` (> 0) | Existe |
| "108,3% do estimado" | `paid_total / estimated_total` | **Calculado na tela** (não é refazer a conta: é a razão de dois totais da resposta, só para o texto); sem `estimated_total`, o texto sai |
| "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados." | `totals.price_impact`, `price_impact_percent`, `compared_count` | Existe |
| "O resto da diferença (R$ 17,00)" | `difference − price_impact` | Existe (identidade §6.3 da 13) |
| "+R$ 42,00 de Batata asterix, que não tinha preço de referência" | linhas `received` com `reference_price = null`: `item.name`, `paid_total`; soma em `without_reference_paid` | Existe |
| "−R$ 25,00 de Rúcula, que não veio" | linhas `cancelled`: `item.name`, `estimated_total` (congelado, Revisão 1); soma em `not_received_estimated` | Existe |
| Efeito da quantidade (o frame não mostra) | `totals.quantity_effect` | Existe; texto proposto (§8.3) |
| Por Pedido: Estimado, Pago, Diferença, "neste Pedido" | `orders[].estimated_total`, `paid_total`, `difference`, `price_impact`, `price_impact_percent`; `supplier` | Existe |
| "4 insumos" no Pedido | linhas do Pedido (`items` com o mesmo `supplier.id`) | Contado na tela |
| Recebido "9 kg" | `received_quantity_display` + `item.unit` | Existe |
| Referência, Pago por unidade e total | `reference_price`, `paid_unit_price`, `paid_total` | Existe |
| Diferença por un. e % | `unit_difference`, `unit_difference_percent` | Existe |
| Impacto | `price_impact` | Existe |
| "Valor corrigido", "Não veio", motivo | `corrected`, `status = cancelled`, `cancel_reason` | Existe |

Nenhum campo faltando: a Revisão 1 da Purchasing 13 cobriu o que o frame pede.

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| "CP-0041" no breadcrumb | Título dinâmico | "Compra" (estático) |
| Unidade "maço" ("R$ 2,50/maço") | Exemplo | Unidades do sistema |
| "Não veio" para toda linha cancelada | A linha que não veio | A API junta "não veio" e "recebimento estornado" em `cancelled`; a tela mostra "Não veio" com o motivo (o da estornada é o motivo do estorno). Ver D5 |
| Topbar desenhado no frame | Casca | `AppHeader` existente |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                               # ALTERAR — textos, tons e a chave priceAnalysis (§8.1)
├── types.ts                                   # ALTERAR — PriceAnalysis, PriceAnalysisLine, PriceAnalysisTotals (z.infer)
├── utils.ts                                   # ALTERAR — textos da análise (§8.3)
├── utils.test.ts                              # ALTERAR — casos 1 a 9
├── service.ts                                 # ALTERAR — getPriceAnalysis (§8.2)
├── service.test.ts                            # ALTERAR — caso 10
├── schemas/
│   ├── price-analysis.schema.ts               # CRIAR — §7
│   └── price-analysis.schema.test.ts          # CRIAR — casos 11 e 12
├── composables/
│   └── usePriceAnalysis.ts                    # CRIAR — a leitura, só com a vista aberta
├── components/
│   ├── PurchaseReceive.vue                    # ALTERAR — alternador na Concluída e a vista da análise (§9.1)
│   ├── PurchaseReceive.test.ts                # ALTERAR — casos 13 a 16
│   ├── PriceAnalysisPanel.vue                 # CRIAR — a vista: resumo e Pedidos (§9.2)
│   ├── PriceAnalysisPanel.test.ts             # CRIAR — casos 17 a 22
│   ├── PriceAnalysisBar.vue                   # CRIAR — a barra de dois segmentos (§9.3)
│   ├── PriceAnalysisOrderCard.vue             # CRIAR — um Pedido (§9.4)
│   └── PriceAnalysisOrderCard.test.ts         # CRIAR — casos 23 a 27
```

README da feature ganha as linhas novas.

Conferido no código (2026-12-19): `PurchaseView` escolhe `PurchaseReceive` para toda situação que não é rascunho (`views/PurchaseView.vue:29`); `PurchaseReceive` tem o cabeçalho com o nome, o selo e a linha "CP-… · Feita em …" (`components/PurchaseReceive.vue:170-173`) e o conteúdo da Concluída em leitura (Purchasing 09); `BaseSegmentedControl` no tom `brand` (Purchasing 05 §9.1); `BaseProgress` tem um valor só (`role="progressbar"`, UI 17), sem segmento de cor própria: a barra de dois segmentos fica na feature (D3); `formatMoney`, `formatDecimal` e `compareDecimal` em `shared/utils/decimal.ts`; `UNIT_LABELS` e `itemMeta` em `utils.ts`; `orderKey` e `sortOrders` (ordem dos Pedidos) em `utils.ts:533-536`.

---

## 5. Rota e navegação

Sem rota nova. Em `compras-compra` (`/compras/:purchaseId`):

- Parâmetro `vista`: `analise` abre a Análise; ausente (ou outro valor), "Entregas". Só vale na compra **Concluída**; nas outras situações é ignorado.
- Trocar de vista grava a URL com `router.replace` (sem empilhar histórico); recarregar mantém a vista.
- O menu ⋯ da Visão Geral (Purchasing 18) abre a compra já com `?vista=analise`.

---

## 6. Contrato consumido

| Chamada | Resposta | Erros tratados |
|---------|----------|----------------|
| `GET /purchasing/purchases/{purchase_id}/price-analysis` | `SuccessResponse[PriceAnalysisOut]` (Purchasing 13 §5) | `PURCHASE_NOT_COMPLETED` (409), `PURCHASE_NOT_FOUND` (404), `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE` |

- Valores em R$ com 2 casas; preços por unidade de exibição com 4 casas (a tela mostra 2, `formatMoney`); percentuais com 1 casa; todos como texto (`decimalText`).
- Sinais: `unit_difference`, `price_impact` e `difference` positivos = **pagou mais**.
- A leitura só acontece com a vista aberta (`enabled`), e a resposta fica em cache por compra (`purchasingKeys.priceAnalysis(id)`); a compra Concluída não muda, exceto por um cancelamento posterior, que invalida `purchasingKeys.all`.

---

## 7. Schemas — `schemas/price-analysis.schema.ts`

```ts
import { z } from 'zod'

import { decimalText, isoDateTime, itemRefSchema, referenceSourceSchema, supplierRefSchema } from './purchase.schema'

const totalsShape = {
  estimated_total: decimalText,
  paid_total: decimalText,
  difference: decimalText,
  compared_estimated: decimalText,
  compared_paid: decimalText,
  price_impact: decimalText,
  price_impact_percent: decimalText.nullable(),
  quantity_effect: decimalText, // Purchasing 13 revision 1
  without_reference_paid: decimalText,
  not_received_estimated: decimalText,
}

export const priceAnalysisLineSchema = z.object({
  purchase_item_id: z.uuid(),
  position: z.number().int().nonnegative(),
  item: itemRefSchema,
  supplier: supplierRefSchema.nullable(),
  status: z.enum(['received', 'cancelled']),
  cancel_reason: z.string().nullable(),
  ordered_quantity_display: decimalText,
  received_quantity_display: decimalText.nullable(),
  received_at: isoDateTime.nullable(),
  received_without_supplier: z.boolean(),
  corrected: z.boolean(),
  reference_price: decimalText.nullable(),
  reference_source: referenceSourceSchema.nullable(),
  paid_unit_price: decimalText.nullable(),
  unit_difference: decimalText.nullable(),
  unit_difference_percent: decimalText.nullable(),
  estimated_total: decimalText.nullable(),
  estimated_for_received: decimalText.nullable(),
  paid_total: decimalText.nullable(),
  price_impact: decimalText.nullable(),
})

export const priceAnalysisSchema = z.object({
  purchase_id: z.uuid(),
  code: z.string().regex(/^CP-\d{4,}$/),
  name: z.string().min(1),
  placed_at: isoDateTime,
  completed_at: isoDateTime,
  totals: z.object(totalsShape),
  items_count: z.number().int().nonnegative(),
  compared_count: z.number().int().nonnegative(),
  without_reference_count: z.number().int().nonnegative(),
  cancelled_count: z.number().int().nonnegative(),
  corrected_count: z.number().int().nonnegative(),
  orders: z.array(z.object({ ...totalsShape, supplier: supplierRefSchema.nullable() })),
  items: z.array(priceAnalysisLineSchema),
})
```

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const PURCHASE_VIEW_OPTIONS = [
  { value: 'deliveries', label: 'Entregas' },
  { value: 'analysis', label: 'Análise de preços' },
] as const
export const ANALYSIS_NAMES_MAX = 2 // up to two items by name in "o resto da diferença"; more become "N insumos" (proposal)
// purchasingKeys gains:
priceAnalysis: (purchaseId: string) => ['purchasing', 'price-analysis', purchaseId] as const,
```

### 8.2. Service e composable

- `purchaseService.getPriceAnalysis(purchaseId): Promise<PriceAnalysis>` (`GET /purchasing/purchases/{id}/price-analysis`, validado com `priceAnalysisSchema`).
- `usePriceAnalysis(purchaseId, enabled)`: `useQuery` com `purchasingKeys.priceAnalysis(id)`, `enabled`; sem nova tentativa em `PURCHASE_NOT_COMPLETED` e `PURCHASE_NOT_FOUND`.

### 8.3. `utils.ts` (acréscimos, funções puras; nenhuma soma de valores da resposta)

```ts
signedMoney(value: string): string // "+R$ 19,70" | "−R$ 25,00" (U+2212) | "R$ 0,00"
signedPercent(value: string | null): string | null // "+7,7%" | "−6,3%" | "0,0%"
impactTone(value: string | null): 'danger' | 'success' | 'neutral' // paid more | paid less | equal or none
paidShareText(totals): string | null // "Pago R$ 255,70 · 108,3% do estimado"; null when estimated_total is 0
priceEffectText(totals, comparedCount, scope: 'purchase' | 'order'): string
  // purchase, > 0: "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados."   (approved)
  // purchase, < 0: "Os preços baixaram R$ 2,70 (−1,3%) nos 5 insumos comparados."  (approved: "subiram/baixaram")
  // order, > 0:   "Os preços subiram R$ 2,10 (+3,0%) neste Pedido"                  (approved)
  // order, < 0:   "Os preços baixaram R$ 2,10 (−3,0%) neste Pedido"
  // = 0 with compared lines: "Os preços ficaram iguais nos N insumos comparados." / "… neste Pedido" (proposal)
  // no compared line: "Nenhum insumo tinha preço de referência para comparar." / "Nenhum insumo comparado neste Pedido." (proposal)
  // "no 1 insumo comparado" in the singular; percent omitted when price_impact_percent is null
restText(analysis): string | null
  // null when difference − price_impact is 0
  // "O resto da diferença (R$ 17,00) não é preço: " + parts joined with ", " and " e " + "."   (approved opening)
  //  without reference (received, reference_price null), up to ANALYSIS_NAMES_MAX by name:
  //    "+R$ 42,00 de Batata asterix, que não tinha preço de referência"   (approved)
  //    more: "+R$ {without_reference_paid} de N insumos sem preço de referência"   (proposal)
  //  did not come (cancelled with estimated_total):
  //    "−R$ 25,00 de Rúcula, que não veio"   (approved)
  //    more: "−R$ {not_received_estimated} de N insumos que não vieram"   (proposal)
  //  quantity (quantity_effect ≠ 0):
  //    "+R$ X porque chegou mais do que o pedido" | "−R$ X porque chegou menos do que o pedido"   (proposal)
orderLines(analysis, order): PriceAnalysisLine[] // the order's lines: received by position, then cancelled (frame)
analysisItemsNoun(count): '1 insumo' | 'N insumos'
```

A soma das parcelas fecha com o "resto" pela identidade da Purchasing 13 §6.3; a tela só escolhe o texto de cada parcela que não é zero.

---

## 9. Componentes

### 9.1. `PurchaseReceive.vue`

Só com `purchase.status === 'completed'`: abaixo do cabeçalho, `BaseSegmentedControl` (`legend` "Visão da compra", `tone="brand"`, `PURCHASE_VIEW_OPTIONS`) ligado a `?vista`. "Entregas" mostra o conteúdo de hoje (Purchasing 08 e 09); "Análise de preços" troca o conteúdo por `PriceAnalysisPanel`. O cabeçalho e o aviso da compra fechada (`PurchaseClosedNotice`) ficam nas duas vistas. Nas outras situações, nada muda.

### 9.2. `PriceAnalysisPanel.vue`

Prop `purchaseId`. Lê com `usePriceAnalysis`.

1. **Resumo** (`BaseCard`): três blocos (em coluna no celular, com divisória no `sm`): "Estimado na compra" (`formatMoney(totals.estimated_total)`), "Pago" (`formatMoney(paid_total)`), "Diferença" (`signedMoney(difference)`, no tom `impactTone`). Abaixo de cada valor, a legenda aprovada em cinza (D6): "preço de referência no Feito", "soma das entregas recebidas", "pago − estimado".
2. `PriceAnalysisBar` e a legenda: ● "Estimado {R$}" · ● "Pago a mais {R$}" (só com `difference > 0`) ou ● "Pago a menos {R$}" (proposta, com `difference < 0`) · `paidShareText`.
3. **Explicação** (bloco com fundo `surface-muted`, `Info`): `priceEffectText(totals, compared_count, 'purchase')` e, abaixo, `restText` quando não é nulo.
4. Um `PriceAnalysisOrderCard` por item de `orders` (a ordem da API: fornecedores por nome, "Sem fornecedor" por último).

### 9.3. `PriceAnalysisBar.vue`

Props `estimated`, `paid`. Barra de 12 px, cantos arredondados, `role="img"` com `aria-label` igual ao `paidShareText`.
- Pago **acima** do estimado (frame): o segmento "Estimado" (`brand`) ocupa `estimado / pago` da largura e o "Pago a mais" (`danger`) o resto.
- Pago **abaixo** (sem frame, **proposta**): a barra inteira é o estimado; o segmento "Pago" (`brand`) ocupa `pago / estimado` e o resto fica no fundo `surface-muted` ("Pago a menos").
- Pago igual: um segmento só. Estimado 0: a barra não aparece.
As larguras são proporções de dois totais da resposta (texto → número só para o estilo).

### 9.4. `PriceAnalysisOrderCard.vue`

Props `order`, `lines`. `BaseCard`:
- Cabeçalho: `BaseIconTile` (`Truck`), o nome do fornecedor (ou "Sem fornecedor") e `analysisItemsNoun(lines.length)` embaixo; à direita, três pares rótulo/valor: "Estimado", "Pago", "Diferença" (`signedMoney`, no tom `impactTone`).
- Tabela (`BaseTable`, `caption` "Análise de preços de {fornecedor}"):

| Coluna | Recebida comparada | Recebida sem referência | Não veio (`cancelled`) |
|--------|-------------------|--------------------------|------------------------|
| INSUMO | Nome, `itemMeta`; "Valor corrigido" (`BaseBadge` `info`, `Pencil`) com `corrected`; "Recebido sem fornecedor" (`neutral`, proposta) com `received_without_supplier` | igual | Nome, `itemMeta` |
| RECEBIDO | "9 kg" | "10 kg" | `BaseBadge` `neutral` com `X` "Não veio" |
| REFERÊNCIA | "R$ 5,20/kg" | `BaseBadge` `amber` "Sem referência" | "R$ 2,50/kg" (a congelada) ou "Sem referência" |
| PAGO | "R$ 5,60/kg" e, embaixo, "R$ 50,40" | igual | "—" |
| DIFERENÇA POR UN. | `signedMoney(unit_difference)/kg` e `signedPercent` embaixo | "—" | O motivo (`cancel_reason`), em cinza, com quebra |
| IMPACTO | `BaseBadge` com `signedMoney(price_impact)` no tom `impactTone` | "—" | "fora dos totais" em cinza |

- Rodapé: `Info` + `priceEffectText(order, comparados do Pedido, 'order')`.
- Celular: cada linha vira cartão (nome e selos; "Recebido 9 kg · Referência R$ 5,20/kg"; "Pago R$ 5,60/kg · R$ 50,40"; "Diferença +R$ 0,40/kg (+7,7%) · Impacto +R$ 3,60"); o cabeçalho empilha os três totais.

### 9.5. Tons (D4)

Pagou mais: `danger`. Pagou menos: `success`. Igual ou sem valor: `neutral`. Vale para a Diferença do resumo e dos Pedidos e para o selo de Impacto.

### 9.6. Estados (**proposta, a aprovar pelo usuário**)

| Estado | Mostra |
|--------|--------|
| Carregando | Esqueletos do resumo e de um cartão de Pedido |
| Erro | `BaseAlert` `danger` com a mensagem do servidor e "Tentar novamente" |
| `PURCHASE_NOT_COMPLETED` (a compra deixou de estar Concluída, por exemplo cancelada em outra aba) | `BaseAlert` `info` com a mensagem do servidor ("A análise de preços fica disponível quando a compra é concluída."); a compra é lida de novo e, sem ser Concluída, o alternador some |
| Nada recebido (tudo cancelado) | Resumo com "Pago R$ 0,00", sem a parte vermelha na barra (só o estimado no fundo), a explicação "Nenhum insumo tinha preço de referência para comparar." e o resto ("−R$ X de N insumos que não vieram"); os Pedidos com as linhas "Não veio" |
| Redução de preço | "Os preços baixaram …", Diferença e Impacto em verde, a barra do §9.3 |
| Sem permissão | Guarda de rota → `forbidden` |
| Celular | §9.4; o alternador na largura total |

---

## 10. Ações e erros

| Código | Status | Tela |
|--------|--------|------|
| `PURCHASE_NOT_COMPLETED` | 409 | §9.6 |
| `PURCHASE_NOT_FOUND` | 404 | O estado "Compra não encontrada" da `PurchaseView` (a compra também some) |
| `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE` | — | Alerta com "Tentar novamente" |

Nenhuma escrita.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Alternador dentro da compra Concluída, com `?vista=analise` | Decisão 7 do design; a URL deixa o menu ⋯ (Purchasing 18) abrir direto na Análise e recarregar mantém a vista |
| D2 | A tela não soma valores da resposta; textos pelas parcelas da Purchasing 13 | Revisão 1 da 13 (D10 dela): a identidade fecha no servidor; a tela só escolhe o texto. A razão "N% do estimado" é a única conta, entre dois totais, só para exibir |
| D3 | Barra de dois segmentos na feature, não o `BaseProgress` | O `BaseProgress` tem um valor só e uma cor; a barra do frame tem dois segmentos. Se outra tela pedir, promover numa spec da série UI |
| D4 | Pagou mais em vermelho, menos em verde, igual em neutro | O frame pinta a parte paga a mais de vermelho; a Análise é do ponto de vista de quem paga |
| D5 | Toda linha `cancelled` mostra "Não veio" com o motivo | A API não separa "não veio" de "recebimento estornado" (`AnalysisLineStatus`); o motivo diz qual foi. Separar pediria campo novo na Purchasing 13 (não pedido pelo design) |
| D6 | As legendas aprovadas "preço de referência no Feito", "soma das entregas recebidas" e "pago − estimado" ficam sob os três valores do resumo | Estão na lista de textos aprovados do `LINKS.md`; o frame mostra só o rótulo e o valor. **Proposta, a aprovar** junto com os estados |
| D7 | Até dois insumos pelo nome em cada parcela do resto; mais viram "N insumos" | O texto aprovado nomeia os insumos; com muitos, a frase não caberia. **Proposta, a aprovar** |
| D8 | Linhas que não vieram no fim de cada Pedido | O frame mostra a Rúcula por último; o que foi comparado vem primeiro |

## 12. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 09 de frontend](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md): nota "Revisão N" — a compra Concluída ganha o alternador "Entregas · Análise de preços" (Purchasing 19).
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

---

## 13. Critérios de aceite

- [ ] A compra Concluída mostra "Entregas · Análise de preços"; as outras situações não; `?vista=analise` abre e mantém a Análise.
- [ ] Resumo com Estimado, Pago e Diferença, a barra, a legenda e "Pago R$ X · N% do estimado".
- [ ] "Os preços subiram/baixaram R$ X (Y%) nos N insumos comparados." e o resto da diferença com as parcelas que não são zero, nos textos do §8.3.
- [ ] Um cartão por Pedido ("Sem fornecedor" por último) com os totais, a tabela do §9.4 e "… neste Pedido".
- [ ] Estados do §9.6; 390 px sem rolagem horizontal.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [ ] Navegador (skill `verify`) com a API simulada; pilha real **não verificada** até a Purchasing 13 com a Revisão 1 (backend).

## 14. Casos de teste

Fixtures fictícias com os números do frame: estimado R$ 236,00, pago R$ 255,70, `price_impact` R$ 2,70 (1,3%), 5 comparados, `without_reference_paid` R$ 42,00 (um insumo), `not_received_estimated` R$ 25,00 (um insumo), `quantity_effect` R$ 0,00.

**`utils.test.ts`**
1. `signedMoney`: "19.70" → "+R$ 19,70"; "-25.00" → "−R$ 25,00"; "0.00" → "R$ 0,00".
2. `signedPercent` e `impactTone` para positivo, negativo, zero e nulo.
3. `paidShareText` → "Pago R$ 255,70 · 108,3% do estimado"; estimado 0 → `null`.
4. `priceEffectText` da compra: subiram (o texto aprovado); baixaram; igual; nenhum comparado; singular.
5. `priceEffectText` do Pedido: "Os preços subiram R$ 2,10 (+3,0%) neste Pedido"; percentual nulo sem parênteses.
6. `restText` com os números do frame → "O resto da diferença (R$ 17,00) não é preço: +R$ 42,00 de Batata asterix, que não tinha preço de referência, e −R$ 25,00 de Rúcula, que não veio.".
7. `restText` com três insumos sem referência → "+R$ … de 3 insumos sem preço de referência"; com `quantity_effect` −16,45 → a parcela da quantidade.
8. `restText` com `difference = price_impact` → `null`.
9. `orderLines`: só as do fornecedor do Pedido; "Sem fornecedor" junta as de `supplier` nulo; recebidas por posição e as que não vieram no fim.

**`service.test.ts`**
10. `getPriceAnalysis` chama `/purchasing/purchases/{id}/price-analysis` e valida; sem `quantity_effect` → erro de validação.

**`schemas/price-analysis.schema.test.ts`**
11. Linha cancelada com os campos de recebimento nulos e `estimated_total` preenchido é aceita.
12. `status: 'pending'` é recusado.

**`components/PurchaseReceive.test.ts` (alterar)**
13. Concluída: o alternador com "Entregas" escolhido e o conteúdo de hoje.
14. Escolher "Análise de preços" grava `?vista=analise` e mostra o painel; "Entregas" volta.
15. Feita e Cancelada: sem alternador, mesmo com `?vista=analise` na URL.
16. Abrir com `?vista=analise` na Concluída mostra a Análise direto.

**`components/PriceAnalysisPanel.test.ts`**
17. Resumo: "Estimado na compra R$ 236,00", "Pago R$ 255,70", "Diferença +R$ 19,70" em vermelho, com as legendas.
18. Legenda da barra: "Estimado R$ 236,00", "Pago a mais R$ 19,70", "Pago R$ 255,70 · 108,3% do estimado"; a barra com o `aria-label`.
19. Explicação com as duas frases do frame.
20. Redução: "Os preços baixaram …", Diferença verde, "Pago a menos".
21. Nada recebido: "Pago R$ 0,00", a frase de nenhum comparado e o resto dos que não vieram.
22. `PURCHASE_NOT_COMPLETED`: o alerta `info` com a mensagem do servidor; erro de rede: "Tentar novamente" refaz a leitura.

**`components/PriceAnalysisOrderCard.test.ts`**
23. Cabeçalho: fornecedor, "4 insumos", "Estimado R$ 95,80", "Pago R$ 114,90", "Diferença +R$ 19,10".
24. Linha comparada: "9 kg", "R$ 5,20/kg", "R$ 5,60/kg" e "R$ 50,40", "+R$ 0,40/kg" e "+7,7%", selo "+R$ 3,60" em vermelho.
25. Linha sem referência: "Sem referência", "R$ 4,20/kg" e "R$ 42,00", "—" nas duas últimas.
26. Linha que não veio: "Não veio", a referência, "—", o motivo e "fora dos totais"; corrigida: "Valor corrigido".
27. Rodapé "Os preços subiram R$ 2,10 (+3,0%) neste Pedido"; "Sem fornecedor" no título do Pedido sem fornecedor.

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) a função de Pedido da §8.3 chama-se `analysisOrderLines` (já existe `orderLines` em `utils.ts`, do recebimento); (2) o frame mostra "H-008 · Hortifrúti", mas a referência do insumo na resposta (`itemRefSchema`) não traz a categoria: a linha mostra só "SKU H-008" (`analysisItemMeta`), sem linha quando não há SKU; (3) a cor `brand` do app é vermelha e se confundiria com o vermelho de "Pago a mais": o segmento e o ponto de "Estimado" (e o "Pago" da barra de redução) usam o tom neutro `text-muted`, e o "Pago a menos" o fundo `border`; (4) o resto da diferença negativo aparece com sinal ("O resto da diferença (−R$ 12,00) …") e, com duas ou mais parcelas, a junção é ", e" como no frame; (5) `PurchaseReceive` avisa a `PurchaseView` pelo evento `notCompleted` do painel e relê a compra (`purchasingKeys.purchase`), e sem nova tentativa em qualquer erro (`retry: false`, como as outras leituras da feature); (6) com insumo recebido sem fornecedor sem referência, "Recebido sem fornecedor" aparece como selo `neutral` (proposta aprovada). **Pilha real:** a Purchasing 13 (com a Revisão 1) já está no backend, então a Análise foi verificada no navegador com ela (1280 e 390 px): alternador, `?vista=analise` mantida ao recarregar, resumo, barra, os dois textos, três Pedidos (um "Sem fornecedor"), linha comparada com subida e com baixa, sem referência, "Não veio" com o motivo, compra em que nada veio e a compra Feita sem alternador. Não verificado no navegador: `PURCHASE_NOT_COMPLETED` (só Vitest) e a comparação com o frame `2149:2717`.
