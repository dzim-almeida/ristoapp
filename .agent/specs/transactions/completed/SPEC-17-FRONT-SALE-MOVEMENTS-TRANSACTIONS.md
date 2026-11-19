# Transactions 17 — Movimentações com "Consumo por venda" (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 16 |
| Bloqueia     | Sales 06 em ambiente real (roteiro §3.2) |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisão 35 e fatos F13 e F14; [Transactions 12](./SPEC-12-FRONT-PRODUCTION-LEDGER-TRANSACTIONS.md) (o mesmo desenho para a produção); sem frame próprio no Figma (ver §3) |

> **Revisão 1 (2026-11-19) — implementação:** (1) `MovementReference` traz só as classes comuns (mono, cor, foco); tamanho e peso vêm do chamador por `class` (tabela `text-xs font-bold`, painel `font-semibold`), para as classes da OP não mudarem. (2) O rótulo do painel ganhou `data-part="reference-label"` e o bloco aparece com `reference` **e** `origin`. (3) O caso 04 já passava antes (o `toListParams` só repassa os campos); o 14 roda o parse real do `service` com o `axios-mock-adapter` e falha com o schema antigo. (4) axe sem violações nas stories `ComVenda` e `Admin`. (5) Fora da lista: `components/MovementTypeBadge.test.ts` (o teste fixa a tabela de tons inteira e ganhou `sale_consumption`); no `MovementsView.test.ts`, a rota `producao-ordem` no router do teste (a linha de OP precisa dela). (6) Revisão `code-review`: aprovado, sem achados.

---

## 1. Objetivo

Fazer a página `/movimentacoes` aceitar as linhas de venda que o backend passa a gravar (Transactions 16 e Inventory 23), **antes** de qualquer confirmação em ambiente real. Hoje o schema zod aceita só `origin: 'production'` (`schemas/movement.schema.ts:51`) e o tipo `movement_type` fixo: uma linha `sale_consumption` derruba a lista inteira com "resposta fora do contrato" (acordo, F13).

1. O schema, os tipos e os rótulos aceitam o tipo `sale_consumption` ("Consumo por venda") e a origem `sales`.
2. O filtro de origem ganha "Vendas"; o filtro de tipo ganha "Consumo por venda".
3. O código do lançamento (`VD-2026-001`) aparece na linha e no painel de detalhes, como link para o lançamento (admin, quando a rota existir) ou texto.
4. O painel de detalhes explica que a linha só se desfaz pelo lançamento inteiro.

## 2. Escopo

**Dentro do escopo**
- `features/movements`: schemas, tipos, constantes, rótulos, componente da referência, tabela, filtros, painel de detalhes, fixtures e stories.

**Fora do escopo**
- Estornar o lançamento: Sales 08 e Sales 15. A tela de Movimentações **não** ganha botão de estorno para linha de venda (acordo §7).
- Rota `/vendas/:postingId`: Sales 10. Até lá o código aparece como texto (§9.4).
- Cards do topo: o backend já soma a venda em "Saídas" (Transactions 16 D1); o frontend não muda.
- Modal "Nova Movimentação": não lança venda (o tipo é recusado pelo backend com `422`).

## 3. Inventário do Figma

Não há frame de Movimentações com venda: o design existente da página (Transactions 10) é reaproveitado sem mudança de layout. O que muda são textos e uma opção de filtro.

| Elemento | Vira |
|----------|------|
| Selo do tipo | `BaseBadge` tom `neutral` (o mesmo da Saída), texto "Consumo por venda" |
| Coluna "Motivo" | O código do lançamento, em mono, acima do motivo (como o código da OP, Transactions 12 D1) |
| Filtro "Todas as origens" | Ganha a opção "Vendas" |
| Filtro "Todos os tipos" | Ganha a opção "Consumo por venda", depois de "Saída" |
| Rodapé do painel de detalhes | Nota: "Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas." (admin) |
| Painel de detalhes | Linha "Lançamento de vendas" com o código, no lugar de "Ordem de produção" |

