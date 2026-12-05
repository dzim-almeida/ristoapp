# Production 03 — Lista, cards e detalhe das ordens

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-29) |
| Camada       | Backend (FastAPI) |
| Dependências | Production 02 |
| Bloqueia     | Production 04, Production 05, Production 06 |
| Referência   | [Acordo](../../../docs/production/ACORDO.md) decisões 14, 16, 17, 18, 26, 30, 31, 32 e 34; Figma `Visão Geral de Produção` (`480-538`) e `Produção de Molho de Tomate Rústico` (`480-868`), em [`figma/LINKS.md`](../../../docs/production/figma/LINKS.md) |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** a [Production 20](./SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md) tira saldo e situação do detalhe e dá ao cozinheiro um schema sem R$.

> **Revisão 1 (2026-10-29) — implementação:** (1) O erro de período invertido do `OrdersSummaryQuery` sai com `field` `day_to`, montado como o `field_error` do estoque (que não está no contrato). (2) Fora da lista: `tests/modules/production/conftest.py` ganhou `five_orders` (OPs A a E do §10, com mais 50 kg de Tomate pelo mesmo custo médio, porque A, B e D somam 90 kg e a cozinha tem 50; `created_at` um minuto à parte, porque `now()` empata na transação do teste).

> **Revisão 2 (2026-10-30) — filtros de período e categoria (pedido do usuário):** `GET /orders` aceita `category_id` (categoria **atual** da ficha, por `recipes/public.py:get_recipe_ids_in_category`; desconhecida ou de outra empresa lista vazio) e `created_from`/`created_to` (abertura, início inclusivo e fim exclusivo, com fuso, cada um opcional; fim antes ou igual ao início → 422 em `created_to`). O erro de período do `OrdersSummaryQuery` passou a usar o mesmo `_period_error`. Testes em `test_orders_list.py`.

> **Revisão 4 (2026-12-05) — Production 22:** `OrdersQuery` ganha `closed_from`, `closed_to` (período pela conclusão) e `yield` (`below_planned`, `low`; só concluídas).

---

## 1. Objetivo

Dar às telas da produção o que elas leem:

1. a **lista** da Visão Geral, com busca por ficha ou código, filtro de status, pendentes primeiro, previsto, rendido, selos e autor (decisão 32);
2. os **cards** "Ordens pendentes", "Concluídas hoje" e "Canceladas hoje" (decisão 31);
3. o **detalhe** da OP: cópia da ficha, insumos com saldo e status ao vivo enquanto pendente, valores lançados e custos depois de fechada (decisões 26 e 34).

## 2. Escopo

**Dentro do escopo**
- `GET /orders`, `GET /orders/summary`, `GET /orders/{order_id}`.
- Selo "Rendimento baixo" calculado na leitura.

