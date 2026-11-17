# Transactions 08 — Entrada por embalagem (`POST /movements`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-14) — revisão 2 |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 02 |
| Bloqueia     | Transactions 09 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 22 (revisada), 41 e 20; Transactions 02 §4 e §6; Inventory 04 (embalagens) |

> **Revisão 1 (2026-10-14) — `stock_quantity` no `MovementOut` (Transactions 09 §12, aprovada pelo usuário):** cada lançamento passa a trazer `stock_quantity`, a quantidade com sinal na unidade de exibição do insumo (3 casas), nula nas linhas da troca de unidade base (Transactions 02 D5), como o `balance_after`. Motivo: o diálogo de estorno calculava o efeito no saldo convertendo `quantity` por `quantity_unit`, que numa linha por embalagem é um nome ("Caixa 12 kg"), sem conversão possível, e o fator pode ter mudado desde o lançamento. Em `build_movement_outs`: `stock_quantity=None if old_base else to_display(movement.quantity, unit)`. Arquivos: `schemas/movements.py` (`MovementOut`) e `services/movements.py` (§3). Casos: 26 com `stock_quantity` `24.000`; 36 (Saída de 500 g, `-0.500`); estorno 21 com `-24.000` (§10).

> **Revisão 2 (2026-10-14) — implementação:** (1) O código das regras de erro (`_input_of`, exatidão, quantidade inteira) entrou junto com o caso 26; a falha dos casos 29, 31 e 33 foi provada desligando cada proteção (os três falharam e voltaram a passar). (2) O caso 21 do estorno usa o `client` direto: o `move` do arquivo do estorno sempre manda `unit`. (3) No caso 30, a embalagem da empresa B fica num insumo e numa categoria criados para a B (`make_item(company=company_b)`).

---

## 1. Objetivo

Deixar a Entrada ser lançada por uma embalagem cadastrada do insumo ("2 Caixas de 12 kg a R$ 1.080,00 a caixa"), no lugar da unidade. O servidor confere a embalagem, converte a quantidade para a unidade base pelo fator e grava a linha com a embalagem e uma cópia do fator, como o saldo inicial já faz. Saída, Perda e Ajuste não mudam.

## 2. Escopo

**Dentro do escopo**
- `PurchaseRequest` com `unit` **ou** `package_id` (exatamente um), quantidade de embalagens só inteira.
- Conferências da embalagem: do insumo e da empresa (`404 PACKAGE_NOT_FOUND`), ativa (`409 PACKAGE_INACTIVE`).
- Quantidade na base exata (`422 PACKAGE_QUANTITY_NOT_EXACT`), pela regra da decisão 22.
- Linha gravada com `package_id`, `applied_factor` e `input_unit` vazio; resposta com o nome da embalagem e o custo por embalagem.
- Testes da Entrada por embalagem e do estorno dessa Entrada.

**Fora do escopo**
- A tela (bloco "Tipo de embalagem / unidade" e quadro de equivalência): Transactions 09.
- Embalagem na Saída, na Perda e no Ajuste; criar embalagem pelo lançamento (decisão 41).
- Leitura do histórico e estorno: já tratam linhas por embalagem (`build_movement_outs` busca o nome em `package_names`; `reverse_movement` copia `package_id` e `applied_factor`). Esta spec só prova isso com testes.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `unit` sai de `_MovementRequest` para `_UnitMovementRequest`; `PurchaseRequest` com `unit` ou `package_id` (§5.1); `MovementOut.stock_quantity: Decimal \| None` (revisão 1) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `_input_of` (unidade ou embalagem e o fator) e a conferência da quantidade exata em `create_movement` (§6.2); `stock_quantity` em `build_movement_outs` (revisão 1) |
| `backend/src/modules/inventory/units.py` | alterar | `is_exact_in_base` (§6.1) |
| `backend/src/modules/inventory/errors.py` | alterar | `package_inactive`, `package_quantity_not_exact` (§6.3) |
| `backend/tests/modules/inventory/test_movements_create.py` | alterar | Casos 26 a 35 (§10) |
| `backend/tests/modules/inventory/test_movements_reversal.py` | alterar | Caso 21 (§10) |
| `backend/tests/modules/inventory/test_units.py` | alterar | Caso de `is_exact_in_base` (§10) |

Sem migração: `stock_movements.package_id`, `applied_factor` e o `CHECK unit_or_package` já existem (acordo F3). Sem mudança no router: o corpo continua validado pelo `TypeAdapter` de `create_movement_body` (Transactions 02 revisão 2), que já tira a tag do tipo do caminho do erro.

