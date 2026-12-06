# Transactions 13 — Lote nas movimentações

> **Revisão 3 (2026-12-06) — Inventory 40:** o contrato volta pela Inventory 40, sem `lot_id` e com a data de agora: a Saída, a Perda e o Ajuste do semi-preparado saem só do "Sem lote" (`SEMI_LOT_MANUAL_NOT_ALLOWED` quando ele não cobre).

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 18 |
| Bloqueia     | Transactions 14 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 49, 62, 66, 68, 72; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 5; preview `Saída com Lote (Light).svg` |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](../../inventory/completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) tira o lote informado na Saída e no Ajuste.

---

> **Revisão 1 (2026-11-05) — implementação:** (1) `LOT_NOT_FOUND` no corpo vem com `field: lot_id`. (2) As conferências do lote rodam depois das do total (físico, guardado, vencido, livre), com o insumo e o lote travados. (3) `MovementOut.lots` sai com o "Sem lote" primeiro e depois os lotes pela validade: as alocações de um lançamento empatam em `created_at`. (4) Ajuste negativo com `lot_id` é recusado no validador do corpo (`422 VALIDATION_ERROR` no campo `lot_id`); Perda e Entrada recusam o campo como desconhecido.

## 1. Objetivo

Deixar quem tem o pote em mãos informar o lote numa movimentação manual de semi-preparado, e mostrar no histórico quais lotes cada lançamento tocou:

1. **Saída** com lote opcional: tira daquele lote, só do guardado válido (decisões 62 e 68);
2. **Ajuste positivo** com lote opcional: a diferença achada na contagem entra no lote onde estava (decisão 49);
3. `MovementOut` ganha os lotes tocados (alocações da Inventory 17).

O rótulo "Consumo em OP" é só de tela (decisão 72): nenhum tipo novo no livro-razão.

## 2. Escopo

**Dentro do escopo**
- `lot_id` opcional em `ProductionUseRequest` e em `StockAdjustmentRequest` com `direction = increase`.
- Validação do lote e alocação direta nele.
- `MovementOut.lots`.