## 4. Arquivos afetados e estrutura

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/components/MovementReference.vue` | criar | O código da OP ou do lançamento, com ou sem link (§9.4) |
| `frontend/src/features/movements/components/MovementsTable.vue` | alterar | Célula do motivo usa `MovementReference` |
| `frontend/src/features/movements/components/MovementDetailsDrawer.vue` | alterar | Linha da referência e nota da venda (§9.5) |
| `frontend/src/features/movements/components/MovementTypeBadge.vue` | alterar | Tipo da prop `origin` |
| `frontend/src/features/movements/schemas/movement.schema.ts` | alterar | Tipo e origem novos (§7) |
| `frontend/src/features/movements/schemas/filters.schema.ts` | alterar | Palavras `vendas` e `consumo-venda` na URL (§9.3) |
| `frontend/src/features/movements/constants.ts` | alterar | Rótulo, tom, opções de filtro, `ORIGIN_QUERY`, `POSTING_ROUTE_NAME`, `SALE_NOT_REVERSIBLE` (§9.1) |
| `frontend/src/features/movements/types.ts` | alterar | `MovementOrigin`, `MovementTypeFilter` |
| `frontend/src/features/movements/utils.ts` | alterar | `typeLabel` com o tipo de origem novo |
| `frontend/src/features/movements/fixtures.ts` | alterar | `saleConsumptionMovement` |
| `frontend/src/features/movements/views/MovementsView.stories.ts` | alterar | Story "ComVenda" |
| `frontend/src/features/movements/components/MovementReference.test.ts` | criar | Casos 06 a 09 |
| `frontend/src/features/movements/schemas/movement.schema.test.ts` | alterar | Casos 01 e 02 |
| `frontend/src/features/movements/schemas/filters.schema.test.ts` | alterar | Casos 03 e 04 |
| `frontend/src/features/movements/utils.test.ts` | alterar | Caso 05 |
| `frontend/src/features/movements/components/MovementsTable.test.ts` | alterar | Caso 10 |
| `frontend/src/features/movements/components/MovementDetailsDrawer.test.ts` | alterar | Casos 11 a 13 |
| `frontend/src/features/movements/views/MovementsView.test.ts` | alterar | Casos 14 a 16 |

Conferido no código (2026-11-18): o schema aceita só `z.literal('production')` (`movement.schema.ts:51`); `typeLabel` recebe `'production' | null` (`utils.ts:189`); a URL só conhece `origem=producao` (`filters.schema.ts:22,48,62`); o link da OP está duplicado em `MovementsTable.vue:106-113` e `MovementDetailsDrawer.vue:72-83`; a nota da produção está em `MovementDetailsDrawer.vue:118-121`; `useAuthStore` é a única importação permitida de `auth` (README da feature); a rota `movimentacoes` tem `roles: ['admin', 'stockist']` (`route.ts:11`).

## 5. Rota e navegação

Nenhuma rota nova. A URL guarda os filtros novos: `?origem=vendas` e `?tipo=consumo-venda` (palavras em português, como as de hoje).

## 6. Contrato consumido

`GET /inventory/movements` e `GET /inventory/movements/summary` (Transactions 16 §4). Sem rota nova.

| Código | Onde aparece |
|--------|--------------|
| `SALE_MOVEMENT_NOT_REVERSIBLE` (409) | Não aparece: `is_reversible` é falso e o botão "Estornar" não é oferecido. Se chegar por corrida, o diálogo de estorno já mostra a mensagem do servidor (Transactions 07) |

## 7. Schemas e tipos

```ts
// schemas/movement.schema.ts
export const movementTypeSchema = z.enum([
  'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',
  'production_output',
  // Consumption of a sale posting: written only by the sales contract (Transactions 16)
  'sale_consumption',
])

/** "production" for lines of a production order, "sales" for a sale posting; null on manual lines. */
export const movementOriginSchema = z.enum(['production', 'sales'])
// movementSchema: origin: movementOriginSchema.nullable(),
```

```ts
// types.ts
export type MovementOrigin = 'production' | 'sales'
export type MovementTypeFilter = ... | 'consumo-venda'
```

`MovementType` vem de `z.infer`; o `Record<MovementType, ...>` de `TYPE_LABELS` e `TYPE_TONES` passa a exigir a chave nova (o `vue-tsc` acusa quem esquecer).

## 8. Dados

Sem consulta nova. `toListParams` já manda `origin` e `movement_type`; `TYPE_FILTERS` ganha `'consumo-venda': 'sale_consumption'`.

## 9. Componentes

### 9.1. Constantes (`constants.ts`)

```ts
TYPE_LABELS.sale_consumption = 'Consumo por venda'
TYPE_TONES.sale_consumption = 'neutral'