**Fora do escopo**
- Telas: Production 04 a 06.
- "Ver lançamentos" do detalhe: a tela leva para Movimentações com a busca pelo código (Transactions 11 já acha pelo código); sem rota nova.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/production/constants.py` | alterar | `LOW_YIELD_PERCENT`, `SEARCH_MAX_LENGTH`, `DISPLAY_COST_PLACES` (§6.1) |
| `backend/src/modules/production/schemas/orders.py` | alterar | Consultas e saídas (§5) |
| `backend/src/modules/production/database/repository.py` | alterar | `list_orders`, `count_summary` (§6.2) |
| `backend/src/modules/production/services/reading.py` | criar | `list_orders`, `get_summary`, `get_order_out` (§6.3 a §6.5) |
| `backend/src/modules/production/routers/orders.py` | alterar | Três rotas (§4); caminhos fixos antes de `{order_id}` |
| `backend/tests/modules/production/test_orders_list.py` | criar | Casos 01 a 10 |
| `backend/tests/modules/production/test_orders_summary.py` | criar | Casos 11 a 14 |
| `backend/tests/modules/production/test_orders_detail.py` | criar | Casos 15 a 24 |

Conferido no código e nas specs aprovadas:
- `normalize_name`, `to_display`, `factor_to_base`, `get_stock_items` estão no `inventory/public.py`; `get_free_stock` (Inventory 14) não é usado aqui: o detalhe mostra o saldo físico (decisão 34; a reserva da própria OP faz parte dele).
- `PaginationParams` e `PaginatedResponse.build` (`src/core/schemas.py`); o FastAPI aceita um só modelo de query por rota ([`rules/api-contract.md`](../../../rules/api-contract.md) §4), então a consulta da lista herda a paginação.
- O padrão de período (início inclusivo, fim exclusivo, com fuso) é o de `MovementPeriod` (Transactions 03).
- Índices `ix_production_orders_company_status_created` e `ix_production_orders_company_closed` criados na Production 01.

## 4. Contrato da API

Prefixo `/api/v1/production`, todos os papéis (decisão 17). Valores em R$ `null` para o cozinheiro (decisão 26).

| Método e rota | Sucesso | Erros |
|---------------|---------|-------|
| `GET /orders` | `200` `PaginatedResponse[OrderListOut]` | `422` |
| `GET /orders/summary` | `200` `SuccessResponse[OrdersSummaryOut]` | `422` |
| `GET /orders/{order_id}` | `200` `SuccessResponse[OrderOut]` | `404 ORDER_NOT_FOUND` |

**Lista:** `search` (até 120 caracteres; contém, sem acento e sem diferenciar maiúsculas, no nome copiado da ficha; ou contém no código "OP-AAAA-NNN", aceitando "OP-2026-084", "2026-084" e "084"); `status` (`pending` · `completed` · `cancelled`; ausente = todos); `page`, `page_size`. Ordem fixa: pendentes primeiro, depois `created_at` decrescente, `id` como desempate.

**Cards:** `day_from` e `day_to` obrigatórios, com fuso, início inclusivo e fim exclusivo (o navegador manda o dia local, F13). `pending_count` = pendentes agora (não segue o período); `completed_count` e `cancelled_count` = fechadas no período (`closed_at`). Os cards não seguem a busca nem o filtro da lista.

## 5. Schemas

```python
class OrdersQuery(PaginationParams):
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX_LENGTH)] = None
    status: OrderStatus | None = None


class OrdersSummaryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day_from: AwareDatetime
    day_to: AwareDatetime  # after day_from, else 422 on day_to


class OrderListOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-084"
    created_at: datetime
    recipe: RecipeRefOut  # copied at opening (Production 01 D2)
    unit: Unit  # unit of control
    planned_quantity: Decimal  # "Previsto", 3 places
    actual_quantity: Decimal | None  # "Rendido"; null while pending and when cancelled
    status: OrderStatus
    cancel_kind: CancelKind | None  # "loss" shows the "Com perda" badge (decision 16)
    low_yield: bool  # completed with Δ% below −20% (decision 14)
    yield_variance_percent: Decimal | None  # 2 places
    author_name: str  # "Usuário" (decision 32)


class OrdersSummaryOut(BaseModel):
    pending_count: int
    completed_count: int
    cancelled_count: int


class OrderItemOut(BaseModel):
    item: OrderItemRefOut  # current name, unit, kind and status of the item
    required_quantity: Decimal  # display unit, 3 places; copied at opening
    balance_quantity: Decimal | None  # physical balance now, display unit; only while pending
    status: StockStatus | None  # balance against requirement; only while pending (decision 34)
    posted_total_value: Decimal | None  # R$ posted at closing, 2 places; null for cooks and before closing
    posted_unit_cost: Decimal | None  # R$ per display unit, 4 places; same nulls


class OrderOut(OrderListOut):
    recipe_yield_quantity: Decimal  # "5× a ficha" is out (decision 12); shown as reference only
    output_item: OrderItemRefOut  # the semi-prepared item credited at completion
    closed_at: datetime | None
    closed_by_name: str | None
    loss_category: LossCategory | None
    justification: str | None
    items: list[OrderItemOut]  # by recipe position
    # Values in R$ (decision 26): null for cooks; real and theoretical only when completed
    real_cost: Decimal | None  # 2 places
    real_unit_cost: Decimal | None  # per unit of control (R$/L, R$/kg, R$/un), 4 places
    theoretical_cost: Decimal | None
    theoretical_unit_cost: Decimal | None
    theoretical_missing_cost: bool | None
    loss_cost: Decimal | None  # only when cancelled with loss
