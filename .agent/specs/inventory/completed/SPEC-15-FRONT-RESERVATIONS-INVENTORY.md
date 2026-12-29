# Inventory 15 — Reservado e livre no detalhe do insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 14, Production 04 (rota `producao-ordem`: um `RouterLink` para nome inexistente quebra a tela) |
| Bloqueia     | — |
| Referência   | [Acordo do `production`](../../../docs/production/ACORDO.md) decisões 4, 5, 35 e 37; [Inventory 14](./SPEC-14-STOCK-RESERVATIONS-INVENTORY.md) §4 e §5; tela do detalhe da [Inventory 08](./SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md) |

> **Revisão 1 (2026-10-29) — implementação:** (1) A seção usa `aria-label="Reservas de produção"`: o `BaseSectionHeader` não repassa `id` ao título, e um `aria-labelledby` no contêiner do cabeçalho juntaria a descrição ao nome acessível. (2) Conferido no navegador com dado real (Tomate com 35 kg e uma OP pendente reservando 30 kg: "Reservado: 30 kg · Livre: 5 kg", link para `producao-ordem`) e axe-core sem violações no bloco. (3) Fora da lista: as fixtures de insumo dos testes e stories do estoque (`schemas.test.ts`, `item-edit.schema.test.ts`, `BaseUnitChangeView.test.ts` e `.stories.ts`, `ItemDetailView.test.ts` e `.stories.ts`) ganharam os três campos novos, que o schema exige; o teste do detalhe registra a rota `producao-ordem`.


> **Revisão 2 (2026-12-03):** as reservas saem do detalhe do insumo com a série da contagem e da etiqueta (decisão 88): a Inventory 32 apagou `ItemReservations` e tirou `reserved_quantity`, `free_quantity` e `reservations` do schema do frontend.

---

## 1. Objetivo

Mostrar no detalhe do insumo (`/estoque/insumos/:itemId`) quanto do saldo está **reservado** por ordens de produção pendentes, quanto está **livre** e quais OPs reservam, com link para cada uma (decisão 35).

## 2. Escopo

**Dentro do escopo:** schema do insumo com os campos novos, bloco "Reservas de produção" no detalhe, aviso quando o saldo físico ficou abaixo do reservado.

**Fora do escopo:** Visão Geral de Estoque (não muda, decisão 35); modal de movimentação (Transactions 12); Contagem (V12 do acordo).

## 3. Inventário: o que o Figma mostra

Sem frame: o detalhe do insumo não tem desenho de reservas. Layout proposto na §9, no padrão das linhas de informação que o detalhe já tem abaixo dos cards ("Última compra", "Custo teórico da ficha", Inventory 08 e 13).

## 4. Estrutura de arquivos

```
frontend/src/features/inventory/
├── schemas/item.schema.ts              # ALTERAR — reserved_quantity, free_quantity, reservations
├── types.ts                            # ALTERAR — tipo ItemReservation (z.infer)
├── components/ItemReservations.vue     # CRIAR — bloco "Reservas de produção" (§9)
└── views/ItemDetailView.vue            # ALTERAR — bloco abaixo dos cards
```

Testes ao lado; a story `ItemDetailView` ganha a variante "com reservas" (fixture do schema).

## 5. Rota e navegação

Sem rota nova. Cada OP da lista é link para a rota `producao-ordem` (`params.orderId`), escrita como texto: features não se importam (padrão do link "Ver ficha técnica", Inventory 13).

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `GET /inventory/items/{item_id}` e as escritas que devolvem `ItemOut` | `reserved_quantity`, `free_quantity`, `reservations` | Inventory 14 §5 |

Sem erro novo.

## 7. Schemas

```ts
export const itemReservationSchema = z.object({
  origin: z.literal('production'),
  reference_id: z.uuid(),
  reference_code: z.string(),
  quantity: decimalTextSchema,
  created_at: z.iso.datetime({ offset: true }),
})

// itemSchema ganha:
reserved_quantity: decimalTextSchema,
free_quantity: decimalTextSchema,
reservations: z.array(itemReservationSchema),
```

## 8. Dados

Nenhuma consulta nova: os campos vêm no insumo que a tela já lê (`useItem`). Depois de abrir, concluir ou cancelar uma OP, a produção invalida `['inventory']` (Production 05 e 06), e o detalhe se atualiza.

## 9. Componentes

### 9.1. `ItemReservations.vue`

Props: `item: Item`. Só aparece com `reservations.length > 0`. Todos os papéis veem (só quantidades, sem R$).

```
Reservas de produção
Reservado: 48 kg · Livre: 2 kg
  OP-2026-084 · 45 kg        (link)
  OP-2026-085 · 3 kg         (link)
```

- Título `h2` "Reservas de produção" no `BaseSectionHeader` com a descrição "Saldo prometido a ordens de produção pendentes. Saídas manuais só usam o saldo livre."
- Linha de totais com `formatQuantity(reserved_quantity, unit)` e `formatQuantity(free_quantity, unit)`.
- Lista na ordem da API (mais antiga primeiro): código em fonte mono como link (`RouterLink` para `producao-ordem`) e a quantidade.
- **Saldo abaixo do reservado** (`stock < reserved_quantity`): aviso amarelo no padrão do aviso do modal de movimentação (Transactions 10: `border-amber-border/70 bg-amber-soft text-amber`, ícone `TriangleAlert`; o `BaseAlert` não tem tom de alerta) com "O saldo está abaixo do reservado. Confira as ordens pendentes ou lance um Ajuste." (decisão 5: Perda e Ajuste podem deixar o físico abaixo da reserva).

### 9.2. `ItemDetailView.vue`

`<ItemReservations :item="item" />` logo abaixo do `ItemSummaryCards`, antes do formulário.

## 10. Ações e erros

Sem ações novas.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Bloco só quando há reserva | Sem OP pendente, livre = saldo e o bloco seria ruído |
| D2 | Bloco abaixo dos cards, não um quarto card | O detalhe tem três cards por desenho (Inventory 08 revisão 3); reserva é informação de apoio, como "Última compra" |
| D3 | Link para a OP por nome de rota escrito como texto | Features não se importam; mesmo padrão do link para a ficha |

## 12. Critérios de aceite

- [ ] Detalhe com reservado, livre e as OPs com link quando há reserva; nada quando não há.
- [ ] Aviso quando o saldo está abaixo do reservado.
- [ ] Cozinheiro vê o bloco.
- [ ] Casos da §13, `vue-tsc`, `lint`, suíte do frontend e story sem violações do axe.

## 13. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `item.schema.test.ts` | Insumo com duas reservas | Aceito; tipos certos |
| 02 | idem | Insumo sem os campos novos | Recusado (o contrato exige) |
| 03 | `ItemReservations.test.ts` | Reservas de 45 kg e 3 kg, saldo 50 kg | "Reservado: 48 kg · Livre: 2 kg"; dois links com `to` `{ name: 'producao-ordem', params: { orderId } }` |
| 04 | idem | Sem reservas | Nada renderizado |
| 05 | idem | Saldo 40 kg, reservado 45 kg | Aviso de saldo abaixo do reservado; "Livre: 0 kg" |
| 06 | `ItemDetailView.test.ts` | Cozinheiro com reservas | Bloco visível |