**Quem mais usa os símbolos alterados** (`grep` em `src/` e `tests/`): `PurchaseRequest` só em `services/movements.py` (`_sign_of`, `_costs`); `payload.unit` só em `create_movement`; `_MovementRequest` só no próprio schema. Os testes atuais mandam sempre `unit` e continuam válidos: nenhum quebra.

## 4. Contrato da API

`POST /api/v1/inventory/movements` · admin e estoquista (sem mudança).

### 4.1. Corpo da Entrada

Igual à Transactions 02 §4.1, com **exatamente um** de:

- `unit` (`kg`, `g`, `l`, `ml`, `un`), como hoje; ou
- `package_id` (UUID de uma embalagem ativa do insumo). A `quantity` é o número de embalagens, **inteiro** (`"2"` ou `"2.000"`; `"1.5"` é recusado).

Com embalagem, `cost.unit_price` é o **preço por embalagem**; `cost.total_value` é o total, como hoje (decisão 41).

```json
{
  "movement_type": "purchase",
  "item_id": "6f1c…",
  "quantity": "2",
  "package_id": "a7d2…",
  "cost": { "unit_price": "1080.00" },
  "reason": "Recebimento fornecedor JB"
}
```

Saída, Perda e Ajuste com `package_id`: `422 VALIDATION_ERROR` (campo extra), como qualquer campo desconhecido.

### 4.2. Resposta `201`

`MovementOut` sem mudança de formato. Exemplo, com "Caixa 12 kg" (fator 12.000 g) num insumo com 45,5 kg a R$ 89,90/kg:

```json
{
  "movement_type": "purchase",
  "quantity": "2.000",
  "quantity_unit": "Caixa 12 kg",
  "unit_cost": "1080.0000",
  "total_value": "2160.00",
  "balance_after": "69.500"
}
```

`quantity_unit` é o nome atual da embalagem (renomeá-la depois muda o rótulo do histórico, não a conta); `unit_cost` é por embalagem (Transactions 02 D3: por unidade digitada).

### 4.3. Erros novos

| Status | Código | `field` | Quando | Mensagem |
|--------|--------|---------|--------|----------|
| `404` | `PACKAGE_NOT_FOUND` | — | Embalagem inexistente, de outro insumo ou de outra empresa | "Embalagem não encontrada." (existente) |
| `409` | `PACKAGE_INACTIVE` | `package_id` | Embalagem inativa | "Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo." |
| `422` | `PACKAGE_QUANTITY_NOT_EXACT` | `quantity` | A quantidade na base não fica exata (§6.1) | "Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade." |
| `422` | `VALIDATION_ERROR` | `unit`, `package_id` ou `quantity` | Nenhum dos dois, os dois, ou quantidade de embalagens com casas (§5.1) | Do schema |

Ordem das verificações: corpo (schema) → insumo existe (com trava) → ativo → **embalagem existe → embalagem ativa** (ou unidade da grandeza) → **quantidade exata na base** → saldo (só nas baixas).

## 5. Schemas

### 5.1. Requests (`schemas/movements.py`)

```python
def _whole_base_quantity(title: str, quantity: Decimal, unit: Unit) -> None:
    if unit in WHOLE_QUANTITY_UNITS and quantity != quantity.to_integral_value():
        raise field_error(title, ("quantity",), "Em g e ml, informe a quantidade sem casas decimais.", str(quantity))


class _MovementRequest(BaseModel):
    # No company_id, created_by nor cost of an outgoing movement: they come from the token
    # and from the ledger
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    notes: NotesText = None


class _UnitMovementRequest(_MovementRequest):
    """Saída, Perda and Ajuste: always in a unit (decision 41 keeps packages out of them)."""

    unit: Unit

    @model_validator(mode="after")
    def whole_quantity_in_base_units(self) -> Self:
        _whole_base_quantity(type(self).__name__, self.quantity, self.unit)
        return self


class PurchaseRequest(_MovementRequest):
    movement_type: Literal["purchase"]
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # a package in place of the unit (decision 41)
    cost: InitialCostRequest  # unit_price per typed unit or per package (decisions 20 and 41)
    reason: OptionalReason = None

    @model_validator(mode="after")
    def unit_or_package(self) -> Self:
        title = type(self).__name__
        if self.unit is not None and self.package_id is not None:
            raise field_error(title, ("package_id",), "Informe a unidade ou a embalagem, não as duas.", str(self.package_id))
        if self.unit is None and self.package_id is None:
            raise field_error(title, ("unit",), "Informe a unidade ou a embalagem.", None)
        if self.unit is not None:
            _whole_base_quantity(title, self.quantity, self.unit)
        elif self.quantity != self.quantity.to_integral_value():
            raise field_error(
                title, ("quantity",), "Informe a quantidade de embalagens sem casas decimais.", str(self.quantity)
            )
        return self


class ProductionUseRequest(_UnitMovementRequest): ...
class WasteRequest(_UnitMovementRequest): ...
class StockAdjustmentRequest(_UnitMovementRequest): ...
```

