# Transactions 02 — Lançar movimentação (`POST /movements`)

> **Revisão 9 (2026-12-06) — Inventory 40:** Saída, Perda e Ajuste manuais voltam em `POST /inventory/movements`, sem `lot_id` e com a data de agora; só a Entrada leva `received_at` (decisões 149, 152 e 164). Semi-preparado com lote só mexe no "Sem lote".

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 01 |
| Bloqueia     | Transactions 03, Transactions 04, Transactions 06 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 2, 5, 16 a 23, 25 e 28; [documento do módulo](../../../docs/transactions/README.md) §3; [ADR-001 do `inventory`](../../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md) |

> **Revisão 8 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 29](../../inventory/completed/SPEC-29-RECEIPT-DECLARED-LOSSES-INVENTORY.md) deixa só a Entrada nesta rota, com `received_at`; Saída, Perda e Ajuste respondem `MANUAL_MOVEMENT_NOT_ALLOWED`.

> **Revisão 1 (2026-10-13) — quantidade inteira em g e ml; código depende de `uuid4` (análise pré-aprovação, decisão do usuário):** em `g` e `ml` a quantidade só aceita inteiros (acordo, decisão 22 revisada), para o saldo sempre caber nas 3 casas de kg e L e o "Tudo" zerar exatamente. Validador em `_MovementRequest` (§5.1), caso 18 ampliado, D7 e D8 novas.

> **Revisão 2 (2026-10-13) — implementação:** (1) **Caminho do erro sem a tag do tipo:** com o corpo como união discriminada (§6.4), o Pydantic devolve `stock_adjustment.unit_price` e `production_use.quantity`, e os casos 13, 15 e 18 (e o mapa de campos da Transactions 06) esperam `unit_price` e `quantity`. O router valida o corpo com um `TypeAdapter` numa dependência (`create_movement_body`) e tira a tag do caminho antes do `RequestValidationError`; o contrato da §4 não muda. Efeito colateral: o OpenAPI mostra o corpo como objeto genérico. (2) O builder já nasce em lote (`build_movement_outs`, com `get_ledger_rows`, `reversal_links`, `movement_types_by_id` e `package_names` no repositório) e o `get_movement_out` o chama com uma linha, como a Transactions 03 pede. (3) `REVERSIBLE_TYPES` entra em `constants.py` já nesta spec (o `is_reversible` precisa dele), como strings: o `model.py` importa `constants.py`. (4) `units.unit_label` dá o rótulo "L" usado em `quantity_unit` e no `format_quantity`. (5) Os testes e o código foram escritos juntos: a falha de cada teste antes do código não foi vista um a um; a prova do caso 25 sem a trava foi feita (falhou com `[201, 201]`).

> **Revisão 3 (2026-10-13) — Transactions 04:** `errors.insufficient_stock` ganhou o parâmetro `field` (padrão `"quantity"`); o estorno passa `field=None`.

> **Revisão 4 (2026-10-14) — Transactions 08:** a Entrada aceita `package_id` no lugar de `unit`; `unit` mudou para `_UnitMovementRequest` nas baixas e no Ajuste; o `MovementOut` ganhou `stock_quantity` (quantidade na unidade de exibição).

