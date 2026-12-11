# Production 02 — Concluir, cancelar e registrar perda

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Production 01, Transactions 11 |
| Bloqueia     | Production 03 |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 14, 15, 16, 17, 19, 20, 21, 22, 23, 26 e 38; documento de visão §2.2, §2.3, §3, §4; [Transactions 11](../../transactions/completed/SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md); [Tech-spec 09](../../tech-spec/completed/SPEC-09-PUBLIC-CONTRACT-PRODUCTION-TECH-SPEC.md) |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](./SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) tira a recusa por saldo; a conclusão grava pelo custo da ficha, e o cancelamento com perda vira perda declarada, com as cinco causas da 105.

> **Revisão 1 (2026-10-29) — implementação:** (1) Os valores lançados em cada `ProductionOrderItem` são gravados **antes** das colunas de fechamento da OP: ler as linhas dispara o autoflush, e o `CHECK` `status_columns_consistent` recusa uma OP "meio fechada" (por exemplo, `cancel_kind` preenchido com `status` ainda `pending`). (2) `LOSS_CATEGORY_LABELS` usa os valores de `LossCategory` como chave (`"burn"`…), porque o `constants.py` não importa o model; o `StrEnum` acha a chave do mesmo jeito. (3) O corpo do cancelamento é validado por `cancellation_body`, como o `create_movement_body` do estoque: o erro sai com `field` `justification`, sem a tag `unused`/`loss` no caminho (caso 15). (4) Fora da lista: `tests/modules/production/conftest.py` ganhou `open_order` (abre pela rota) e `seed_committed_molho` (cenário com `commit` real, também usado pelo caso 24 da Production 01).

> **Revisão 2 (2026-11-05) — Production 07:** toda conclusão cria o lote (modo e porcionamento opcionais: primeiro modo copiado e lote inteiro), exige o separado válido dos semi-preparados (`409 SEPARATED_STOCK_INSUFFICIENT`) e devolve `lot`; a perda culposa tira do separado primeiro.

---

## 1. Objetivo

Fechar uma OP pendente por um dos três caminhos do documento:

1. **concluir** com o rendimento real: baixa dos insumos, Entrada de produção do semi-preparado pelo custo real, Δ% de rendimento e custo teórico gravados (decisões 14, 21 e 22);
2. **cancelar sem uso**: só libera a reserva, com justificativa (decisão 15);
3. **registrar perda**: baixa definitiva como perda culposa, com categoria e justificativa (decisão 16).

## 2. Escopo

**Dentro do escopo**
- `POST /orders/{order_id}/completion` e `POST /orders/{order_id}/cancellation`.
- Preenchimento das colunas de fechamento criadas na Production 01.

**Fora do escopo**
- Detalhe, lista e cards (Production 03). As duas rotas devolvem só o resumo do fechamento (D1).
- Confirmação de desvio acima de ±20% (decisão 14): é da tela (Production 06); a API conclui com qualquer rendimento > 0.
- Selo "Rendimento baixo": calculado na leitura (Production 03).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/constants.py` | alterar | `JUSTIFICATION_MIN_LENGTH`, rótulos das categorias de perda, textos do motivo (§6.1) |
| `backend/src/modules/production/schemas/orders.py` | alterar | Corpos e `ClosedOrderOut` (§5) |
| `backend/src/modules/production/database/repository.py` | alterar | `get_order(..., for_update)`, `get_order_items` (§6.2) |
| `backend/src/modules/production/services/closing.py` | criar | `complete_order`, `cancel_order` (§6.3, §6.4) |
| `backend/src/modules/production/errors.py` | alterar | `order_not_found`, `order_not_pending`, `insufficient_stock` (§6.5) |
| `backend/src/modules/production/routers/orders.py` | alterar | Duas rotas (§4) |
| `backend/tests/modules/production/test_orders_completion.py` | criar | Casos 01 a 11 |
| `backend/tests/modules/production/test_orders_cancellation.py` | criar | Casos 12 a 20 |
| `backend/tests/modules/production/test_orders_closing_concurrency.py` | criar | Casos 21 e 22 |

Conferido no código e nas specs aprovadas:
- As colunas de fechamento e os `CHECK` por status existem desde a Production 01 (§6.4 de lá); nenhuma migração nova.
- `post_production_completion` e `post_production_loss` (Transactions 11) baixam as reservas da própria OP, recusam com `InsufficientStockError` sem gravar nada e nunca fazem `commit`.
- `release_reservations` (Inventory 14) devolve quantas liberou.
- `get_theoretical_costs` (Tech-spec 09) devolve `ingredients_unit_cost_base` (8 casas) e `missing_cost`.
- Nenhum teste existente muda.

## 4. Contrato da API

Prefixo `/api/v1/production`, todos os papéis (decisão 17), sem autenticação extra (documento §3.4).

| Método e rota | Corpo | Sucesso | Erros |
|---------------|-------|---------|-------|
| `POST /orders/{order_id}/completion` | `CompletionRequest` | `200` `SuccessResponse[ClosedOrderOut]` | `404 ORDER_NOT_FOUND`, `409 ORDER_NOT_PENDING`, `409 INSUFFICIENT_STOCK`, `422` |
| `POST /orders/{order_id}/cancellation` | `CancellationRequest` | `200` `SuccessResponse[ClosedOrderOut]` | `404 ORDER_NOT_FOUND`, `409 ORDER_NOT_PENDING`, `409 INSUFFICIENT_STOCK` (só na perda), `422` |

| Código | Status | Mensagem (texto de tela) |
|--------|--------|--------------------------|
| `ORDER_NOT_FOUND` | 404 | "Ordem de produção não encontrada." |
| `ORDER_NOT_PENDING` | 409 | "Esta ordem de produção já foi concluída ou cancelada." |
| `INSUFFICIENT_STOCK` | 409 | Conclusão: "Saldo insuficiente para concluir a produção." Perda: "Saldo insuficiente para registrar a perda." Em `details`, um item por insumo, ordenados por nome: `field` = id do insumo, `message` = "Tomate Italiano: necessário 45 kg, saldo 40 kg." |

`INSUFFICIENT_STOCK` é o mesmo código do estoque, com o mesmo significado (`rules/api-contract.md` §5.2, regra 3).

## 5. Schemas

```python
class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_quantity: OrderQuantity  # real yield in the order's unit of control (decision 14)


