# Inventory 40 — Saída, Perda e Ajuste manuais de volta para admin e estoquista

> **Revisão 1 (2026-12-06) — implementação:** (1) O `7d4a6d0^` não existe no clone raso da sessão; o contrato foi lido do pai completo (`e2cea8210a95`, `7d4a6d0` é o commit `7d4a6d0027cb…`), obtido com `git fetch --depth=1`. (2) O ajuste positivo do semi entra no "Sem lote" por `lots.allocate_unlotted`; a Saída, a Perda e o Ajuste negativo conferem `lots.check_unlotted_exit` **antes** de gravar a linha, para a recusa não deixar nada gravado. A ordem das recusas é: saldo total (`INSUFFICIENT_STOCK`, com o saldo) e depois o "Sem lote" (`SEMI_LOT_MANUAL_NOT_ALLOWED`). (3) `ProductionUseRequest`, `WasteRequest` e `StockAdjustmentRequest` ganham `_MovementRequest` como base (item, quantidade e notas); `PurchaseRequest` fica como estava. (4) `create_purchase` virou `create_movement`; `test_architecture.py` (lista das datas do fato) acompanha o nome. (5) Testes de outras specs ajustados: `test_semi_prepared_rules.py::test_manual_movements` (o semi aceita os três tipos no "Sem lote") e `test_movements_reversal.py` já tinha a Perda fora da lista desde a Inventory 39. (6) A Perda manual com o texto digitado "Validade vencida" ficaria sem estorno, pela regra do descarte (Inventory 39 D3, por `reason`): aceito como está. (7) Sem migração. (8) Sem achados na revisão curta.

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-06) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 37 (data do estorno), Inventory 39 (`waste` estornável) |
| Bloqueia     | Transactions 21 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 102 (revista), 149, 152 e 164 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.7 (25) e §5.3; [planejamento do CMV](../../../docs/stock-count/archive/PLANEJAMENTO-CMV.md) §8 (D2), §8.1, §15.2, §15.4 e §15.7; contrato anterior: commit `7d4a6d0^` (`routers/movements.py`, `schemas/movements.py`, `services/movements.py`); resposta do usuário de 2026-12-06: Q7A (aplicada), Q9A (aplicada) |

## 1. Objetivo

A Movimentações do admin **volta à versão anterior** à Inventory 29 (164; planejamento §8.1, "todas as funções anteriores"): Entrada, **Saída**, **Perda** e **Ajuste**, para **admin e estoquista** (P11A), com estorno pelo admin. Diferenças da versão anterior:

- Saída, Perda e Ajuste entram com a **data de agora**; só a Entrada aceita data no passado (149).
- **Semi-preparado com lote não aceita movimento manual** (152): o movimento manual de um semi mexe só no "Sem lote".
- Não há mais separação nem `lot_id` no corpo.

O Ajuste entra no CMV como parte "ajustes" (D2 do planejamento; Stock-Count 30).

## 2. Escopo

**Dentro do escopo**
- `POST /inventory/movements` com `PurchaseRequest | ProductionUseRequest | WasteRequest | StockAdjustmentRequest`, discriminado por `movement_type`, como no commit `7d4a6d0^`, sem `lot_id`.
- `REVERSIBLE_TYPES` = `purchase`, `production_use`, `waste` e `stock_adjustment`.
- Regra do semi: só "Sem lote" (§6.3).
- Sai `purchase_body` e o erro `MANUAL_MOVEMENT_NOT_ALLOWED`.

**Fora do escopo**
- Tela: Transactions 21.
- Perda do cozinheiro, perda pelo lote e descarte: Inventory 39.
- Estorno da leitura: Inventory 38.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `_UnitMovementRequest`, `ProductionUseRequest`, `WasteRequest`, `StockAdjustmentRequest`, `AdjustmentDirection`, `CreateMovementRequest` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `create_movement` no lugar de `create_purchase` (§6.1 e §6.2); `_sign_of`, `_costs` de volta, sem `_chosen_lot` |
| `backend/src/modules/inventory/routers/movements.py` | alterar | Sai `purchase_body` (linhas 28 a 36 hoje); volta `create_movement_body` com `TypeAdapter(CreateMovementRequest)` e `_MOVEMENT_TAGS`, como no `7d4a6d0^` (§6.0) |
| `backend/src/modules/inventory/constants.py` | alterar | `REVERSIBLE_TYPES` com os quatro tipos; `MOVEMENT_REASON_MIN_LENGTH = 3` de volta (saiu na Inventory 29; motivo digitado, decisão 17) |
| `backend/src/modules/inventory/errors.py` | alterar | Sai `MANUAL_MOVEMENT_NOT_ALLOWED`; entra `SEMI_LOT_MANUAL_NOT_ALLOWED`. Os erros que a Inventory 29 tirou eram de reserva, separação e lote no corpo, e não voltam; `insufficient_stock` já existe |
| `backend/tests/modules/inventory/test_movements_create.py` | alterar | Os casos de Saída, Perda e Ajuste da Transactions 02 voltam, sem `lot_id` e sem separado; §10 |
| `backend/tests/modules/inventory/test_purchase_received_at.py` | alterar | `test_other_movements_are_refused` passa a esperar `201` para os três tipos, com `received_at` recusado neles |
| `backend/tests/modules/inventory/test_manual_movements_semi.py` | criar | §10, casos 09 a 14 |
| `backend/tests/modules/inventory/test_manual_reversal.py` | criar | §10, casos 15 a 20 |

