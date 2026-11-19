# Transactions 12 — Movimentações com a produção

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 14, Transactions 11, Production 04 (rota `producao-ordem`) |
| Bloqueia     | — |
| Referência   | [Acordo do `production`](../../../docs/production/ACORDO.md) decisões 4, 5, 23, 24, 25, 27 e 37; [Inventory 14](../../inventory/completed/SPEC-14-STOCK-RESERVATIONS-INVENTORY.md) §4; [Transactions 11](./SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md) §4 e §5; telas da [Transactions 10](./SPEC-10-FRONT-FIGMA-REMODEL-TRANSACTIONS.md) |

> **Revisão 1 (2026-10-29) — implementação:** (1) O `MovementContext` do formulário ganhou `reserved` e `free` (na unidade de exibição), preenchidos pelo `MovementDrawer` a partir do insumo; é por eles que a regra da Saída contra o livre roda. (2) `ReversalFeedback` ganhou `blocked`: com `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` o diálogo mostra a mensagem da API, desabilita "Confirmar estorno" e recarrega `['inventory']`. (3) O caso 02 confere o filtro na URL (`tipo: 'entrada-producao'`, `origin: 'production'`) e o mapeamento `TYPE_FILTERS` para `production_output`; o caso 03 (parâmetro `origin`) ficou em `filters.schema.test.ts`, junto do `toListParams`, porque a feature não tem `service.test.ts`. (4) Conferido no navegador com dado real: filtro "Produção", selo violeta "Entrada de produção", código da OP com link, painel com "Ordem de produção" e o texto do estorno indisponível (o menu da linha só oferece "Ver detalhes"), modal com "Reservado para produção: 30 kg · Livre: 5 kg", Saída de 6 kg recusada pelo livre, "Tudo" com 5 kg na Saída e aviso amarelo numa Perda de 10 kg; axe-core sem violações na página. (5) Fora da lista: `components/ReversalDialog.vue` só no `disabled` do botão; testes e fixtures da feature (`fixtures.ts` com `PRODUCTION_OUTPUT`, `MovementTypeBadge.test.ts`, `useReverseMovement.test.ts`, `movement-form.schema.test.ts`), e a story `MovementsView` com a linha de OP e a rota `producao-ordem`.

> **Revisão 2 (2026-11-19):** `MovementReference` substitui o link direto da OP na tabela e no painel; a origem `sales` é aceita ([Transactions 17](./SPEC-17-FRONT-SALE-MOVEMENTS-TRANSACTIONS.md)). Comportamento e classes do link da OP não mudam.

---

## 1. Objetivo

Levar para a página `/movimentacoes` o que a produção muda no livro-razão e no saldo:

1. **histórico:** o tipo novo "Entrada de produção", o código da OP com link nas linhas geradas por ela, o filtro "Origem" e o estorno indisponível nessas linhas (decisões 23 a 25 e 27);
2. **Nova Movimentação:** reservado e livre do insumo, Saída limitada ao livre e aviso quando Perda ou Ajuste deixam o saldo abaixo do reservado (decisões 4 e 5).

## 2. Escopo

**Dentro do escopo:** schemas, constantes, filtros na URL, tabela, painel de detalhes, diálogo de estorno (erro novo), resumo do insumo e validação de quantidade no modal.

**Fora do escopo:** cards (a Entrada de produção fica fora deles, Transactions 11 D4; o schema do resumo não muda); detalhe do insumo (Inventory 15).

## 3. Inventário: o que o Figma mostra