```

## 6. Especificação técnica

### 6.1. `constants.py`

```python
LOW_YIELD_PERCENT = Decimal("-20")  # strictly below: −20.00 is not low (decision 14)
SEARCH_MAX_LENGTH = 120
DISPLAY_COST_PLACES = Decimal("0.0001")  # as the inventory's costs per display unit
```

### 6.2. Repositório

- `list_orders(session, *, company_id, query) -> tuple[list[ProductionOrder], int]`:
  - `code_text = func.concat("OP-", code_year, "-", case((code_number < 1000, func.lpad(cast(code_number, Text), 3, "0")), else_=cast(code_number, Text)))`. O `case` é necessário porque o `lpad` do Postgres **corta** texto maior que o tamanho pedido (1000 viraria "100"). Mesmo formato do `format_code` da Production 01.
  - Busca: `or_(recipe_normalized_name.ilike(f"%{escape_like(normalize_name(search))}%"), code_text.ilike(f"%{escape_like(search)}%"))`, `escape="\\"`.
  - Ordem: `case((status == 'pending', 0), else_=1)`, `created_at.desc()`, `id.desc()`. Total por `count` da subconsulta, como `list_ledger`.
- `count_summary(session, *, company_id, day_from, day_to) -> tuple[int, int, int]`: uma consulta com três `count(*) FILTER (WHERE ...)`.

O `escape_like` é do próprio módulo (mesmo corpo do `inventory`; não está no contrato público).

### 6.3. `list_orders(session, ctx, query)`

Converte cada OP em `OrderListOut`: `code` por `format_code`, `recipe` pela cópia, `author_name = created_by_name`, `low_yield = status == completed and yield_variance_percent < LOW_YIELD_PERCENT`. Sem consulta a outro módulo.

### 6.4. `get_summary(session, ctx, query)`

`count_summary`. Período invertido ou vazio → `422` (validador do schema, como `MovementPeriod`).

### 6.5. `get_order_out(session, ctx, order_id)`

1. `get_order` (sem trava); ausente ou de outra empresa → `ORDER_NOT_FOUND`.
2. `get_order_items`; `inventory_public.get_stock_items` dos insumos e do `output_item_id` (uma chamada, nome e unidade atuais).
3. Por linha: `required_quantity = to_display(required_base, unit do insumo)`. Pendente: `balance_quantity = to_display(balance)`, `status = stock_status(balance, required_base)` (Production 01 §6.3). Fechada: os dois nulos.
4. Valores (só `can_view_costs`, papel ≠ cozinheiro, como `inventory`): `posted_total_value`; `posted_unit_cost = round_half_up(posted_unit_cost_base × factor_to_base(unit do insumo), 0,0001)`; `real_cost`; `real_unit_cost = round_half_up(real_unit_cost_base × factor_to_base(order.unit), 0,0001)`; `theoretical_*` do mesmo jeito; `loss_cost`. Cozinheiro: todos `null`.

`can_view_costs` é do `inventory` e não está no contrato: o `production` usa `ctx.role != CompanyRole.COOK` (`auth/public.py`), a mesma regra.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Detalhe com saldo **físico**, não livre | Decisão 34; a reserva da própria OP faz parte do livre consumido, e o que importa para concluir é o físico (decisão 14) |
| D2 | `pending_count` ignora o período | "Ordens pendentes" é o que está aberto agora (decisão 31); só concluídas e canceladas são "hoje" |
| D3 | Nome e unidade dos insumos atuais; nome da ficha copiado | O insumo é o mesmo objeto do estoque (renomear não muda o que foi baixado); a ficha copiada permite buscar no SQL do próprio módulo (Production 01 D2) |
| D4 | Selo "Rendimento baixo" calculado, não gravado | Muda junto com a constante se o limite mudar; não ocupa coluna |
| D5 | "Aberta há N dias" fica com a tela, a partir de `created_at` | É texto relativo ao relógio de quem olha |

## 8. Ajustes em outras specs e regras

Nenhum.

## 9. Critérios de aceite

- [ ] Lista com busca por ficha e por código, filtro de status, pendentes primeiro, previsto, rendido, selos e autor.
- [ ] Cards com pendentes agora e fechadas no período.
- [ ] Detalhe com insumos (saldo e status enquanto pendente), valores lançados e custos depois de fechada; R$ nulos para o cozinheiro.
- [ ] Isolamento por empresa em lista, cards e detalhe.
- [ ] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

`kitchen` (Production 01 §6.10). OPs criadas pelas rotas: A = Molho 15 L (concluída com 15 L), B = Molho 10 L (concluída com 7 L, Δ% −30), C = Massa 2 kg (pendente), D = Molho 5 L (cancelada sem uso), E = Massa 1 kg (cancelada com perda, Queima), nessa ordem.

**`test_orders_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /orders` como cozinheiro | C primeiro (pendente), depois E, D, B, A; `total_items` 5 |
| 02 | Campos de B | `planned_quantity` "10.000", `actual_quantity` "7.000", `yield_variance_percent` "-30.00", `low_yield` true, `author_name` de quem abriu, `recipe` com código e nome copiados |
| 03 | Campos de A, C, D e E | A `low_yield` false; C e D `actual_quantity` null; E `cancel_kind` "loss"; D "unused" |
| 04 | OP concluída com exatamente −20,00% | `low_yield` false |
| 05 | `status=completed`; `status=pending`; `status=cancelled` | A e B; C; E e D |
| 06 | `search` "molho"; "MÔLHO"; "massa" | A, B, D; A, B, D; C, E |
| 07 | `search` com o código completo de B; com "<ano corrente>-00"; com o número de B com os zeros ("002") | Só B; as cinco; só B |
| 08 | `search` "%" e "_" | Nenhuma (curinga literal) |
| 09 | `page_size=2` | Duas por página, mesma ordem; `status` inválido → `422` |
| 10 | Admin da empresa B | Lista vazia |

**`test_orders_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 11 | Dia de hoje (início e fim do dia em −03:00) | `pending_count` 1, `completed_count` 2, `cancelled_count` 2 |
| 12 | Dia de ontem | 1, 0, 0 (pendentes não seguem o período) |
| 13 | `day_to` igual ou antes de `day_from`; sem fuso; ausente | `422` |
| 14 | Empresa B | 0, 0, 0 |