**Testes existentes que quebram:** `test_purchase_received_at.py::test_other_movements_are_refused` (os três tipos voltam a ser aceitos) e os que esperam `MANUAL_MOVEMENT_NOT_ALLOWED`. Conferir com `grep -rn "MANUAL_MOVEMENT_NOT_ALLOWED\|manual_movement" backend/tests`.

## 4. Contrato da API

Prefixo `/api/v1/inventory`, sem cache.

> **Contrato aprovado (Q9A, 2026-12-06):** as mudanças de contrato desta seção estão aprovadas pelo usuário, como listadas na tabela "Endpoints da série" do índice do `stock-count`.

| Rota | Papéis | Corpo | Resposta | Erros |
|------|--------|-------|----------|-------|
| `POST /movements` | admin, estoquista | `CreateMovementRequest` | `201` `MovementOut` | Os da Transactions 02 (insumo inativo, unidade, saldo insuficiente com o saldo, custo ausente na entrada do ajuste); `422 RECEIVED_AT_IN_FUTURE` (Entrada); `422` com `received_at` fora da Entrada (`extra="forbid"`); `409 SEMI_LOT_MANUAL_NOT_ALLOWED` ("Semi-preparado com lote só sai pela etiqueta, pela perda do lote ou pela contagem.") |
| `POST /movements/{id}/reversal` | admin | Como hoje | Como hoje | Os de hoje; os quatro tipos sem origem são estornáveis |

## 5. Schemas

Como no commit `7d4a6d0^`, sem `lot_id`:

```python
class _UnitMovementRequest(_MovementRequest):
    """Saída, Perda and Ajuste: always in a unit, dated now (count decision 149)."""

    unit: Unit


class ProductionUseRequest(_UnitMovementRequest):
    movement_type: Literal["production_use"]
    reason: RequiredReason


class WasteRequest(_UnitMovementRequest):
    movement_type: Literal["waste"]
    reason: RequiredReason


class StockAdjustmentRequest(_UnitMovementRequest):
    movement_type: Literal["stock_adjustment"]
    direction: AdjustmentDirection
    unit_price: UnitPrice | None = None  # increase only; the screen fills in the average (decision 21)
    reason: RequiredReason


CreateMovementRequest = Annotated[
    PurchaseRequest | ProductionUseRequest | WasteRequest | StockAdjustmentRequest,
    Field(discriminator="movement_type"),
]
```

`PurchaseRequest` fica como está (com `received_at`). Os validadores da versão anterior (quantidade inteira em g e ml; preço só no aumento) voltam.

## 6. Especificação técnica

### 6.0. A rota antiga (conferida no commit `7d4a6d0^`)

No `7d4a6d0^`, `routers/movements.py` tinha a mesma rota, `POST /inventory/movements`, com `InventoryWriterContext` e o corpo lido por:

```python
_create_movement = TypeAdapter(CreateMovementRequest)
_MOVEMENT_TAGS = frozenset({"purchase", "production_use", "waste", "stock_adjustment"})


def create_movement_body(body: Annotated[dict[str, Any], Body()]) -> CreateMovementRequest:
    """The body discriminated by movement_type. Pydantic puts the tag in the error path
    ("stock_adjustment.unit_price"); the contract names the field alone ("unit_price"), the
    one the screen maps (Transactions 02, revision 2)."""
```

Esta spec traz de volta esse leitor e a rota `create_movement` chamando `movements.create_movement`, no lugar de `purchase_body` e `create_purchase`. Diferenças em relação ao `7d4a6d0^`: sem `lot_id` nos corpos (§6.3), `received_at` só na Entrada (Inventory 29) e a data de agora nos demais (149).

### 6.1. Gravação

`create_movement` trava o item, aplica as regras da Transactions 02 (insumo ativo, unidade compatível, saldo suficiente na saída) e grava pelo `ledger.append` sem `effective_at` para Saída, Perda e Ajuste (agora), e com `received_at` para a Entrada. Custo: Entrada pelo valor digitado; saídas e ajuste negativo pelo custo médio do momento; ajuste positivo pelo `unit_price` (decisão 21).

