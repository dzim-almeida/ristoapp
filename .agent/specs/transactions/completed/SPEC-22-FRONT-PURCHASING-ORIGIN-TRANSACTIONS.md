# Transactions 22 — Origem "Compras" em Movimentações (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (origem `purchasing` no livro-razão e o erro `PURCHASE_MOVEMENT_NOT_REVERSIBLE`, já implementada); [Purchasing 06 de frontend](../../purchasing/completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (rota `compras-compra`, para o link) |
| Bloqueia     | [Purchasing 08 de frontend](../../purchasing/completed/SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md): entra antes ou junto. A primeira entrega de compra grava Entradas com `origin: "purchasing"`, e hoje a lista de Movimentações recusa essa resposta |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisão 5; [proposta das specs de frontend da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md) §5 ("Fora do desenho e a decidir"), **P1 A aprovada pelo usuário em 2026-12-18**; Transactions 17 (link da referência) e 12 (rotas escritas como texto). Sem frame |

> **Por que é obrigatória, não só desejável:** `movementOriginSchema` (`features/movements/schemas/movement.schema.ts:30`) aceita só `production`, `sales` e `stock_count`. O backend já devolve `"purchasing"` (`StockOrigin`, `inventory/database/model.py:229`). Sem esta spec, a primeira Entrada de uma compra faz a lista inteira de Movimentações cair em "resposta fora do contrato" (aprendizado `_shared/2026-11-06-list-fixture-copied-from-detail.md`).

---

## 1. Objetivo

Movimentações passa a conhecer a origem **Compras**: aceita `origin: "purchasing"` nas respostas; mostra o código da compra (`CP-0042`) como referência, com link para a compra; oferece "Compras" no filtro de origem (`?origem=compras`); e explica, no detalhe, por que a Entrada de compra não se estorna aqui ("só pela compra, em Compras", Inventory 54 §4.2).

## 2. Escopo

**Dentro do escopo**
- `movementOriginSchema` com `purchasing`; `MovementOrigin` acompanha.
- Filtro "Compras" (`ORIGIN_OPTIONS`) e a palavra da URL `compras` (`ORIGIN_QUERY` e `filters.schema.ts`).
- Referência com link para `compras-compra` (`MovementReference`), escrita como texto e protegida por `router.hasRoute`.
- Detalhe (`MovementDetailsDrawer`): rótulo "Compra" e o texto de "não estornável" da origem.
- Fixture de uma Entrada de compra (`fixtures.ts`).

**Fora do escopo**
- Fornecedor da Entrada na tabela ou no detalhe (I-03, sem frame; spec própria).
- Qualquer mudança no backend: a rota `GET /inventory/movements` já aceita e devolve `purchasing` (`schemas/movements.py:209` e `:243`).
- Card de resumo por origem: não existe hoje para nenhuma origem.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/schemas/movement.schema.ts` | alterar | `movementOriginSchema = z.enum(['production', 'sales', 'stock_count', 'purchasing'])` |
| `frontend/src/features/movements/constants.ts` | alterar | `ORIGIN_OPTIONS` com `{ value: 'purchasing', label: 'Compras' }` (depois de "Vendas"); `ORIGIN_QUERY.purchasing = 'compras'`; `PURCHASE_ROUTE_NAME = 'compras-compra'` (texto, Transactions 12 §5); `PURCHASE_NOT_REVERSIBLE` |
| `frontend/src/features/movements/schemas/filters.schema.ts` | alterar | `origem` aceita `compras` |
| `frontend/src/features/movements/components/MovementReference.vue` | alterar | Ramo `purchasing` com link (§6.2) |
| `frontend/src/features/movements/components/MovementDetailsDrawer.vue` | alterar | Rótulo "Compra" e o texto de não estornável (§6.3) |
| `frontend/src/features/movements/fixtures.ts` | alterar | Entrada de compra (`movement_type: 'purchase'`, `origin: 'purchasing'`, `reference: { id, code: 'CP-0042' }`, `is_reversible: false`) |
| `frontend/src/features/movements/schemas/filters.schema.test.ts` | alterar | Caso 3 |
| `frontend/src/features/movements/schemas/movement.schema.test.ts` | alterar | Caso 1 |
| `frontend/src/features/movements/components/MovementReference.test.ts` | alterar | Casos 4 e 5 |
| `frontend/src/features/movements/components/MovementDetailsDrawer.test.ts` | alterar | Caso 6 |
| `frontend/src/features/movements/views/MovementsView.test.ts` | alterar | Caso 2 |

Conferido no código (2026-12-18): `ORIGIN_OPTIONS` e `ORIGIN_QUERY` em `constants.ts:91` e `:99`; `origem` em `filters.schema.ts:27`; os três ramos de link em `MovementReference.vue` (produção sempre; contagem com `hasRoute`; vendas só admin e com `hasRoute`); o detalhe escolhe o rótulo e o texto de não estornável por origem (`MovementDetailsDrawer.vue:42` e `:82`); `typeBadge('purchase', …)` devolve o selo "Entrada" para qualquer origem (`utils.ts:182`), então o selo não muda.

## 4. Contrato consumido

Sem rota nova. `GET /inventory/movements` (e o resumo, se ler `origin`) passa a ser lido com `origin` ∈ {`production`, `sales`, `stock_count`, `purchasing`, `null`}. O filtro manda `origin=purchasing`. A linha com origem traz `reference: { id, code }`; na de compra, `id` é o da compra e `code` é `CP-NNNN` (Purchasing 04 §6.1, `StockReference`).

## 5. Schemas

Só o `enum` do §3. Nenhum campo novo.

## 6. Especificação técnica

### 6.1. Filtro

`ORIGIN_OPTIONS`: "Todas as origens", "Contagem", "Produção", "Vendas", **"Compras"**. URL: `?origem=compras` ↔ `purchasing`; valor desconhecido continua caindo em "Todas".

### 6.2. `MovementReference.vue`

```vue
<RouterLink
  v-else-if="origin === 'purchasing' && linksPurchase"
  data-part="purchase-link"
  :to="{ name: PURCHASE_ROUTE_NAME, params: { purchaseId: reference.id } }"
  :class="linkClass"