export const TYPE_OPTIONS = [ ..., { value: 'saida', label: 'Saída' },
  { value: 'consumo-venda', label: 'Consumo por venda' }, { value: 'perda', ... }, ... ]

export const ORIGIN_OPTIONS = [
  { value: null, label: 'Todas as origens' },
  { value: 'production', label: 'Produção' },
  { value: 'sales', label: 'Vendas' },
]

/** URL word of each origin (the URL stays in Portuguese). */
export const ORIGIN_QUERY: Record<MovementOrigin, string> = { production: 'producao', sales: 'vendas' }

/** The posting page, written as text: features do not import each other (Transactions 12 §5). Route of Sales 10. */
export const POSTING_ROUTE_NAME = 'vendas-lancamento'

/** Lines of a sale posting are reversed only with the posting (Transactions 16 D6). */
export const SALE_NOT_REVERSIBLE =
  'Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.'
```

### 9.2. `utils.ts`

`typeLabel(type, origin: MovementOrigin | null)`: igual a hoje (só `production_use` com origem `production` vira "Consumo em OP"); o rótulo de `sale_consumption` vem de `TYPE_LABELS`. Um estorno de lançamento (`reversal` com origem `sales`) continua "Estorno".

### 9.3. `filters.schema.ts`

`origem: z.enum(['producao', 'vendas'])`; `tipo` ganha `'consumo-venda'`. `readMovementsQuery`: `origin: parsed.origem === 'vendas' ? 'sales' : parsed.origem ? 'production' : null`; `toMovementsQuery`: `query.origem = ORIGIN_QUERY[filters.origin]`. Valor desconhecido continua caindo no padrão (`.catch(null)`).

### 9.4. `MovementReference.vue`

Props: `reference: { id, code }`, `origin: MovementOrigin`. Usa `useRouter()` e `useAuthStore()`.

- `origin === 'production'`: o `RouterLink` de hoje, com `data-part="order-link"` e `ORDER_ROUTE_NAME` (nada muda no comportamento nem nas classes).
- `origin === 'sales'`: com `auth.hasRole('admin')` **e** `router.hasRoute(POSTING_ROUTE_NAME)`, um `RouterLink` para `{ name: POSTING_ROUTE_NAME, params: { postingId: reference.id } }` com `data-part="posting-link"`; senão, um `<span data-part="posting-code">` com o mesmo estilo mono sem sublinhado. O estoquista não abre `/vendas` (decisão 2), então vê só o texto.
- Mesmas classes de foco e de fonte do link da OP.

### 9.5. Tabela e painel

- `MovementsTable.vue`, célula do motivo: `<MovementReference v-if="row.reference && row.origin" :reference="row.reference" :origin="row.origin" />` no lugar do `RouterLink` direto.
- `MovementDetailsDrawer.vue`: o bloco "Ordem de produção" vira `<dt>{{ movement.origin === 'sales' ? 'Lançamento de vendas' : 'Ordem de produção' }}</dt>` com o `MovementReference`. O rodapé mostra `PRODUCTION_NOT_REVERSIBLE` quando `origin === 'production'` e `SALE_NOT_REVERSIBLE` quando `origin === 'sales'`, só para o admin (como hoje).
- `MovementTypeBadge.vue`: `origin?: MovementOrigin | null`.
- `MovementActionsMenu.vue` não muda: oferece "Estornar" por `is_reversible`, que é falso na venda.

### 9.6. Fixtures e stories

`fixtures.ts`: `saleConsumptionMovement` (Saída de venda de Filé mignon, `movement_type: 'sale_consumption'`, `origin: 'sales'`, `reference: { id, code: 'VD-2026-001' }`, `is_reversible: false`, `total_value` negativo; nomes fictícios como as outras fixtures). `MovementsView.stories.ts`: story "ComVenda" com a lista misturada (manual, OP e venda) para o `axe`.

## 10. Ações e erros

Sem ação nova. A lista e o painel só leem. Resposta fora do contrato continua "Não foi possível carregar as movimentações." (Transactions 05); este é o erro que esta spec evita.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Componente `MovementReference` único para OP e venda | O link e o texto de hoje estavam duplicados na tabela e no painel; um terceiro caso sem componente triplicaria |
| D2 | Link do lançamento só para admin e só se a rota existir | `/vendas` é só do admin (decisão 2) e a rota nasce na Sales 10; `RouterLink` com nome inexistente lança erro |
| D3 | Opção "Consumo por venda" no filtro de tipo, além de "Vendas" no de origem | A venda é um tipo próprio (decisão 5); sem a opção, "Saída" não a traz e o usuário não acha só as vendas por tipo |
| D4 | Tom `neutral` no selo | É a mesma natureza da Saída (consumo); o rótulo já a distingue, e não há tom livre que combine |
| D5 | Sem botão de estorno nem atalho para o lançamento no rodapé | Fora do escopo (acordo §7); o código da referência já leva ao lançamento |

## 12. Ajustes em outras specs e regras

- **Teste existente a conferir:** `schemas/filters.schema.test.ts` (caso "reads and writes the production output type and the origin") continua passando; `origem: 'x'` continua `null`.
- **Transactions 12:** "Revisão N — `MovementReference` substitui o link direto; a origem `sales` é aceita (Transactions 17)."
- `docs/transactions/SUMMARY.md`: ao concluir a série, listar o tipo e a origem de venda.
- `frontend/src/features/movements/README.md`: nenhuma linha nova (o componente entra na pasta `components/`, já listada).

## 13. Critérios de aceite

- [ ] Uma resposta com linha `sale_consumption` e `origin: 'sales'` renderiza a lista inteira, sem "resposta fora do contrato".
- [ ] "Consumo por venda" aparece no selo da tabela e do painel; "Vendas" e "Consumo por venda" aparecem nos filtros; a URL guarda `origem=vendas` e `tipo=consumo-venda`.
- [ ] O código `VD-…` aparece na linha e no painel, como link só para o admin com a rota registrada.
- [ ] O admin vê a nota da venda no painel; o estoquista não a vê.
- [ ] O comportamento da OP (link `order-link`, nota, "Consumo em OP") não muda.
- [ ] Casos da §14, `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações na story "ComVenda".