> **Revisão 5 (2026-10-22) — Fichas técnicas (Inventory 12):** Entrada por compra de insumo semi-preparado recusada com `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, logo depois da checagem de insumo inativo. Saída, Perda e Ajuste seguem as regras atuais.

> **Revisão 6 (2026-10-29) — Reservas (Inventory 14):** Saída acima do saldo livre recusada com `409 INSUFFICIENT_FREE_STOCK`; Perda, Ajuste e Entrada não conferem a reserva (acordo do `production`, decisão 5).


> **Revisão 9 (2026-12-05) — Inventory 40:** o período (`created_from`, `created_to`) de `GET /inventory/movements` e de `GET /inventory/movements/summary` filtra pela data do fato (`effective_at`), não pela do lançamento. Os nomes dos parâmetros não mudam. A lista ganha `include_reversals` (com `movement_type`, traz também os estornos de linhas daquele tipo).
---

> **Revisão 7 (2026-11-05) — Transactions 13:** Saída e Ajuste positivo de insumo semi-preparado aceitam `lot_id` opcional; `MovementOut.lots` traz os lotes tocados.

## 1. Objetivo

Lançar Entrada, Saída, Perda e Ajuste por uma rota única, processada na hora: o servidor trava o insumo, confere o saldo, calcula o custo pelo custo médio móvel e grava a linha no livro-razão por `ledger.append` (Transactions 01). Define também o `MovementOut`, o formato de um lançamento nas respostas, reaproveitado pelas Transactions 03 e 04.

## 2. Escopo

**Dentro do escopo**
- `POST /api/v1/inventory/movements` com corpo discriminado por `movement_type`.
- Regras das decisões 16 a 23: tipo como categoria, motivo, saldo nunca negativo, custo da Entrada e do Ajuste para acrescentar, baixas pelo custo médio.
- `MovementOut` e o código `MV-` (decisão 29).
- Teste de concorrência real.

**Fora do escopo**
- Histórico e cards: Transactions 03. Estorno: Transactions 04.
- Embalagem no lançamento (decisão 22), lote (decisão 4), dispositivo (decisão 15), idempotência (decisão 28): acordo §7.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | criar | Requests e `MovementOut` (§5) |
| `backend/src/modules/inventory/services/movements.py` | criar | `create_movement`, `build_movement_out` (§6.2, §6.3) |
| `backend/src/modules/inventory/routers/movements.py` | criar | Router com `POST /movements` (§6.4) |
| `backend/src/modules/inventory/errors.py` | alterar | `insufficient_stock` (§4.3) |
| `backend/src/modules/inventory/units.py` | alterar | `format_quantity` para mensagens (§6.5) |
| `backend/src/modules/inventory/constants.py` | alterar | `MOVEMENT_REASON_MIN_LENGTH = 3`, `MOVEMENT_REASON_TYPED_MAX_LENGTH = 200`, `MOVEMENT_CODE_LENGTH = 8` |
| `backend/src/main.py` | alterar | `include_router` do router de movimentações (o prefixo `/api/v1/inventory` já está em `NO_STORE_PREFIXES`) |
| `backend/tests/modules/inventory/test_movements_create.py` | criar | Casos 01 a 24 |
| `backend/tests/modules/inventory/test_movements_concurrency.py` | criar | Caso 25 |

Conferido no código: `InventoryWriterContext` (`dependencies.py`) já é admin e estoquista; `lock_item`, `units.to_base`/`to_display`/`factor_to_base`/`is_compatible`, `valuation.entry_total`/`unit_cost`/`moving_average_after`/`round_half_up` existem; `InitialCostRequest` (`schemas/items.py`) já valida "valor total **ou** preço". Nenhum símbolo existente muda; nenhum teste existente quebra.

## 4. Contrato da API

`POST /api/v1/inventory/movements` · `Authorization: Bearer` · admin e estoquista (`InventoryWriterContext`; cozinheiro: `403 FORBIDDEN_ROLE`).

### 4.1. Corpos

Campos comuns: `item_id` (UUID), `quantity` (decimal em string, > 0, até 999999.999; até 3 casas em `kg`, `l` e `un`, **inteiro em `g` e `ml`**), `unit` (`kg`, `g`, `l`, `ml`, `un`), `notes` (opcional, até 1.000; vazio vira `null`).

**Entrada** — `reason` opcional (até 200); `cost` obrigatório, com exatamente um de `total_value` (2 casas) ou `unit_price` (preço por unidade digitada, até 4 casas), maior que zero (decisão 20).

```json
{
  "movement_type": "purchase",
  "item_id": "6f1c…",
  "quantity": "15",
  "unit": "kg",
  "cost": { "unit_price": "100.00" },
  "reason": "Recebimento fornecedor JB",
  "notes": "Pedido #PO-3419"
}
```

**Saída** e **Perda** — `reason` obrigatório (3 a 200 caracteres, sem os espaços das pontas; decisão 17).

```json
{ "movement_type": "production_use", "item_id": "6f1c…", "quantity": "10", "unit": "kg",
  "reason": "Requisição cozinha principal — turno jantar" }
```

**Ajuste** — `direction` (`increase` ou `decrease`), `reason` obrigatório; `unit_price` obrigatório em `increase` (preço por unidade digitada, > 0; a tela pré-preenche com o custo médio, decisão 21) e proibido em `decrease`.

```json
{ "movement_type": "stock_adjustment", "item_id": "6f1c…", "quantity": "2", "unit": "kg",
  "direction": "increase", "unit_price": "89.90", "reason": "Sobra encontrada na contagem" }