Os três últimos mantêm os campos e validadores de hoje; só trocam a classe base.

## 6. Especificação técnica

### 6.1. `units.is_exact_in_base`

```python
def is_exact_in_base(base_quantity: Decimal, base: BaseUnit) -> bool:
    """Whole grams and milliliters; units with up to 3 places (decisions 22 and 41)."""
    if base is BaseUnit.UN:
        return base_quantity == base_quantity.quantize(QUANTITY_PLACES)
    return base_quantity == base_quantity.to_integral_value()
```

Um fator fracionado (embalagem cadastrada como "333,3333 g", ou "2,5005 un") pode dar fração de grama mesmo com quantidade inteira de embalagens: 3 × 333,3333 g = 999,9999 g. A regra recusa esse lançamento, em vez de gravar o resíduo que impediria o "Tudo" de zerar (decisão 22).

### 6.2. `create_movement`

```python
async def _input_of(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, payload: CreateMovementRequest
) -> tuple[Unit | None, InventoryItemPackage | None, Decimal]:
    """Typed unit or package, and its factor to the base unit (decisions 22 and 41). Called with
    the item locked: package edits lock it too, so the factor read here is the one recorded."""
    if isinstance(payload, PurchaseRequest) and payload.package_id is not None:
        package = await repository.get_package(
            session, company_id=ctx.company_id, item_id=item.id, package_id=payload.package_id
        )
        if package is None:
            raise errors.package_not_found()
        if not package.is_active:
            raise errors.package_inactive()
        return None, package, package.factor
    assert payload.unit is not None  # guaranteed by the schema
    if not is_compatible(payload.unit, BaseUnit(item.base_unit)):
        raise errors.unit_not_allowed("unit")
    return payload.unit, None, factor_to_base(payload.unit)
```

Em `create_movement`, as linhas da unidade e do fator passam a ser:

```python
    unit, package, factor = await _input_of(session, ctx, item, payload)
    base_qty = to_base(payload.quantity, factor)
    if package is not None and not is_exact_in_base(base_qty, BaseUnit(item.base_unit)):
        raise errors.package_quantity_not_exact()
    ...
    movement = StockMovement(
        ...,
        input_unit=unit,
        package_id=package.id if package else None,
        applied_factor=factor,
        ...,
    )
```

O resto não muda:
- `_costs` usa `entry_total(payload.cost, payload.quantity)`, que já dá preço × quantidade digitada, aqui embalagens.
- `unit_cost` e o custo médio vêm do total e da quantidade na base.
- A "Última compra" sai por unidade base, como antes.

O log `inventory_movement_created` continua sem valores nem textos digitados.

### 6.3. `errors.py`

```python
def package_inactive() -> AppError:
    return ConflictError(
        code="PACKAGE_INACTIVE",
        message="Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo.",
        field="package_id",
    )


def package_quantity_not_exact() -> AppError:
    return _unprocessable(
        "PACKAGE_QUANTITY_NOT_EXACT",
        "Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.",
        "quantity",
    )
```

`package_not_found` já existe (Inventory 04) e vale também para a embalagem de outro insumo ou empresa.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `unit` sai da base comum para `_UnitMovementRequest`; só a Entrada aceita `package_id` | O schema das baixas e do Ajuste continua igual e recusa `package_id` como campo extra, sem regra nova |
| D2 | Erro de "nenhum dos dois" no campo `unit`; de "os dois" no `package_id` | A tela mostra o erro no seletor de unidade ou embalagem, que é um campo só (Transactions 09) |
| D3 | `PACKAGE_NOT_FOUND` sem `field` | Mesmo padrão do `ITEM_NOT_FOUND` (decisão 28); a tela trata pelo código |
| D4 | `PACKAGE_INACTIVE` como `409` com `field` `package_id` | Mesmo status do `ITEM_INACTIVE`; o campo deixa a tela marcar o seletor |
| D5 | A embalagem é lida depois da trava do insumo; sem teste de concorrência novo | Edição, inativação e exclusão de embalagem também travam o insumo (`services/packages.py`): o fator gravado é sempre o vigente. A ordem de trava já é provada pela Transactions 02 (caso 25) |
| D6 | Exatidão conferida no servidor (`422 PACKAGE_QUANTITY_NOT_EXACT`), não só na tela | O fator pode mudar entre abrir o modal e confirmar; a regra da decisão 22 vale para todo lançamento |
| D7 | O histórico mostra o nome **atual** da embalagem | Já é o comportamento de `build_movement_outs`; a quantidade e o custo da linha não dependem do nome |