## 14. Casos de teste

**`schemas/movement.schema.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `movementSchema.parse` da fixture de venda | Passa, com `origin: 'sales'` e `reference.code` "VD-2026-001" |
| 02 | Origem `"kitchen"`; tipo `"sale_return"` | Rejeitados |

**`schemas/filters.schema.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 03 | `readMovementsQuery({ origem: 'vendas', tipo: 'consumo-venda' })` | `origin: 'sales'`, `type: 'consumo-venda'`; `toMovementsQuery` devolve a URL de volta |
| 04 | `toListParams` com `type: 'sale_consumption'` e `origin: 'sales'` | Manda `movement_type` e `origin` |

**`utils.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 05 | `typeLabel('sale_consumption', 'sales')`, `typeLabel('reversal', 'sales')`, `typeLabel('production_use', 'production')` | "Consumo por venda", "Estorno", "Consumo em OP" |

**`components/MovementReference.test.ts`** (router de memória, como `MovementsTable.test.ts`)

| # | Caso | Esperado |
|---|------|----------|
| 06 | Origem `production` | `RouterLink` `order-link` para `producao-ordem`, igual a hoje |
| 07 | Origem `sales`, admin, rota `vendas-lancamento` registrada | `posting-link` com `href` do lançamento |
| 08 | Origem `sales`, admin, sem a rota registrada | `posting-code` (texto), sem link e sem erro |
| 09 | Origem `sales`, estoquista, rota registrada | `posting-code` (texto) |

**`components/MovementsTable.test.ts` e `MovementDetailsDrawer.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 10 | Tabela com a linha de venda | Selo "Consumo por venda", código "VD-2026-001" na coluna do motivo, menu sem "Estornar" |
| 11 | Painel da linha de venda (admin) | Rótulo "Lançamento de vendas", nota `SALE_NOT_REVERSIBLE` visível |
| 12 | Painel da linha de venda (estoquista) | Sem a nota |
| 13 | Painel da linha de OP (admin) | Nota da produção e "Ordem de produção" como hoje |

**`views/MovementsView.test.ts`**

| # | Caso | Esperado |
|---|------|----------|
| 14 | Lista com linha manual, de OP e de venda | As três linhas renderizam; sem alerta de erro |
| 15 | Escolher "Vendas" no filtro de origem | A chamada leva `origin=sales`; a URL ganha `origem=vendas` |
| 16 | Escolher "Consumo por venda" no filtro de tipo | A chamada leva `movement_type=sale_consumption`; a URL ganha `tipo=consumo-venda` |