```

`movement_type` fora dos quatro (inclusive `initial_balance` e `reversal`) e campo extra: `422 VALIDATION_ERROR`.

### 4.2. Resposta `201`

`SuccessResponse[MovementOut]` (§5.2). Exemplo da Entrada acima, num insumo com 45,5 kg a R$ 89,90/kg:

```json
{
  "id": "3f2a9c1b-…",
  "code": "MV-3F2A9C1B",
  "created_at": "2026-10-13T17:32:10Z",
  "movement_type": "purchase",
  "item": { "id": "6f1c…", "name": "Filé mignon", "sku": "PROD-0012", "category_name": "Carnes", "unit": "kg" },
  "quantity": "15.000",
  "quantity_unit": "kg",
  "unit_cost": "100.0000",
  "total_value": "1500.00",
  "balance_after": "60.500",
  "actor_name": "Admin A",
  "reason": "Recebimento fornecedor JB",
  "notes": "Pedido #PO-3419",
  "reversal_of": null,
  "reversed_by": null,
  "is_reversible": true
}
```

### 4.3. Erros

| Status | Código | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `404` | `ITEM_NOT_FOUND` | — | Insumo inexistente ou de outra empresa | "Insumo não encontrado." (existente) |
| `409` | `ITEM_INACTIVE` | — | Insumo inativo | "Este insumo está inativo. Reative-o antes de continuar." (existente) |
| `409` | `INSUFFICIENT_STOCK` | `quantity` | Saída, Perda ou Ajuste para retirar maior que o saldo | "Saldo insuficiente. Disponível: 45,5 kg." (saldo na unidade de exibição do insumo) |
| `422` | `UNIT_NOT_ALLOWED` | `unit` | Unidade de outra grandeza | "Esta unidade não combina com a unidade de medida do insumo." (existente) |
| `422` | `VALIDATION_ERROR` | do campo | Corpo inválido (§5.1) | Do schema |
| `403` | `FORBIDDEN_ROLE` | — | Cozinheiro | (existente) |

Ordem das verificações: corpo (schema) → insumo existe (com trava) → ativo → unidade → saldo.

## 5. Schemas

### 5.1. Requests (`schemas/movements.py`)

```python
class AdjustmentDirection(StrEnum):
    INCREASE = "increase"
    DECREASE = "decrease"


MovementQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]
RequiredReason = Annotated[
    str, BeforeValidator(strip_text),
    StringConstraints(min_length=MOVEMENT_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH),
]
OptionalReason = Annotated[
    Annotated[str, StringConstraints(max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]
NotesText = Annotated[
    Annotated[str, StringConstraints(max_length=MOVEMENT_NOTES_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]


class _MovementRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    unit: Unit
    notes: NotesText = None

    @model_validator(mode="after")
    def whole_quantity_in_base_units(self) -> Self:
        # g and ml are base units: whole numbers keep every balance exact in kg and L (decision 22)
        if self.unit in WHOLE_QUANTITY_UNITS and self.quantity != self.quantity.to_integral_value():
            raise field_error(
                type(self).__name__, ("quantity",), "Em g e ml, informe a quantidade sem casas decimais.",
                str(self.quantity),
            )
        return self


class PurchaseRequest(_MovementRequest):
    movement_type: Literal["purchase"]
    cost: InitialCostRequest  # total_value or unit_price, same rule as the initial cost (decision 20)
    reason: OptionalReason = None


class ProductionUseRequest(_MovementRequest):
    movement_type: Literal["production_use"]
    reason: RequiredReason


class WasteRequest(_MovementRequest):
    movement_type: Literal["waste"]
    reason: RequiredReason


class StockAdjustmentRequest(_MovementRequest):
    movement_type: Literal["stock_adjustment"]
    direction: AdjustmentDirection
    unit_price: UnitPrice | None = None
    reason: RequiredReason

    @model_validator(mode="after")
    def price_follows_direction(self) -> Self:
        title = type(self).__name__
        if self.direction is AdjustmentDirection.INCREASE and self.unit_price is None:
            raise field_error(title, ("unit_price",), "Informe o preço por unidade.", None)
        if self.direction is AdjustmentDirection.DECREASE and self.unit_price is not None:
            raise field_error(title, ("unit_price",), "A retirada sai pelo custo médio: não informe o preço.", None)
        return self


CreateMovementRequest = Annotated[
    PurchaseRequest | ProductionUseRequest | WasteRequest | StockAdjustmentRequest,
    Field(discriminator="movement_type"),
]
```

- `WHOLE_QUANTITY_UNITS = frozenset({Unit.G, Unit.ML})` no próprio `schemas/movements.py` (revisão 1; em `constants.py` criaria import circular, porque `Unit` vem de `schemas/items.py`, que importa `constants.py`). O validador de `_MovementRequest` roda antes dos validadores das subclasses; a mensagem vai em `field` `quantity`.
- `strip_text` (novo, no mesmo arquivo) remove os espaços das pontas; a contagem de 3 a 200 vale depois disso. `blank_to_none`, `field_error`, `UnitPrice`, `Unit` e `InitialCostRequest` vêm de `schemas/items.py`.
- Mensagens de validação ficam em PT-BR (aparecem na tela), como no resto do módulo.

### 5.2. `MovementOut`

```python
class MovementItemOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category_name: str
    unit: Unit  # the item's display unit


class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str


class MovementOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-" + first 8 hex chars of the id, upper case (decision 29)
    created_at: datetime
    movement_type: MovementType  # the six ledger types
    item: MovementItemOut
    quantity: Decimal  # as typed, signed, 3 places
    quantity_unit: str  # typed unit label ("kg", "L", "un") or the package name of an old line
    unit_cost: Decimal | None  # R$ per typed unit, 4 places
    total_value: Decimal | None  # signed like quantity, 2 places
    balance_after: Decimal | None  # display unit; null when the line may be in an old base unit (§6.3)
    actor_name: str
    reason: str | None
    notes: str | None
    reversal_of: MovementRefOut | None  # this line reverses that one
    reversed_by: MovementRefOut | None  # that line reverses this one
    is_reversible: bool  # reversible type and not reversed yet (decision 11)
```

## 6. Especificação técnica

### 6.1. Sinal e custo por tipo

| Tipo | Sinal | `total_value` | `unit_cost` (por unidade base) | `average_cost_after` |
|------|-------|---------------|--------------------------------|----------------------|
| `purchase` | + | `entry_total(cost, quantity)` | `unit_cost(total, base_qty)` | `moving_average_after(balance, average, base_qty, total)` |
| `stock_adjustment` + `increase` | + | `round_half_up(unit_price × quantity, 0,01)` | `unit_cost(total, base_qty)` | `moving_average_after(...)` |
| `production_use`, `waste`, `stock_adjustment` + `decrease` | − | `−round_half_up(base_qty × average, 0,01)` | `average` | `average` (não muda) |

- `base_qty = to_base(quantity, factor_to_base(unit))`; `quantity` e `input_quantity` gravados com o sinal do tipo; `input_unit = unit`, `package_id = None`, `applied_factor = factor_to_base(unit)`.
- `balance` e `average` vêm de `repository.latest_line` com o insumo travado.
- Baixa com saldo > 0 sempre tem `average` (todo saldo nasceu de uma entrada com custo). Se `average` for `None` com saldo positivo, é dado inconsistente: deixar estourar (`500`), sem tratamento.

### 6.2. `create_movement`

```python
async def create_movement(
    session: AsyncSession, ctx: SecurityContext, payload: CreateMovementRequest
) -> MovementOut:
    item = await lock_item(session, ctx, payload.item_id)  # 404 ITEM_NOT_FOUND
    if not item.is_active:
        raise errors.item_inactive()
    if not is_compatible(payload.unit, BaseUnit(item.base_unit)):
        raise errors.unit_not_allowed("unit")
    factor = factor_to_base(payload.unit)
    base_qty = to_base(payload.quantity, factor)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    sign = _sign_of(payload)
    if sign < 0 and base_qty > balance:
        raise errors.insufficient_stock(to_display(balance, Unit(item.unit)), Unit(item.unit))
    total, cost, average_after = _costs(payload, base_qty, balance, average)
    movement = StockMovement(
        item_id=item.id,
        movement_type=payload.movement_type,
        input_quantity=sign * payload.quantity,
        input_unit=payload.unit,
        applied_factor=factor,
        quantity=sign * base_qty,
        total_value=total,
        unit_cost=cost,
        average_cost_after=average_after,
        reason=payload.reason,
        notes=payload.notes,
    )
    await ledger.append(session, ctx, movement)
    await session.commit()
    logger.info(
        "inventory_movement_created",
        extra={
            "company_id": str(ctx.company_id), "item_id": str(item.id), "movement_id": str(movement.id),
            "movement_type": payload.movement_type, "actor_id": str(ctx.user_id),
        },
    )
    return await get_movement_out(session, ctx, movement.id)
```

- A trava do insumo vale até o `commit`: dois lançamentos simultâneos no mesmo insumo nunca leem o mesmo saldo (decisão 20 do `inventory`).
- O log não leva valores em R$ nem textos digitados.

### 6.3. `build_movement_out` e `get_movement_out`

- `code = "MV-" + str(movement.id).replace("-", "")[:8].upper()`.
- `quantity = input_quantity` (já com sinal, 3 casas); `quantity_unit` = rótulo da unidade (`l` → `"L"`, os demais iguais) ou, sem `input_unit`, o nome da embalagem (linhas de saldo inicial da fase 1).
- `unit_cost` = `round_half_up(abs(total_value) / abs(input_quantity), 0,0001)` — **por unidade digitada**, o mesmo número que o usuário viu ("15 kg × R$ 100,00"). `null` se `total_value` for `null`.
- `balance_after` = `to_display(balance_after, item.unit)`, **exceto** em saldo inicial estornado e em estorno de saldo inicial: essas linhas vêm da troca de unidade base e podem estar numa unidade base antiga (aprendizado do `inventory` de 2026-10-08), então `balance_after = null`.
- `reversal_of`: id e código da linha apontada por `reversal_of_id`. `reversed_by`: a linha cujo `reversal_of_id` aponta para esta (no máximo uma, índice único da Transactions 01).
- `is_reversible = movement_type in {purchase, production_use, waste, stock_adjustment} and reversed_by is None`.
- `get_movement_out(session, ctx, movement_id)` lê a linha com insumo e categoria (filtrando por `company_id`), resolve `reversal_of`/`reversed_by` e chama o builder. A Transactions 03 usa o builder em lote.

### 6.4. Router

```python
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.post("/movements", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[MovementOut])
async def create_movement(
    payload: Annotated[CreateMovementRequest, Body()],
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementOut]:
    return SuccessResponse(data=await movements.create_movement(session, ctx, payload))
```

### 6.5. `units.format_quantity` e `errors.insufficient_stock`

```python
def format_quantity(value: Decimal, unit: Unit) -> str:
    """Decimal(45.500) + kg -> "45,5 kg"; Decimal(12000.000) + g -> "12.000 g" (pt-BR, no trailing zeros)."""


def insufficient_stock(available: Decimal, unit: Unit) -> AppError:
    return ConflictError(
        code="INSUFFICIENT_STOCK",
        message=f"Saldo insuficiente. Disponível: {format_quantity(available, unit)}.",
        field="quantity",
    )
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Corpo discriminado por `movement_type` (união do Pydantic) | Um schema por tipo, com a regra de cada um, numa rota só (decisão 25) |
| D2 | `cost` da Entrada reaproveita `InitialCostRequest` | Mesma regra e mesmas mensagens do custo inicial (decisão 20) |
| D3 | `unit_cost` da resposta por **unidade digitada** | É o número que a tela mostrou ao lançar; independe de a unidade de exibição mudar depois (kg ↔ g) |
| D4 | `quantity` da resposta como digitada | Sempre correta, mesmo para linhas antigas lançadas por embalagem ou noutra base |
| D5 | `balance_after` nulo nas linhas da troca de unidade base | Podem estar noutra unidade base; o resto do livro está sempre na base atual (depois de qualquer lançamento do motor, a base não muda mais) |
| D6 | `409 INSUFFICIENT_STOCK` com `field: "quantity"` | A tela mostra o erro no campo da quantidade |
| D7 | Código `MV-` depende de ids aleatórios (`uuid4` do `UUIDPrimaryKeyMixin`) (revisão 1) | Com `uuid7` (já no Python 3.14), os 8 primeiros caracteres são o relógio e repetiriam para todos os lançamentos do mesmo minuto. Trocar o gerador de id de `stock_movements` exige rever a decisão 29 |
| D8 | Quantidade inteira em `g` e `ml` (revisão 1) | Todo lançamento do motor deixa o saldo em gramas ou mililitros inteiros, exato nas 3 casas de kg e L: a prévia e o "Tudo" da tela usam o mesmo número que a API compara (acordo, decisão 22 revisada) |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Os quatro tipos gravam a linha com sinal, custo, `average_cost_after`, `balance_after`, `actor_name`, `reason` e `notes` conforme a §6.1.
- [x] Baixa maior que o saldo: `409 INSUFFICIENT_STOCK`; baixa exatamente igual ao saldo zera o insumo.
- [x] Concorrência real: duas baixas simultâneas que juntas passam do saldo resultam em um `201` e um `409` (caso 25).
- [x] Depois de uma Entrada, `GET /items/{id}` mostra o custo médio e a última compra novos; depois de um Ajuste positivo, a última compra não muda.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Insumo base: "Filé mignon" (base g, exibição kg) com saldo inicial de 45.500 g a R$ 0,0899/g (`add_balance` com custo próprio).

**`test_movements_create.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Entrada de 15 kg a `unit_price` 100.00 | `201`; `quantity` `15.000`, `unit_cost` `100.0000`, `total_value` `1500.00`, `balance_after` `60.500`; `GET /items/{id}`: `average_cost` `92.4041`, `last_purchase_cost` `100.0000` |
| 02 | Entrada por `total_value` 1500.00 | Mesmo resultado do 01 |
| 03 | Entrada sem `cost` ou com os dois campos de custo | `422 VALIDATION_ERROR` |
| 04 | Saída de 10 kg | `quantity` `-10.000`, `total_value` `-899.00`, `unit_cost` `89.9000`, `balance_after` `35.500`; custo médio do insumo inalterado |
| 05 | Perda de 2,45 kg com motivo "Validade vencida" | `movement_type` `waste`, `balance_after` `43.050` |
| 06 | Saída igual ao saldo (45,5 kg) | `201`, `balance_after` `0.000`; nível `out_of_stock` no detalhe |
| 07 | Saída de 50 kg | `409 INSUFFICIENT_STOCK`, `field` `quantity`, mensagem "Saldo insuficiente. Disponível: 45,5 kg."; nada gravado |
| 08 | Saída em gramas (500 g) num insumo exibido em kg | `quantity` `-500.000`, `quantity_unit` `g`, `balance_after` `45.000` |
| 09 | Saída em `ml` num insumo de base g | `422 UNIT_NOT_ALLOWED`, `field` `unit` |
| 10 | Saída sem `reason`, com `reason` "  ab  " e com 201 caracteres | `422 VALIDATION_ERROR` nos três |
| 11 | Entrada sem `reason` | `201`, `reason` `null` |
| 12 | Ajuste `increase` de 2 kg a 95.00 | `+2.000`, `total_value` `190.00`; `average_cost` do insumo `90.1147`; `last_purchase_cost` inalterado (`89.9000`) |
| 13 | Ajuste `increase` sem `unit_price` | `422`, `field` `unit_price` |
| 14 | Ajuste `decrease` de 1 kg | `-1.000`, pelo custo médio, sem mudar a média |
| 15 | Ajuste `decrease` com `unit_price` | `422`, `field` `unit_price` |
| 16 | Ajuste `decrease` maior que o saldo | `409 INSUFFICIENT_STOCK` |
| 17 | `movement_type` `initial_balance` e `reversal` | `422 VALIDATION_ERROR` |
| 18 | `quantity` `0`, negativo, com 4 casas, como número JSON, e `500.5` em `g` | `422 VALIDATION_ERROR` (no último, `field` `quantity` e "Em g e ml, informe a quantidade sem casas decimais."); `500.000` em `g` e `0.5` em `kg` são aceitos |
| 19 | Insumo inativo | `409 ITEM_INACTIVE` |
| 20 | Insumo da empresa B com o admin da A | `404 ITEM_NOT_FOUND` |
| 21 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 22 | Estoquista lança Saída | `201`, `actor_name` com o nome do estoquista |
| 23 | Resposta | `code` = `"MV-"` + 8 primeiros caracteres hexadecimais do id em maiúsculas; `reversal_of` e `reversed_by` `null`; `is_reversible` `true` |
| 24 | `notes` "   " e com 1.001 caracteres | `null` no primeiro; `422` no segundo |

**`test_movements_concurrency.py`** (`committed_company`, sessões reais)

| # | Caso | Esperado |
|---|------|----------|
| 25 | Saldo de 10 kg; duas Saídas de 7 kg disparadas juntas (`asyncio.gather`) | Um `201` e um `409 INSUFFICIENT_STOCK`; saldo final 3 kg; soma das quantidades = último `balance_after`. A prova de que o teste falha sem a trava é feita uma vez e não fica na suíte (skill `tdd` §5.1) |