**Fora do escopo**
- Lote informado em Perda e Ajuste negativo (seguem a ordem da decisão 66): não pedido.
- Aviso "vence antes" na tela e o leitor de QR: Transactions 14 (a tela compara com `GET /lots`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `lot_id` nos dois pedidos; `MovementLotOut`; `MovementOut.lots` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `create_movement` valida e aloca no lote (§6.1); `build_movement_outs` lê as alocações (§6.2) |
| `backend/src/modules/inventory/services/lots.py` | alterar | `allocate` aceita um lote escolhido |
| `backend/src/modules/inventory/database/repository.py` | alterar | `allocations_by_movement` em lote (uma consulta por página) |
| `backend/src/modules/inventory/errors.py` | alterar | `lot_item_mismatch` |
| `backend/tests/modules/inventory/test_movements_lot.py` | criar | Casos 01 a 16 |

Conferido no código:
- `ProductionUseRequest` e `StockAdjustmentRequest` herdam de `_UnitMovementRequest` (`schemas/movements.py`), com `extra="forbid"`: o campo novo entra nas duas classes, não na base (Entrada e Perda continuam sem ele).
- A validação do corpo discriminado é feita no router (`routers/movements.py`, "sem a tag no caminho do erro"); `lot_id` segue o mesmo caminho.
- `build_movement_outs` monta a página inteira; as alocações entram numa consulta só pelos ids da página, como `reversal_links`.
- **Testes que mudam:** nenhum. `lots` é campo novo (lista vazia no bruto) e nenhum teste compara o conjunto exato de chaves do `MovementOut` (`grep "set(" tests/modules/inventory/test_movements_*`).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Papéis como hoje (admin e estoquista).

| Rota | Mudança |
|------|---------|
| `POST /movements` Saída | `lot_id` opcional. Informado: o lote precisa ser do insumo, válido e com guardado ≥ quantidade; a Saída tira só dele. As regras do total continuam (físico, guardado, livre) |
| `POST /movements` Ajuste com `direction = increase` | `lot_id` opcional. Informado: a quantidade entra naquele lote (vencido ou esgotado são aceitos: o produto foi achado no pote) |
| `POST /movements` Ajuste com `direction = decrease`, Perda, Entrada | `lot_id` recusado como campo desconhecido |
| `GET /movements`, `GET /movements/{id}`, estorno | `MovementOut.lots` |

### 4.1. Erros

| Código | Status | Campo | Mensagem |
|--------|--------|-------|----------|
| `LOT_NOT_FOUND` | 404 | — | "Lote não encontrado." (como `ITEM_NOT_FOUND` do mesmo corpo) |
| `LOT_ITEM_MISMATCH` | 422 | `lot_id` | "Este lote é de outro insumo." |
| `LOT_EXPIRED` | 409 | `lot_id` | "Lote vencido: não pode sair por aqui." (Saída) |
| `LOT_DEPLETED` | 409 | `lot_id` | "Este lote não tem saldo." (Saída) |
| `INSUFFICIENT_STORED_STOCK` | 409 | `quantity` | "Só 3,5 L guardados neste lote." (Saída) |

## 5. Schemas

```python
class ProductionUseRequest(_UnitMovementRequest):
    movement_type: Literal["production_use"]
    reason: RequiredReason
    lot_id: uuid.UUID | None = None  # decision 68


class StockAdjustmentRequest(_UnitMovementRequest):
    movement_type: Literal["stock_adjustment"]
    direction: AdjustmentDirection
    unit_price: UnitPrice | None = None
    reason: RequiredReason
    lot_id: uuid.UUID | None = None  # increase only (decision 49)

    @model_validator(mode="after")
    def lot_only_on_increase(self) -> Self: ...  # 422 VALIDATION_ERROR on decrease


class MovementLotOut(BaseModel):
    lot: LotRefOut | None  # null = "Sem lote"
    quantity: Decimal  # signed, item display unit, 3 places


class MovementOut(BaseModel):
    ...  # unchanged fields
    lots: list[MovementLotOut]  # empty for a raw item
```

## 6. Especificação técnica

### 6.1. Criar com lote

Depois das conferências de hoje e das da Inventory 18 (§6.6 de lá), com o insumo travado: ler o lote `FOR UPDATE` → conferir empresa (`LOT_NOT_FOUND`), insumo (`LOT_ITEM_MISMATCH`) e, na Saída, situação e guardado → `ledger.append` → alocação única no lote escolhido. Insumo bruto com `lot_id` → `LOT_ITEM_MISMATCH`.

### 6.2. Leitura

`build_movement_outs` chama `allocations_by_movement(movement_ids)` uma vez e preenche `lots` na ordem da alocação.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | O lote é opcional e só onde a decisão pediu (Saída e Ajuste positivo); o resto segue a decisão 66. |
| D2 | Ajuste positivo aceita lote vencido ou esgotado: registra um fato físico; o lote continua vencido e vai para o descarte. |
| D3 | O aviso "vence antes" fica na tela, que já tem a lista de lotes; a API não recusa escolher um lote fora do PVPS. |

## 8. Ajustes em outras specs

- Transactions 02: nota de revisão — Saída e Ajuste positivo de semi-preparado aceitam `lot_id`.

## 9. Critérios de aceite

- [x] Saída com lote tira só daquele lote, com as recusas da §4.1.
- [x] Ajuste positivo com lote entra no lote, inclusive vencido ou esgotado.
- [x] `lot_id` recusado nos outros tipos.
- [x] `MovementOut.lots` em lista, detalhe e estorno, sem consulta por linha.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_movements_lot.py`**
1. Saída com lote: uma alocação no lote; saldo do lote e do insumo corretos.
2. Saída com lote fora da ordem do PVPS é aceita (D3).
3. Lote de outro insumo → `422 LOT_ITEM_MISMATCH`.
4. Lote de outra empresa → `404 LOT_NOT_FOUND`.
5. Lote vencido → `409 LOT_EXPIRED`.
6. Lote esgotado → `409 LOT_DEPLETED`.
7. Quantidade acima do guardado do lote → `409 INSUFFICIENT_STORED_STOCK`.
8. Saída com lote ainda respeita o livre (reservas) → `409 INSUFFICIENT_FREE_STOCK`.
9. Saída com lote cujo guardado foi separado → `409 INSUFFICIENT_STORED_STOCK`.
10. Ajuste positivo com lote: entra no lote; "Sem lote" não muda.
11. Ajuste positivo em lote vencido: aceito; o lote continua vencido.
12. Ajuste negativo com `lot_id` → `422 VALIDATION_ERROR`.
13. Perda e Entrada com `lot_id` → `422 VALIDATION_ERROR`.
14. Insumo bruto com `lot_id` → `422 LOT_ITEM_MISMATCH`.
15. `GET /movements` traz `lots` de cada linha (Saída que tocou dois lotes e o "Sem lote").
16. Estorno de Saída com lote: `lots` do estorno com o sinal oposto, no mesmo lote.