**`test_orders_detail.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | C (pendente) como admin | Itens Ovo e Sal com `required_quantity`, `balance_quantity`, `status` `available`; valores lançados e custos nulos (ainda não fechou); `output_item` Massa Fresca; `recipe_yield_quantity` "1.000" |
| 16 | C com saldo de Ovo reduzido a 6 (Perda manual) | Ovo `status` `partial` (6 de 10) |
| 17 | C com Ovo em 4 | `missing` |
| 18 | A (concluída) como admin | Itens sem saldo e status; `posted_total_value` por insumo; `posted_unit_cost` por kg (Tomate "8.0000"); `real_cost` "397.57", `real_unit_cost` por L "26.5047"; `theoretical_cost` "397.55", `theoretical_unit_cost` "26.5033"; `closed_by_name` |
| 19 | A como cozinheiro | Mesmos campos, todos os valores em R$ nulos |
| 20 | E (perda) como estoquista | `cancel_kind` loss, `loss_category` burn, `justification`, `loss_cost` preenchido; `real_cost` nulo |
| 21 | D (sem uso) | `justification`; nenhum valor |
| 22 | Insumo renomeado depois do fechamento de A | Item com o nome novo; `recipe` da OP com o nome copiado |
| 23 | OP da empresa B; id inexistente | `404 ORDER_NOT_FOUND` |
| 24 | Rotas fixas antes de `{order_id}` | `GET /orders/summary?...` não cai na rota do detalhe |