Justification = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=JUSTIFICATION_MIN_LENGTH, max_length=JUSTIFICATION_MAX_LENGTH),
]


class UnusedCancellationRequest(BaseModel):
    """Cancelled before the items left the pantry: the reservation is released (decision 15)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["unused"]
    justification: Justification


class LossCancellationRequest(BaseModel):
    """The items were used and lost: they leave as a loss, never back to the shelf (decision 16)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["loss"]
    category: LossCategory
    justification: Justification


CancellationRequest = Annotated[
    UnusedCancellationRequest | LossCancellationRequest, Field(discriminator="kind")
]


class ClosedOrderOut(BaseModel):
    """Summary of a closing; the screen reloads the detail (Production 03)."""

    id: uuid.UUID
    code: str
    status: OrderStatus
    cancel_kind: CancelKind | None
    actual_quantity: Decimal | None  # unit of control, 3 places
    yield_variance_percent: Decimal | None  # 2 places
```

Justificativa fora do tamanho → `422 VALIDATION_ERROR` com `field` `justification`, como o motivo das movimentações (a tela valida a mesma regra antes de enviar, Production 06). O `strip_text` é do próprio `production` (três linhas, como o de `inventory/schemas/movements.py`), porque os schemas do estoque não estão no contrato público.

## 6. Especificação técnica

### 6.1. `constants.py`

```python
JUSTIFICATION_MIN_LENGTH = 10  # document §2.3; decision 15 extends it to the cancellation
JUSTIFICATION_MAX_LENGTH = 400  # the ledger reason holds up to 500 with the category label (D3)
# Shown to the end user in the ledger reason (decision 23), hence PT-BR
LOSS_CATEGORY_LABELS = {
    LossCategory.BURN: "Queima",
    LossCategory.CONTAMINATION: "Contaminação",
    LossCategory.WEIGHING_ERROR: "Erro de Pesagem",
    LossCategory.OTHER: "Outro",
}
COMPLETION_REASON = "Produção: {recipe_name}"
LOSS_REASON = "Perda culposa · {category}: {justification}"
```

### 6.2. Repositório

- `get_order(session, *, company_id, order_id, for_update=False) -> ProductionOrder | None`, com `populate_existing`.
- `get_order_items(session, *, company_id, order_id) -> list[ProductionOrderItem]`, por `position`.

### 6.3. `complete_order(session, ctx, order_id, payload) -> ClosedOrderOut`

Ordem de travas: **OP primeiro**, depois os insumos (dentro do contrato do estoque). Nenhum caminho trava insumo antes de OP, então não há espera circular (D2).

1. `get_order(..., for_update=True)`; ausente (inclusive de outra empresa) → `ORDER_NOT_FOUND`; `status ≠ pending` → `ORDER_NOT_PENDING`.
2. `actual_base = to_base(actual_quantity, factor_to_base(order.unit))`: exata na base com até 3 casas (Production 01 §6.3).
3. `posting = inventory_public.post_production_completion(session, ctx, reference, output_item_id=order.output_item_id, output_quantity=actual_base, reason=COMPLETION_REASON.format(recipe_name=order.recipe_name))`, com `reference = StockReference(PRODUCTION, order.id, code)`. `InsufficientStockError` → `errors.insufficient_stock(shortages, action="completion")`. A OP de uma ficha inativa e o insumo inativo concluem normalmente (decisões 19 e 20).
4. `theoretical = recipes_public.get_theoretical_costs(session, ctx, [order.recipe_id])[order.recipe_id]` (a ficha nunca é apagada).
5. Grava na OP:

   | Coluna | Valor |
   |--------|-------|
   | `status` | `completed` |
   | `actual_quantity`, `actual_base` | digitado e base |
   | `yield_variance_percent` | `round_half_up((actual_base − planned_base) ÷ planned_base × 100, 0,01)` (documento §4.1; o teórico é o volume planejado da OP) |
   | `real_cost`, `real_unit_cost_base` | `posting.total_value`, `posting.output_unit_cost` (decisão 21) |
   | `theoretical_unit_cost_base` | `theoretical.ingredients_unit_cost_base` (só insumos, decisão 22) |
   | `theoretical_cost` | `round_half_up(theoretical_unit_cost_base × planned_base, 0,01)` |
   | `theoretical_missing_cost` | `theoretical.missing_cost` |
   | `closed_at`, `closed_by`, `closed_by_name` | `datetime.now(UTC)`, `ctx.user_id`, `ctx.name` |

   E em cada `ProductionOrderItem`: `posted_total_value` e `posted_unit_cost` da `PostedLine` do mesmo insumo.
6. `commit`; log `production_order_completed` com `company_id`, `order_id`, `actor_id` e `yield_variance_percent` (sem valores em R$).

### 6.4. `cancel_order(session, ctx, order_id, payload) -> ClosedOrderOut`

1. Igual ao passo 1 da conclusão.
2. `UnusedCancellationRequest`: `inventory_public.release_reservations(session, ctx, order.id)`. Nenhum lançamento no livro (documento §2.3). Zero liberadas numa OP pendente é dado inconsistente (`assert`, `500`).
3. `LossCancellationRequest`: `posting = inventory_public.post_production_loss(session, ctx, reference, reason=LOSS_REASON.format(category=LOSS_CATEGORY_LABELS[category], justification=justification))`. `InsufficientStockError` → `errors.insufficient_stock(shortages, action="loss")`. `loss_category`, `loss_cost = posting.total_value` e os valores lançados em cada linha.
4. Comum: `status = cancelled`, `cancel_kind`, `justification` (já sem espaços nas pontas), `closed_at`, `closed_by`, `closed_by_name`.
5. `commit`; log `production_order_cancelled` com `company_id`, `order_id`, `actor_id`, `cancel_kind` (sem a justificativa: texto digitado não vai para o log).

### 6.5. `errors.py`

- `order_not_found()` → `NotFoundError`; `order_not_pending()` → `ConflictError`.
- `insufficient_stock(shortages, items, *, action)` → `ConflictError` com a mensagem do §4 pela ação e `details` como o `insufficient_free_stock` da Production 01 (nomes e unidades por `get_stock_items`, quantidades por `format_quantity`), com "saldo" no lugar de "livre".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As rotas de fechamento devolvem um resumo (`ClosedOrderOut`), não o detalhe | O detalhe completo (insumos com nomes, saldos e custos por papel) é da Production 03; a tela recarrega o detalhe depois de fechar |
| D2 | Trava a OP antes dos insumos, em toda ação | Duas ações sobre a mesma OP se enfileiram na linha dela (a segunda recebe `ORDER_NOT_PENDING`); a ordem fixa OP → insumos impede espera circular com a abertura e as movimentações, que só travam insumos |
| D3 | Justificativa de 10 a 400 caracteres | O motivo do livro-razão aceita 500 (Transactions 11); o rótulo da categoria e o prefixo cabem no que sobra |
| D4 | Teórico gravado com a ficha **do momento da conclusão**, escalado ao volume planejado | Decisão 21 ("no momento da conclusão"); compara o custo real com quanto a ficha diria hoje para o mesmo volume |
| D5 | Δ% contra o volume planejado da OP | O "rendimento teórico" do documento (§4.1) é o que a OP pediu, já proporcional à ficha (decisão 12) |
| D6 | Perda com saldo físico insuficiente é recusada | O livro não fica negativo (Transactions 11 D2); o estoquista corrige o saldo com um Ajuste e o cozinheiro registra a perda |

## 8. Ajustes em outras specs e regras

Nenhum.

## 9. Critérios de aceite

- [ ] Conclusão grava rendimento, Δ%, custo real, custo teórico e autor; lança Saídas e Entrada de produção pelo contrato; consome as reservas.
- [ ] Cancelar sem uso libera a reserva sem lançamento; registrar perda lança Perdas com o motivo da decisão 23.
- [ ] OP já fechada → `409 ORDER_NOT_PENDING`; OP de outra empresa → `404`.
- [ ] Falta física → `409 INSUFFICIENT_STOCK` com a lista, sem gravar nada.
- [ ] Todos os papéis fecham; ações concorrentes na mesma OP não fecham duas vezes.
- [ ] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

`kitchen` da Production 01 (§6.10). OP "Molho 15 L" aberta pela rota (reservas Tomate 45000, Cebola 3000, Alho 750, Sal 35; custo dos insumos 360,00 + 15,00 + 22,50 + 0,07 = 397,57).

**`test_orders_completion.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cozinheiro conclui com 15 L | `200`; `status` completed, `actual_quantity` "15.000", `yield_variance_percent` "0.00"; na OP `real_cost` 397.57, `real_unit_cost_base` 0.02650467, `closed_by_name` do cozinheiro; quatro Saídas e uma Entrada de produção de 15000 ml com a referência e o motivo "Produção: Molho de Tomate Rústico"; reservas consumidas; valores lançados em cada linha da OP |
| 02 | Conclui com 12 L | `yield_variance_percent` "-20.00"; `real_unit_cost_base` = 397,57 ÷ 12000 = 0.03313083 (o custo por litro absorve a perda, documento §4.2) |
| 03 | Conclui com 18 L | `yield_variance_percent` "20.00" |
| 04 | Custo teórico com mão de obra e perdas na ficha (R$ 20 e R$ 5) | Ficha de 3 L: 72,00 + 3,00 + 4,50 + 0,01 = 79,51 (o custeio arredonda cada linha); `theoretical_unit_cost_base` 0.02650333; `theoretical_cost` 397.55 (só insumos, escalado aos 15 L planejados); `theoretical_missing_cost` false. A diferença de R$ 0,02 para o real vem do arredondamento por linha |
| 05 | Custo médio do Tomate sobe para 0,01 depois da abertura (Entrada manual) e antes da conclusão | Saída do Tomate pela média nova; `real_cost` e `theoretical_cost` refletem a média do momento |
| 06 | Perda manual deixa o Tomate em 40 kg | `409 INSUFFICIENT_STOCK`, mensagem de conclusão, `details` "Tomate Italiano: necessário 45 kg, saldo 40 kg."; OP `pending`; nenhuma linha nova; reservas ativas |
| 07 | Sub-receita inativada e Alho inativado depois da abertura | `200` (decisões 19 e 20) |
| 08 | `actual_quantity` 0, negativa, "1.2345", número JSON, campo a mais | `422` |
| 09 | OP já concluída; OP cancelada | `409 ORDER_NOT_PENDING` |
| 10 | OP da empresa B; id inexistente | `404 ORDER_NOT_FOUND` |
| 11 | Admin e estoquista concluem | `200` |