Sem frame novo: as mudanças seguem os componentes da Transactions 10 (selos de tipo, caixa "Saldo em estoque atual", aviso amarelo do modal).

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── schemas/movement.schema.ts         # ALTERAR — tipo novo, origin, reference; insumo com reservas
├── schemas/filters.schema.ts          # ALTERAR — tipo "entrada-producao" e parâmetro "origem"
├── schemas/movement-form.schema.ts    # ALTERAR — Saída contra o livre (§9.4)
├── constants.ts · types.ts · service.ts  # ALTERAR — rótulos, tons, filtros, parâmetro origin
├── components/
│   ├── MovementsFilters.vue           # ALTERAR — select "Todas as origens"
│   ├── MovementsTable.vue             # ALTERAR — código da OP na coluna Motivo
│   ├── MovementDetailsDrawer.vue      # ALTERAR — "Ordem de produção" e estorno indisponível
│   ├── MovementItemSummary.vue        # ALTERAR — reservado e livre
│   ├── MovementQuantityField.vue      # ALTERAR — "Tudo" na Saída usa o livre; aviso de reserva
│   └── ReversalDialog.vue             # ALTERAR — erro PRODUCTION_MOVEMENT_NOT_REVERSIBLE
├── composables/useCreateMovement.ts   # ALTERAR — INSUFFICIENT_FREE_STOCK no campo quantidade
├── composables/useMovementsFilters.ts # ALTERAR — setOrigin
└── fixtures.ts                        # ALTERAR — linha de OP e insumo com reserva
```

## 5. Rota e navegação

Sem rota nova. O código da OP é link para `producao-ordem` (`params.orderId = reference.id`), escrito como texto (features não se importam). A página continua só para admin e estoquista (decisão 37).

## 6. Contrato consumido

| Rota | Mudança | Spec |
|------|---------|------|
| `GET /inventory/movements` | `origin`, `reference`; tipo `production_output`; parâmetro `origin=production`; busca pelo código da OP | Transactions 11 §4 |
| `GET /inventory/items/{item_id}` | `reserved_quantity`, `free_quantity`, `reservations` | Inventory 14 §5 |
| `POST /inventory/movements` | `409 INSUFFICIENT_FREE_STOCK` (campo `quantity`) | Inventory 14 §4 |
| `POST /inventory/movements/{id}/reversal` | `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | Transactions 11 §4 |

## 7. Schemas

```ts
export const movementTypeSchema = z.enum([..., 'production_output'])

// movementSchema ganha:
origin: z.literal('production').nullable(),
reference: z.object({ id: z.uuid(), code: z.string() }).nullable(),

// movementItemSchema ganha (a lista curta de reservas basta para a mensagem):
reserved_quantity: decimalTextSchema,
free_quantity: decimalTextSchema,
reservations: z.array(z.object({ reference_id: z.uuid(), reference_code: z.string(), quantity: decimalTextSchema })),
```

Filtros na URL: `tipo` aceita `entrada-producao` (→ `production_output`); parâmetro novo `origem` com `producao` (→ `origin=production`); inválido é ignorado.

## 8. Dados

- `TYPE_LABELS.production_output = 'Entrada de produção'`, `TYPE_TONES.production_output = 'violet'` (tom livre entre os já usados; distingue da Entrada por compra, verde).
- `TYPE_OPTIONS` ganha "Entrada de produção" depois de "Entrada".
- `ORIGIN_OPTIONS`: "Todas as origens" (`null`) e "Produção" (`producao`).
- A lista envia `origin` quando há filtro; a busca já acha pelo código da OP (backend).

## 9. Componentes

### 9.1. Filtros — `MovementsFilters.vue`

Select "Todas as origens" · "Produção" depois do select de tipo, `highlighted` em uso, mesmo comportamento dos outros (página 1, `replace`).

### 9.2. Tabela — `MovementsTable.vue`

Coluna "Motivo": linha com `reference` mostra, antes do motivo, o código da OP em fonte mono como link (`producao-ordem`), e o motivo abaixo, truncado como hoje. O menu da linha já esconde "Estornar" porque `is_reversible` vem `false` (sem mudança no `MovementActionsMenu`).

### 9.3. Painel de detalhes — `MovementDetailsDrawer.vue`

- Campo "Ordem de produção" com o código como link, quando há `reference`.
- Admin numa linha com origem: no lugar do botão "Estornar", o texto "Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste." (decisão 25).

### 9.4. Nova Movimentação