>
  {{ reference.code }}
</RouterLink>
```

`linksPurchase = router.hasRoute(PURCHASE_ROUTE_NAME)` (Compras é de admin e estoquista, os mesmos de Movimentações; o `hasRoute` evita erro enquanto a rota não existe, como `linksCount`). Sem a rota, o código aparece sem link (o `span` de hoje).

### 6.3. `MovementDetailsDrawer.vue`

- Rótulo da referência: `purchasing` → "Compra" (ao lado de "Lançamento de vendas", "Contagem" e "Ordem de produção").
- Não estornável: `purchasing` → `PURCHASE_NOT_REVERSIBLE = 'Entradas de compras só podem ser estornadas pela compra, em Compras.'` (mesmo texto do erro `PURCHASE_MOVEMENT_NOT_REVERSIBLE`, `inventory/errors.py:681`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Spec do módulo `transactions`, não embutida na Purchasing 08 | Código de outro módulo é spec desse módulo (skill `spec` §2.4); P1 A aprovada |
| D2 | Rota da compra escrita como texto, com `router.hasRoute` | Uma feature não importa outra (Transactions 12 §5); a rota nasce na Purchasing 06 |
| D3 | "Compras" no fim da lista de origens | Ordem de chegada das origens; o padrão "Todas as origens" continua primeiro |
| D4 | Selo do tipo sem mudança ("Entrada") | O tipo é `purchase`; a origem aparece na referência e no filtro |

> **Revisão 1 (2026-12-19):** implementada sem desvios. `DetailsDrawer` ganhou o mapa `REFERENCE_LABELS` no lugar do ternário. Não verificado: navegador e pilha real.

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/transactions/CHANGELOG.md` e `SUMMARY.md`; `specs/transactions/README.md` (linha desta spec).
- `frontend/src/features/movements/README.md`, se citar as origens.
- `docs/purchasing/CHANGELOG.md`: Movimentações mostra a origem Compras.

## 9. Critérios de aceite

- [x] A lista de Movimentações lê uma resposta com `origin: "purchasing"` sem erro.
- [x] O filtro tem "Compras"; escolher grava `?origem=compras` e manda `origin=purchasing`.
- [x] A linha de compra mostra `CP-0042` como link para `/compras/:id`; sem a rota, só o código.
- [x] O detalhe mostra "Compra" e o texto de não estornável.
- [x] `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam.
- [x] Verificação no navegador com a API simulada (uma Entrada de compra na lista e no detalhe); pilha real **não verificada** até a Purchasing 04 (backend) gravar Entradas.

## 10. Casos de teste

1. Resposta da lista com uma linha `origin: "purchasing"` é aceita (antes: erro de validação).
2. `MovementsView`: escolher "Compras" no filtro grava `?origem=compras` e a consulta vai com `origin=purchasing`.
3. `filters.schema`: `origem=compras` → `purchasing`; `toQuery` com `purchasing` → `compras`; valor desconhecido → `null`.
4. `MovementReference` com `purchasing` e a rota registrada: link para `compras-compra` com o `purchaseId`.
5. Sem a rota registrada: o código sem link.
6. `MovementDetailsDrawer` com uma Entrada de compra: rótulo "Compra", link, e o texto `PURCHASE_NOT_REVERSIBLE` no lugar do botão de estorno.