## 8. Ajustes em outras specs

- **Transactions 02:** nota de revisão — "A Entrada aceita `package_id` no lugar de `unit` (Transactions 08); `unit` mudou para `_UnitMovementRequest` nas baixas e no Ajuste."
- **Acordo:** decisão 22 revisada e decisão 41 (já aplicado em 2026-10-14).

## 9. Critérios de aceite

- [x] Entrada por embalagem grava `package_id`, `applied_factor` igual ao fator da embalagem, `input_unit` vazio e a quantidade na base (caso 26).
- [x] Custo médio e última compra do insumo saem certos depois da Entrada por embalagem (caso 26).
- [x] Embalagem de outro insumo, de outra empresa ou inexistente: `404 PACKAGE_NOT_FOUND`. Embalagem inativa: `409 PACKAGE_INACTIVE`. Nada gravado em nenhum dos casos (casos 30 e 31).
- [x] Quantidade fracionada de embalagens e fator que dá fração de grama são recusados (casos 29 e 33).
- [x] O estorno de uma Entrada por embalagem volta saldo e custos (caso 21 do estorno).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Insumo base: "Filé mignon" (base g, exibição kg) com 45.500 g a R$ 0,0899/g (fixture `filet`). Embalagem "Caixa 12 kg" com fator `12000` (`make_package`). Os corpos com embalagem mandam `unit` `null` ou sem `unit`.

**`test_movements_create.py`** (continua a numeração da Transactions 02, que vai até o 25; docstring "Transactions 08 · case NN")

| # | Caso | Esperado |
|---|------|----------|
| 26 | Entrada de 2 "Caixa 12 kg" a `unit_price` 1080.00 | `201`; `quantity` `2.000`, `quantity_unit` `Caixa 12 kg`, `stock_quantity` `24.000`, `unit_cost` `1080.0000`, `total_value` `2160.00`, `balance_after` `69.500`. Linha: `input_unit` nulo, `package_id` da caixa, `applied_factor` `12000.0000`, `quantity` `24000.0000`. `GET /items/{id}`: `average_cost` `89.9345`, `last_purchase_cost` `90.0000`, a embalagem com `in_use` `true` |
| 27 | Mesma Entrada por `total_value` 2160.00 | Mesmo resultado do 26 |
| 28 | `unit` e `package_id` juntos; nenhum dos dois | `422 VALIDATION_ERROR`, `field` `package_id` ("Informe a unidade ou a embalagem, não as duas.") e `unit` ("Informe a unidade ou a embalagem.") |
| 29 | 1.5 caixa | `422 VALIDATION_ERROR`, `field` `quantity`, "Informe a quantidade de embalagens sem casas decimais."; `2.000` é aceito |
| 30 | Embalagem de outro insumo da empresa A; de um insumo da empresa B; UUID inexistente | `404 PACKAGE_NOT_FOUND` nos três; nenhuma linha gravada |
| 31 | Embalagem inativa | `409 PACKAGE_INACTIVE`, `field` `package_id`; nenhuma linha gravada |
| 32 | Insumo inativo com embalagem ativa | `409 ITEM_INACTIVE` (vem antes da embalagem) |
| 33 | "Pote" com fator `333.3333` (g): 3 potes; insumo de base `un` com "Fardo" de fator `2.5005`: 1 e 2 fardos | `422 PACKAGE_QUANTITY_NOT_EXACT`, `field` `quantity`, nos potes e em 1 fardo; 2 fardos (5,001 un) `201` |
| 34 | `package_id` numa Saída, numa Perda e num Ajuste | `422 VALIDATION_ERROR` nos três |
| 35 | Entrada de 2 caixas; o fator muda para `10000` (`PATCH` da embalagem); nova Entrada de 1 caixa | A primeira linha mantém `applied_factor` `12000.0000`; a segunda grava `10000.0000`; saldo final `79.500` |
| 36 | Saída de 500 g (revisão 1) | `stock_quantity` `-0.500` (em kg, a unidade de exibição) |

**`test_movements_reversal.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | Estorno da Entrada do caso 26 | `201`; linha do estorno com `quantity` `-2.000`, `quantity_unit` `Caixa 12 kg`, `stock_quantity` `-24.000`; insumo volta a `stock` `45.500`, `average_cost` `89.9000` e `last_purchase_cost` `89.9000` |

**`test_units.py`**

| # | Caso | Esperado |
|---|------|----------|
| — | `is_exact_in_base`: `999.9999` g, `1000` g, `5.001` un, `2.5005` un, `500` ml | `False`, `True`, `True`, `False`, `True` |