**`test_orders_cancellation.py`**

| # | Caso | Esperado |
|---|------|----------|
| 12 | Cozinheiro cancela sem uso, justificativa "Ajuste de quantidade no planejamento" | `200`; `cancelled`, `cancel_kind` unused; justificativa e autor gravados; reservas `released`; nenhuma linha no livro; livre do Tomate volta a 50 kg |
| 13 | Registra perda, Queima, "Molho queimou no fundo da panela" | `200`; `cancel_kind` loss, `loss_category` burn, `loss_cost` 397.57; quatro Perdas com o motivo "Perda culposa · Queima: Molho queimou no fundo da panela" e a referência; nenhuma Entrada; reservas consumidas |
| 14 | Perda com categoria `other` | Motivo começa com "Perda culposa · Outro: " |
| 15 | Justificativa "  curta  " (5 caracteres depois de tirar os espaços); com 401 caracteres; ausente | `422 VALIDATION_ERROR` com `field` `justification` nos três |
| 16 | `kind` desconhecido; `loss` sem `category`; `unused` com `category` | `422` |
| 17 | Perda com o Tomate em 40 kg | `409 INSUFFICIENT_STOCK` com a mensagem da perda; OP `pending` |
| 18 | OP já fechada (concluída, cancelada sem uso, com perda) | `409 ORDER_NOT_PENDING` |
| 19 | OP da empresa B | `404 ORDER_NOT_FOUND` |
| 20 | Depois de cancelar sem uso, Saída manual de 50 kg de Tomate | `201` (a reserva não segura mais) |

**`test_orders_closing_concurrency.py`** (`committed_company`)

| # | Caso | Esperado |
|---|------|----------|
| 21 | Duas conclusões da mesma OP ao mesmo tempo | Uma `200`, outra `409 ORDER_NOT_PENDING`; uma Entrada de produção só |
| 22 | Conclusão e cancelamento sem uso ao mesmo tempo | Um `200`, outro `409 ORDER_NOT_PENDING`; OP coerente com o vencedor (lançamentos só se a conclusão venceu) |