- **`MovementItemSummary.vue`:** com `reserved_quantity > 0`, uma linha a mais na caixa "Saldo em estoque atual": "Reservado para produção: 45 kg · Livre: 5 kg".
- **`movement-form.schema.ts`, Saída:** quantidade convertida > `free_quantity` (e ≤ saldo) → erro no campo: "Saldo livre insuficiente: livre 5 kg (45 kg reservados para produção)". Acima do saldo físico, o erro atual ("Saldo insuficiente: disponível …") continua vindo primeiro.
- **`MovementQuantityField.vue`:** "Tudo" na Saída preenche o livre; em Perda e Ajuste "Retirar", o saldo inteiro, como hoje. Em Perda e Ajuste "Retirar", quando o saldo depois ficar abaixo do reservado, aviso amarelo (não bloqueia) abaixo da prévia: "O saldo ficará abaixo do reservado para produção (45 kg). As ordens pendentes podem não conseguir concluir." (decisão 5).
- **`useCreateMovement.ts`:** `INSUFFICIENT_FREE_STOCK` → mensagem da API no campo quantidade e recarga do insumo (o livre mudou), como o `INSUFFICIENT_STOCK`.

### 9.5. Estorno — `ReversalDialog.vue`

`PRODUCTION_MOVEMENT_NOT_REVERSIBLE` (corrida: a linha abriu antes da atualização) → mensagem da API no alerta do diálogo, botão de confirmar desabilitado e lista recarregada.

## 10. Ações e erros

| Código | Onde | Tela |
|--------|------|------|
| `INSUFFICIENT_FREE_STOCK` | Nova Movimentação | Mensagem da API no campo quantidade; insumo recarregado |
| `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | Diálogo de estorno | Mensagem da API no alerta; lista recarregada |

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Código da OP na coluna "Motivo", acima do texto | É o "porquê" da linha; a coluna de código continua com o `MV-` da própria linha |
| D2 | "Tudo" na Saída preenche o livre | O botão serve para "levar tudo o que posso"; na Saída, o reservado não pode sair |
| D3 | Aviso, não bloqueio, em Perda e Ajuste abaixo do reservado | Decisão 5: registram fatos físicos |
| D4 | Tom `violet` para "Entrada de produção" | Diferencia da compra (verde) sem criar tom novo |

## 12. Critérios de aceite

- [ ] Histórico com "Entrada de produção", código da OP com link, filtro de origem e busca pelo código; sem "Estornar" nas linhas de OP.
- [ ] Modal com reservado e livre; Saída limitada ao livre; aviso em Perda e Ajuste abaixo do reservado.
- [ ] Erros novos tratados nos lugares da §10.
- [ ] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e stories da Transactions 10 sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `movement.schema.test.ts` | Linha `production_output` com `origin` e `reference`; linha manual com os dois nulos | Aceitas |
| 02 | `filters.schema.test.ts` | `readMovementsQuery({ tipo: 'entrada-producao', origem: 'producao' })`; `origem: 'x'` | `production_output` e `production`; `origin: null` |
| 03 | `service.test.ts` | Filtro de origem | Envia `origin=production` |
| 04 | `MovementsTable.test.ts` | Linha de OP | Selo "Entrada de produção"; link "OP-2026-084" para `producao-ordem`; motivo abaixo; menu sem "Estornar" |
| 05 | `MovementDetailsDrawer.test.ts` | Admin numa linha de OP | Campo "Ordem de produção"; texto do estorno indisponível; sem botão |
| 06 | `MovementItemSummary.test.ts` | Insumo com 45 reservados e 5 livres | Linha "Reservado para produção: 45 kg · Livre: 5 kg"; sem reserva, sem a linha |
| 07 | `movement-form.schema.test.ts` | Saída de 6 kg com livre 5 e saldo 50; de 60 kg | "Saldo livre insuficiente: livre 5 kg (45 kg reservados para produção)"; "Saldo insuficiente: disponível 50 kg" |
| 08 | idem | Perda de 10 kg com o mesmo insumo | Válida |
| 09 | `MovementQuantityField.test.ts` | "Tudo" na Saída e na Perda | 5 e 50 |
| 10 | idem | Perda de 10 kg (saldo depois 40, reservado 45) | Aviso amarelo de reserva |
| 11 | `useCreateMovement.test.ts` | `409 INSUFFICIENT_FREE_STOCK` | Mensagem no campo quantidade; insumo recarregado |
| 12 | `ReversalDialog.test.ts` | `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | Mensagem no alerta; confirmar desabilitado |