### 6.2. Bruto e revenda

Sem lotes (decisão 43): a linha não tem alocação, como antes.

### 6.3. Semi-preparado (152)

- Saída, Perda e Ajuste negativo: a quantidade sai só do "Sem lote" (alocação com lote nulo). Se o "Sem lote" não tem o bastante, `SEMI_LOT_MANUAL_NOT_ALLOWED`, mesmo que os lotes tenham saldo.
- Ajuste positivo: entra no "Sem lote".
- Entrada de semi continua recusada (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`).
- O saldo dos lotes porcionados continua igual à soma das etiquetas (121): nenhum movimento manual mexe em lote.

### 6.4. Estorno

`REVERSIBLE_TYPES = frozenset({"purchase", "production_use", "waste", "stock_adjustment"})`. Linha com origem continua recusada. A data segue a Inventory 37 (148). O estorno de um movimento do semi volta ao "Sem lote" (`plan_reversal`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A Saída manual (`production_use`) volta com as outras | Resposta Q7A do usuário (2026-12-06): Saída, Perda e Ajuste voltam conforme a 164 |
| D2 | Mesma rota `POST /movements`, como na versão anterior, e não uma rota própria do ajuste | Resposta Q7A: "na mesma rota de antes"; conferida no `7d4a6d0^` (§6.0). A Transactions 21 a reaproveita |
| D3 | Semi manual só no "Sem lote" | 152 (semi com lote não aceita ajuste) e §15.2 do planejamento (semi sem lote aceita) |
| D4 | Saída, Perda e Ajuste com a data de agora | 149 |

## 8. Ajustes em outras specs

- **Inventory 29** (concluída): nota de revisão "Saída, Perda e Ajuste manuais voltam (Inventory 40; decisão 164 revê a 102)".
- **Transactions 02**, **04** e **13** (concluídas): nota de revisão "contrato de volta pela Inventory 40, sem `lot_id` e com a data de agora".

## 9. Critérios de aceite

- [x] Admin e estoquista lançam Saída, Perda e Ajuste; o cozinheiro recebe `403`.
- [x] As três entram com a data de agora; a Entrada mantém o recebimento.
- [x] Semi-preparado só mexe no "Sem lote"; com lote, recusa.
- [x] O admin estorna os quatro tipos sem origem; a data segue a 148.
- [x] Suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_movements_create.py`** (casos da Transactions 02 que voltam)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Saída de 2 kg de tomate (média R$ 8,00/kg) | `production_use` −2 kg, −R$ 16,00; `effective_at` ≈ agora |
| 02 | Perda de 1 kg | `waste` −1 kg pelo custo médio |
| 03 | Ajuste negativo de 0,5 kg; com `unit_price` | `stock_adjustment` −0,5 kg; com preço: `422` |
| 04 | Ajuste positivo de 1 kg a R$ 9,00/kg | +1 kg, R$ 9,00; custo médio recalculado |
| 05 | Ajuste positivo sem `unit_price` | `422` |
| 06 | Saída maior que o saldo | `409` de saldo insuficiente, com o saldo |
| 07 | `received_at` numa Saída | `422` |
| 08 | Estoquista lança; cozinheiro lança | `201`; `403 FORBIDDEN_ROLE` |

**`tests/modules/inventory/test_manual_movements_semi.py`**

| # | Caso | Esperado |
|---|------|----------|
| 09 | Semi com 1 kg "Sem lote"; Perda de 0,5 kg | Sai do "Sem lote"; lotes intactos |
| 10 | Semi com 0,2 kg "Sem lote" e lote de 5 kg; Saída de 1 kg | `409 SEMI_LOT_MANUAL_NOT_ALLOWED`; nada gravado |
| 11 | Ajuste positivo de semi | Entra no "Sem lote" |
| 12 | `lot_id` no corpo | `422` |
| 13 | Lote porcionado depois do caso 09 | Saldo do lote = soma das etiquetas |
| 14 | Entrada de semi | `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED` (como hoje) |

**`tests/modules/inventory/test_manual_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | Admin estorna Saída, Perda e Ajuste | `reversal` com o valor da original; saldo de volta |
| 16 | Estoquista estorna | `403` |
| 17 | Estorno de Perda depois de contagem validada que mediu o insumo | `effective_at` = agora (148) |
| 18 | Estorno da Perda do semi do caso 09 | Volta ao "Sem lote" |
| 19 | Saída de insumo de outra empresa; estorno de linha de outra empresa | `404 ITEM_NOT_FOUND`; `404` de movimentação não encontrada (como hoje) |
| 20 | Duas Saídas em paralelo que juntas passam do saldo | Uma grava; a outra recebe saldo insuficiente (item travado, decisão 20) |
