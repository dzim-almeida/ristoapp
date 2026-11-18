# Inventory 09 — Custo médio móvel como único critério; última compra como informação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 04 |
| Bloqueia     | Inventory 10, Transactions 01 |
| Referência   | [ADR-001](../../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md); [acordo do `transactions`](../../../docs/transactions/ACORDO.md) decisões 23 e 24; [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 4, 16 e 23 (revisadas) |

---

## 1. Objetivo

Aplicar a ADR-001 no backend: o estoque passa a ser valorado **sempre** pelo custo médio móvel, a regra de valoração por insumo deixa de existir e a "última compra" vira uma informação de todo insumo, sem efeito em nenhum valor.

## 2. Escopo

**Dentro do escopo**
- Migração que remove `inventory_items.valuation_method` e o `CHECK` dela.
- Fim da rota `PATCH /items/{item_id}/valuation-method` e do caso de uso.
- `ItemOut` com `average_cost` e `last_purchase_cost`; `ItemListOut` com `average_cost`; lista, resumo e detalhe valorados pelo custo médio.
- Tolerância temporária ao campo `valuation_method` no cadastro (§6.4, D3).

**Fora do escopo**
- Telas: Inventory 10.
- `balance_after` e as colunas novas do livro-razão: Transactions 01.
- Revisão do plano do time (ADR-001 §6): o time decide.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_inventory_drop_valuation_method.py` | criar | §6.1. `down_revision = "405ad29d39af"` |
| `backend/src/modules/inventory/database/model.py` | alterar | Sai a coluna `valuation_method` e o `CheckConstraint("valuation_method IN ...", name="valuation_method_valid")` de `InventoryItem` |
| `backend/src/modules/inventory/database/repository.py` | alterar | `ItemState` e `list_item_states` sem `valuation_method` |
| `backend/src/modules/inventory/schemas/items.py` | alterar | Sai `ValuationMethod` e `UpdateValuationMethodRequest`; `CreateItemRequest`, `ItemOut`, `ItemListOut` conforme §5 |
| `backend/src/modules/inventory/valuation.py` | alterar | Sai `current_cost` e o import de `ValuationMethod` |
| `backend/src/modules/inventory/services/items.py` | alterar | §6.3: `build_item_out`, `_to_list_out`, `get_summary`, `create_item`, `item_snapshot`; sai `set_valuation_method` |
| `backend/src/modules/inventory/routers/items.py` | alterar | Sai a rota `PATCH /items/{item_id}/valuation-method`, o import de `UpdateValuationMethodRequest` e o de `AdminContext` (só ela usava) |
| `backend/tests/modules/inventory/conftest.py` | alterar | `make_item` e `item_payload` sem `valuation_method` |
| `backend/tests/modules/inventory/test_items_create.py`, `test_items_read.py`, `test_items_list.py`, `test_items_update.py`, `test_items_history.py`, `test_items_base_unit.py`, `test_items_summary.py` | alterar | §6.6 e casos novos da §10 |

Conferido no código (`grep valuation_method|current_cost|ValuationMethod` em `src/`, `tests/` e `alembic/`): os usos estão todos na lista acima. `alembic/env.py`, `docker-compose.yml` e `tests/conftest.py` não citam a coluna. A auditoria antiga (`inventory_audit_logs.changes` com `valuation_method`) não muda: é somente-inserção e o histórico devolve `changes` como estão.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. O resto do contrato de Inventory 02 a 04 continua.

### 4.1. Removida: `PATCH /items/{item_id}/valuation-method`

A rota deixa de existir. Uma chamada recebe o `404` padrão do FastAPI para rota inexistente.

### 4.2. `POST /items`

- `valuation_method` deixa de ser obrigatório. Enquanto a Inventory 10 não estiver em produção, o campo é **aceito e ignorado** se vier com `"moving_average"` ou `"last_purchase"` (D3). Outro valor: `422 VALIDATION_ERROR`, como hoje.
- A resposta segue o `ItemOut` da §4.3.

### 4.3. `ItemOut` (`GET /items/{item_id}` e toda rota que devolve o insumo)

| Campo | Antes | Depois |
|-------|-------|--------|
| `valuation_method` | `"moving_average"` ou `"last_purchase"` | **removido** |
| `current_cost` | custo pela regra do insumo | **removido** |
| `average_cost` | — | custo médio móvel por unidade de exibição, 4 casas; `null` sem custo ou para o cozinheiro |
| `last_purchase_cost` | — | custo por unidade de exibição do último `initial_balance` ou `purchase` não estornado, 4 casas; `null` sem compras ou para o cozinheiro |
| `stock_value` | saldo × custo da regra | saldo × custo médio, 2 casas; `null` para o cozinheiro |

Exemplo (Milho em conserva da Inventory 02 §4.2: 10 latas de 1,2 kg por R$ 129,00):

```json
{
  "stock": "12.000",
  "average_cost": "10.7500",
  "last_purchase_cost": "10.7500",
  "stock_value": "129.00"
}
```

### 4.4. `ItemListOut` (`GET /items`)

Sai `valuation_method`; `current_cost` vira `average_cost` (mesmo formato). `stock_value` = saldo × custo médio. A lista não traz `last_purchase_cost` (a informação fica no detalhe, decisão 23).

### 4.5. `GET /items/summary`

`total_stock_value` soma saldo × custo médio de todos os insumos com saldo (ativos e inativos, como hoje).

## 5. Schemas

```python
class CreateItemRequest(UnitDependentRequest):
    name: ItemName
    sku: SkuText = None
    category_id: uuid.UUID
    description: DescriptionText = None
    # Deprecated (ADR-001): accepted and ignored until Inventory 10 is in production, so an
    # open tab of the old screen can still register items. Removal: SUMMARY, pending items.
    valuation_method: Literal["moving_average", "last_purchase"] | None = None


class ItemOut(BaseModel):
    ...
    # valuation_method and current_cost removed
    average_cost: Decimal | None  # per display unit; null for cooks (decision 16)
    last_purchase_cost: Decimal | None  # information only (ADR-001); null for cooks
    stock_value: Decimal | None


class ItemListOut(BaseModel):
    ...
    # valuation_method removed; current_cost renamed
    average_cost: Decimal | None
    stock_value: Decimal | None
```

`ValuationMethod` e `UpdateValuationMethodRequest` saem do arquivo.

## 6. Especificação técnica

### 6.1. Migração

Ler antes o aprendizado [`2026-10-08-host-alembic-uses-neon.md`](../../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md): `upgrade`/`downgrade` só contra o banco local ou de testes.

```python
"""inventory: drop valuation_method (ADR-001)

The stock is valued by the moving average only; the last purchase is information.
"""

def upgrade() -> None:
    op.drop_constraint("ck_inventory_items_valuation_method_valid", "inventory_items", type_="check")
    op.drop_column("inventory_items", "valuation_method")


def downgrade() -> None:
    # Every item comes back on the moving average (ADR-001 §7)
    op.add_column(
        "inventory_items",
        sa.Column("valuation_method", sa.String(20), nullable=False, server_default="moving_average"),
    )
    op.alter_column("inventory_items", "valuation_method", server_default=None)
    op.create_check_constraint(
        "valuation_method_valid", "inventory_items", "valuation_method IN ('moving_average', 'last_purchase')"
    )
```

- Conferir o nome real do `CHECK` no banco local antes de escrever (`\d inventory_items`); a convenção de nomes gera `ck_inventory_items_valuation_method_valid` (skill `migration` §2, regra 6).
- `alembic check` limpo depois do `upgrade`.

### 6.2. `valuation.py`

`current_cost` sai. Quem precisava dele usa direto `snapshot.average_cost` (valor) e `snapshot.last_purchase_cost` (informação). `stock_value(balance, cost)` continua igual.

### 6.3. `services/items.py`

```python
def build_item_out(item, snapshot, in_use, *, show_costs, newly_created) -> ItemOut:
    unit = Unit(item.unit)
    return ItemOut(
        ...,
        average_cost=display_cost(snapshot.average_cost, unit) if show_costs else None,
        last_purchase_cost=display_cost(snapshot.last_purchase_cost, unit) if show_costs else None,
        stock_value=stock_value(snapshot.balance, snapshot.average_cost) if show_costs else None,
        ...
    )
```

- `_to_list_out`: `average_cost` e `stock_value` pelo `snapshot.average_cost`.
- `get_summary`: `stock_value(snapshots[state.id].balance, snapshots[state.id].average_cost)`.
- `create_item`: não lê nem grava `valuation_method`.
- `item_snapshot`: sai `"valuation_method"` da tupla de campos (auditoria de criação e exclusão).
- `set_valuation_method` sai inteira, com o evento de log `inventory_item_valuation_method_changed`.

### 6.4. Tolerância a `valuation_method` (D3)

O campo do `CreateItemRequest` não é lido em nenhum lugar. Ele existe só para o `extra="forbid"` não recusar o corpo de uma aba antiga. A Inventory 10 para de enviá-lo; a remoção do campo fica como pendência no `SUMMARY.md` ao concluir esta spec.

### 6.5. `repository.py`

`ItemState` perde `valuation_method`; `list_item_states` deixa de selecionar a coluna. `get_stock_snapshots` não muda: já devolve `average_cost` e `last_purchase_cost`.

### 6.6. Testes existentes que mudam

| Arquivo | Mudança |
|---------|---------|
| `conftest.py` | `make_item`: sai `"valuation_method": "moving_average"`. `item_payload`: sai `"valuation_method"` |
| `test_items_create.py` | Resposta esperada sem `valuation_method`, com `average_cost` e `last_purchase_cost` (`"10.7500"`); lista de campos do snapshot de auditoria sem `valuation_method`; `test_stockist_creates_choosing_the_valuation_method` vira o caso 05 (§10); demais `current_cost` → `average_cost` |
| `test_items_read.py` | `test_current_cost_follows_the_valuation_method` vira o caso 02; `test_last_purchase_ignores_a_reversed_purchase` passa a ler `last_purchase_cost`; o caso do cozinheiro confere `average_cost`, `last_purchase_cost` e `stock_value` nulos |
| `test_items_list.py` | Item esperado sem `valuation_method`, `current_cost` → `average_cost`; `test_last_purchase_cost_ignores_reversed_purchases` vira o caso 03 |
| `test_items_update.py` | A seção "valuation method" (dois testes) sai; entra o caso 06 |
| `test_items_history.py` | O passo que chamava `PATCH .../valuation-method` para gerar uma entrada passa a inserir direto um `InventoryAuditLog` com `changes = {"valuation_method": {"from": "moving_average", "to": "last_purchase"}}` (caso 07) |
| `test_items_base_unit.py` | `current_cost` → `average_cost`; `test_last_purchase_after_the_change` confere `last_purchase_cost == "4.0000"` |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `current_cost` é renomeado para `average_cost`, sem manter o nome antigo | O nome antigo dizia "custo pela regra"; manter os dois confunde. Frontend e backend sobem na mesma série (Inventory 10) |
| D2 | `last_purchase_cost` só no `ItemOut`, não na lista | A decisão 23 põe a informação no detalhe e no modal de Entrada; a lista já tem colunas demais |
| D3 | `valuation_method` aceito e ignorado no cadastro por um tempo | Uma aba aberta da tela antiga continua cadastrando; a remoção vira pendência registrada |
| D4 | Rota removida responde o `404` padrão, sem código próprio | Não há cliente que precise distinguir; a Inventory 10 remove a chamada |

## 8. Ajustes em outras specs

Notas de revisão a acrescentar ao concluir:
- **Inventory 02:** "Revisão N (data) — ADR-001: `valuation_method` saiu do cadastro e do `ItemOut`; `current_cost` virou `average_cost`; entrou `last_purchase_cost` (Inventory 09)."
- **Inventory 03:** "Revisão N — ADR-001: lista e resumo valoram pelo custo médio; `valuation_method` saiu de `ItemListOut` e `current_cost` virou `average_cost` (Inventory 09)."
- **Inventory 04:** "Revisão N — ADR-001: `PATCH /items/{item_id}/valuation-method` foi removida (Inventory 09)."
- `specs/inventory/README.md`: linha da rota removida riscada, apontando para esta spec.

## 9. Critérios de aceite

- [x] Migração: `upgrade` → `downgrade -1` (com confirmação) → `upgrade` no banco local; `alembic check` sem diferença.
- [x] Conferência manual no banco local, com insumos cadastrados: depois do `downgrade -1`, todos têm `valuation_method = 'moving_average'`; depois do `upgrade`, coluna e `CHECK` ausentes. A suíte não testa `downgrade` (o banco de testes é montado por `upgrade head`, `tests/conftest.py`).
- [x] `PATCH /items/{id}/valuation-method` responde `404`.
- [x] `ItemOut`, `ItemListOut` e o resumo conforme a §4; o cozinheiro recebe `null` em todo valor em R$.
- [x] `grep -rn "valuation_method\|current_cost\|ValuationMethod" backend/src` só encontra o campo tolerado do `CreateItemRequest`.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

**`test_items_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Cadastro do Milho (10 latas de 1,2 kg por R$ 129,00) | `201`; `average_cost` e `last_purchase_cost` `"10.7500"`, `stock_value` `"129.00"`, sem `valuation_method` nem `current_cost` |
| 05 | Corpo com `valuation_method` `"last_purchase"` e com `"moving_average"` | `201` nos dois, valoração pelo custo médio; com `"fifo"`: `422 VALIDATION_ERROR` |

**`test_items_read.py`**

| # | Caso | Esperado |
|---|------|----------|
| 02 | Saldo inicial 20.000 g a R$ 45/kg e compra de 4.000 g a R$ 50/kg | `average_cost` `"45.8333"`, `last_purchase_cost` `"50.0000"`, `stock_value` `"1100.00"` (antes valia pela regra) |
| 04 | Cozinheiro lê o mesmo insumo | `average_cost`, `last_purchase_cost` e `stock_value` `null` |

**`test_items_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 03 | Dois insumos, um deles com compra estornada | `stock_value` de cada um = saldo × custo médio; nenhum item traz `valuation_method` |

**`test_items_update.py`**

| # | Caso | Esperado |
|---|------|----------|
| 06 | `PATCH /items/{id}/valuation-method` como admin | `404` |

**`test_items_history.py`**

| # | Caso | Esperado |
|---|------|----------|
| 07 | Registro antigo de troca de regra no log | O histórico devolve a entrada com o `changes` original |

**`test_items_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 08 | Insumo com saldo inicial e compra a custos diferentes | `total_stock_value` = soma de saldo × custo médio |
