# Inventory 23 — Contrato de consumo por venda: prévia e baixa parcial

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 16, [Inventory 17](./SPEC-17-LOTS-ALLOCATIONS-INVENTORY.md) |
| Bloqueia     | Transactions 18, Sales 01 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 3, 5 a 7, 11, 13 a 16 e fatos F2, F5 e F6; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) decisões 3 e 4; [Transactions 11](../../transactions/completed/SPEC-11-PRODUCTION-LEDGER-TRANSACTIONS.md) (o contrato que este repete); [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.3 |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** contrato removido: o `sales` não grava no livro (Sales 20). O tipo `sale_consumption` fica para o histórico.

> **Revisão 1 (2026-11-19):** na implementação, a cobertura é arredondada para baixo à precisão da base (g e ml inteiros, `un` com 3 casas) antes de `posted = min(requested, available)`, para um saldo legado fracionário nunca gerar linha inexata (§6.2 passo 4). Sem efeito nos saldos exatos. Fora da lista "Arquivos afetados": `backend/src/modules/inventory/README.md` (novo arquivo em `services/` e o `sales` como consumidor) e `rules/backend-architecture.md` §4 (pedido pela §8).

---

## 1. Objetivo

Dar ao módulo `sales` a única porta de escrita do consumo por vendas no livro-razão, pelo `inventory/public.py`:

1. **`preview_sale_consumption`**: a conta da conferência, **sem gravar** e sem travar: o que cada insumo baixaria, quanto faltaria, o custo e de qual lote sairia.
2. **`post_sale_consumption`**: a mesma conta, com os insumos travados, gravando **uma linha `sale_consumption` por insumo** com origem `sales` e a referência do lançamento. Baixa **o que o guardado válido cobre** e devolve o resto como divergência (ADR-001, decisão 3); **nunca recusa por falta de saldo** e o livro nunca fica negativo (decisão 6).

A prévia e a baixa usam **uma só função de cálculo**: o número da conferência é o que a confirmação grava (decisão 15).

## 2. Escopo

**Dentro do escopo**
- `services/sales_ledger.py` (DTOs, as duas funções, a conta do que cabe); `units.round_to_base` (arredondamento da decisão 16); `lots.plan_outgoing_parts` (alocação por lote sem gravar); exportação no `public.py`; `test_architecture`.

**Fora do escopo**
- Estorno do lançamento inteiro e `replay_average` com conjunto: Transactions 18.
- Regras do `sales` (fórmula da ficha, soma por insumo, divergência guardada, resolução): `sales` Sales 05 a 07. Este contrato recebe a quantidade já somada por insumo, em unidade base.
- `create_movement` **não muda**: a conta do que cabe é reescrita aqui e comparada com a da Saída manual por teste (roteiro §3.3).
- Valor de custo pela data da venda e validade pela data da venda (acordo §7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/sales_ledger.py` | criar | DTOs, `preview_sale_consumption`, `post_sale_consumption` (§5, §6.2, §6.3) |
| `backend/src/modules/inventory/units.py` | alterar | `round_to_base` (§6.1) |
| `backend/src/modules/inventory/services/lots.py` | alterar | `plan_outgoing_parts`; `_outgoing_parts` ganha o parâmetro `lock` (§6.4) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta o §5 (§6.5) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os nomes novos (caso 21) |
| `backend/tests/modules/inventory/test_sale_ledger_public.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/inventory/test_sale_ledger_concurrency.py` | criar | Casos 17 a 20 |
| `backend/tests/modules/inventory/test_units.py` | alterar | Caso 22 (`round_to_base`) |

Conferido no código (2026-11-18):
- **A Saída manual** (`services/movements.py:208-242`) recusa acima do saldo (`insufficient_stock`), acima do guardado (`separated_stock_locked`), acima do válido (`expired_stock_only`) e acima do livre (`insufficient_free_stock`, que desconta reservas). A venda herda os três primeiros e **ignora reservas** (decisão 13): cada valor sai das mesmas leituras (`repository.lot_figures_by_item`, `separated_figures`) e a conta fica em `sales_ledger.py`, sem tocar `create_movement`.
- **A alocação** (`lots._outgoing_parts`, `lots.py:121-168`) para `AllocationOrder.OUTGOING` sem separado toma "Sem lote" e depois os lotes válidos por vencimento (PVPS), só da parte guardada, nunca o vencido, e **levanta** `InventoryContractError` se não cobre. Por isso a venda limita a quantidade ao que cabe **antes** de alocar. `lots_with_balance(for_update=True)` trava as linhas dos lotes.
- **Cobertura = válido guardado.** Conta: `stored = saldo − separado`; `válido guardado = stored − (vencido − vencido separado)`. É igual à soma das fontes de `_outgoing_parts` (conferido na dedução: `saldo − Σ saldo dos lotes vencidos − separado sem lote − Σ separado dos lotes válidos`). O caso 08 confere por teste.
- **`ledger.append`** (`services/ledger.py`) preenche empresa, autor e saldo; o `CHECK balance_after >= 0` é a última defesa.
- **`production_ledger.py`** é o modelo: nenhuma função faz `commit`; trava os insumos um por vez em ordem de id (`_lock_items`, linhas 55-65); linha lida "como digitada" na unidade de exibição (`_input_of`); insumo inativo também é baixado (decisão 20 da produção).
- **Arredondamento (F6):** `is_exact_in_base` (`units.py:44`) exige g e ml inteiros e `un` com até 3 casas (`QUANTITY_PLACES`, `constants.py`).
- **CHECK `quantity <> 0`** (`model.py:196`): insumo com cobertura zero **não gera linha**.
- `valuation.stock_level` e `BELOW_MINIMUM_LEVELS` (`valuation.py:73,94`) dão o "abaixo do mínimo".
- Nome de arquivo de teste: `test_sale_ledger_*` não existe em `backend/tests/`; único.

## 4. Contrato da API

Nenhuma rota HTTP: só o contrato Python do `public.py` (como a Transactions 11).

## 5. Schemas (DTOs do contrato)

```python
class SaleShortfallReason(StrEnum):
    NO_STOCK = "NO_STOCK"  # the guarded valid stock ran out
    ONLY_EXPIRED = "ONLY_EXPIRED"  # what is missing would be covered by an expired lot alone


@dataclass(frozen=True, slots=True)
class SaleConsumptionRequest:
    """What a sale posting needs of one item. The caller sums per item before calling."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit, > 0, before rounding (the inventory rounds once, decision 16)


@dataclass(frozen=True, slots=True)
class SaleConsumptionLine:
    """The outcome for one item, the same in the preview and in the posting."""

    item_id: uuid.UUID
    requested: Decimal  # base unit, rounded half up to a whole g/ml or 3 places in un; may be 0
    posted: Decimal  # base unit; 0 when nothing could be taken (no ledger line then)
    shortfall: Decimal  # requested - posted
    reason: SaleShortfallReason | None  # None when shortfall == 0
    total_value: Decimal  # 2 places, positive, posted x average of the moment; 0.00 when posted is 0
    unit_cost: Decimal | None  # average of the moment per base unit, 8 places; None without balance
    balance_after: Decimal  # base unit
    level_after: StockLevel
    below_minimum_after: bool  # level_after in OUT_OF_STOCK, CRITICAL or LOW
    allocations: list[LotAllocationInfo] = field(default_factory=list)  # semi-prepared only


@dataclass(frozen=True, slots=True)
class SaleConsumption:
    lines: list[SaleConsumptionLine]  # one per request, ordered by item id
    total_value: Decimal  # sum of the lines, 2 places
```

## 6. Especificação técnica

### 6.1. `units.py`

```python
def round_to_base(quantity: Decimal, base: BaseUnit) -> Decimal:
    """Half up to what the stock accepts: a whole g or ml, or up to 3 places in un (decision 16, F6)."""
    places = QUANTITY_PLACES if base is BaseUnit.UN else Decimal(1)
    return quantity.quantize(places, rounding=ROUND_HALF_UP)
```

Não entra no `public.py`: é detalhe do contrato.

### 6.2. `services/sales_ledger.py` — a conta compartilhada

```python
async def _plan(session, ctx, requests, items, *, now, lock) -> list[_Planned]: ...
```

Para cada pedido, em ordem de id:
1. `requested = round_to_base(request.quantity, base_unit)`.
2. `latest = repository.latest_line(...)`; `balance` e `average` da última linha (0 e `None` sem linha).
3. **Cobertura** `available`:
   - insumo `raw`: `balance`;
   - semi-preparado: `valid_stored = (balance − separado) − (vencido − vencido separado)`, com `lot_figures_by_item` e `separated_figures` (a conta do `create_movement`, sem a parte das reservas).
   - `available = max(valid_stored, 0)`.
4. `posted = min(requested, available)`; `shortfall = requested − posted`.
5. `reason`: `None` sem falta; `ONLY_EXPIRED` se `shortfall > 0` e `expired_stored > 0` e `shortfall <= expired_stored` (`expired_stored = vencido − vencido separado`; um insumo `raw` tem 0); senão `NO_STOCK`. O separado nunca conta como disponível: falta por separado é `NO_STOCK`.
6. Semi-preparado com `posted > 0`: `allocations` por `lots.plan_outgoing_parts` (§6.4); `raw`: vazio.
7. `total_value = round_half_up(posted × average, 2)` (0.00 sem `posted`); `unit_cost = average`.
8. `balance_after = balance − posted`; `level_after = stock_level(balance_after, item.min_stock, item.max_stock)`; `below_minimum_after = level_after in BELOW_MINIMUM_LEVELS`.

### 6.3. As duas funções

**`preview_sale_consumption(session, ctx: TenantContext, requests) -> SaleConsumption`**: valida os pedidos (§6.3.1), lê os insumos sem trava (`get_items_by_ids`) e devolve o plano com `lock=False`. Nada é escrito.

**`post_sale_consumption(session, ctx: SecurityContext, reference: StockReference, requests, *, reason: str | None) -> SaleConsumption`**:
1. Valida (§6.3.1).
2. Trava os insumos, **um por vez em ordem de id** (`repository.get_item(for_update=True)`), como a `_lock_items` da produção; insumo desconhecido ou de outra empresa → `InventoryContractError`.
3. Monta o plano com `lock=True` (as linhas dos lotes ficam travadas por `lots_with_balance(for_update=True)`).
4. Para cada insumo com `posted > 0`, por `ledger.append`:

   | Campo | Valor |
   |-------|-------|
   | `movement_type` | `sale_consumption` |
   | `quantity` | `−posted` (base) |
   | `input_unit`, `input_quantity`, `applied_factor` | unidade de exibição do insumo, `−to_display(posted, unit)`, `factor_to_base(unit)` (exato: `posted` já é exato na base) |
   | `total_value` | `−total_value` do plano |
   | `unit_cost`, `average_cost_after` | a média do momento (saída não a muda) |
   | `reason` | o recebido |
   | `origin`, `reference_id`, `reference_code` | os da referência |

   Em seguida `lots.allocate(session, ctx, item, movement, order=OUTGOING, now=now)`; as `allocations` do resultado são as devolvidas por ela.
5. Log `inventory_sale_posted` com `company_id`, `actor_id`, `reference_id`, número de linhas escritas e de insumos com falta (sem valores, como os outros logs do módulo).
6. **Nenhum `commit`.** Insumo inativo é baixado normalmente.

Chamar a função **de novo** com a mesma referência é permitido: a resolução de divergência (Sales 07) baixa o que faltou depois, com a mesma referência (decisão 7).

#### 6.3.1. Validação (`InventoryContractError`, nada gravado)

Lista vazia; `item_id` repetido; `quantity <= 0`; `reference.origin` diferente de `StockOrigin.SALES`; `reference.code` vazio ou com mais de 30 caracteres (`REFERENCE_CODE_MAX_LENGTH`); `reason` com mais de 500 caracteres.

### 6.4. `services/lots.py`

- `_outgoing_parts` ganha o parâmetro `lock: bool = True` repassado a `lots_with_balance(for_update=lock)`. Os chamadores de hoje não mudam.
- Função nova:

```python
async def plan_outgoing_parts(
    session, ctx, item, *, need: Decimal, balance_before: Decimal, now: datetime, lock: bool
) -> list[LotAllocationInfo]:
    """The lots a Saída of `need` would take, in the order of the Saída, without writing."""
    parts = await _outgoing_parts(session, ctx, item, need=need, balance_before=balance_before,
                                  order=AllocationOrder.OUTGOING, now=now, use_separated=False, lock=lock)
    return [_info(lot, quantity) for lot, quantity, _ in parts]
```

### 6.5. `public.py`

Entram no `__all__`: `SaleShortfallReason`, `SaleConsumptionRequest`, `SaleConsumptionLine`, `SaleConsumption`, `preview_sale_consumption`, `post_sale_consumption`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O `inventory` arredonda; o `sales` manda a soma sem arredondar | A regra de unidade (g inteiro, `un` com 3 casas) é do estoque (F6); uma só fonte evita o arredondamento duplo |
| D2 | `ONLY_EXPIRED` quando o vencido sozinho cobriria a falta (`shortfall <= expired_stored`) | O acordo diz "só havia lote vencido"; a regra fecha o caso misto (parte sem saldo, parte vencida) como `NO_STOCK` |
| D3 | Prévia sem trava | A conferência é previsão (decisão 15): o saldo pode mudar até a confirmação, que recalcula |
| D4 | A venda ignora reservas | Decisão 13: o saldo reservado para uma OP pode ser consumido; a OP só conclui depois de uma Entrada ou Ajuste (`INSUFFICIENT_STOCK`, F9). Aceito pelo usuário |
| D5 | Insumo sem cobertura não gera linha; sai no resultado com `posted = 0` | `CHECK quantity <> 0`; a divergência é guardada pelo `sales` |
| D6 | Insumo inativo é baixado | A venda aconteceu; mesma regra da produção (decisão 20) |
| D7 | A mesma referência pode chamar `post_sale_consumption` várias vezes | A resolução de divergência baixa o resto com a referência do lançamento (decisões 7 e 17) |
| D8 | `create_movement` não muda | Roteiro §3.3: o risco de alterar a Saída manual não compensa; a paridade é testada (caso 08) |

## 8. Ajustes em outras specs e regras

- **Inventory 14 e Transactions 11:** nenhuma nota (o contrato novo não os altera).
- **Teste existente a conferir:** `tests/test_architecture.py::test_inventory_public_contract_exposes_the_recipes_api_and_no_model` (linhas 243-244) vai falhar até receber os seis nomes novos em `INVENTORY_PUBLIC_API` (caso 21); nenhum outro teste existente muda.
- `rules/backend-architecture.md` §4, contrato do `inventory`: acrescentar "**Consumo por venda (Inventory 23):** DTOs `SaleConsumptionRequest`, `SaleConsumptionLine`, `SaleConsumption`; enum `SaleShortfallReason`; funções `preview_sale_consumption`, `post_sale_consumption`. O `sales` é o único chamador de escrita."
- `docs/inventory/SUMMARY.md` e `CHANGELOG.md`: contrato de venda (ao concluir).

## 9. Critérios de aceite

- [x] `post_sale_consumption` grava uma linha `sale_consumption` por insumo com cobertura, com origem, referência, motivo, custo médio do momento e saldo certos; nunca faz `commit`; nunca deixa o saldo negativo.
- [x] Falta de saldo não levanta erro: o resultado traz `posted`, `shortfall` e `reason`; insumo sem cobertura não gera linha.
- [x] A cobertura é a da Saída manual sem reservas: separado e lote vencido intocados; reservas ignoradas.
- [x] `preview_sale_consumption` devolve os mesmos números que a baixa e não grava nada.
- [x] Arredondamento uma vez, half up, g e ml inteiros e `un` com 3 casas.
- [x] Dois lançamentos concorrentes no mesmo insumo nunca baixam mais que o saldo; sem deadlock com insumos em ordem oposta.
- [x] Casos da §10, teste de arquitetura e suíte completa do backend (`TEST_DB=local uv run pytest`) verdes.

## 10. Casos de teste

Cenário base (empresa A, fixtures de `tests/modules/inventory/conftest.py`: `make_item`, `with_cost`, `make_lot`, `add_unlotted`, `make_separation`, `make_reservation`): Tomate (g/kg) com 50000 g a 0,008/g; Cebola (g/kg) com 8000 g a 0,005/g; Ovo (`un`) com 30 a 0,9/un; Molho (`semi_prepared`, g/kg). Referência `StockReference(origin=StockOrigin.SALES, id=..., code="VD-2026-001")`.

**`test_sale_ledger_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `post_sale_consumption` de Tomate 1250 g e Cebola 300 g, motivo "Vendas de 10/11/2026 a 16/11/2026" | Duas linhas `sale_consumption`: Tomate `quantity −1250`, `input_quantity −1.250` kg, `total_value −10.00`, `unit_cost` 0.008; Cebola `−300`, `−1.50`; origem `sales`, `reference_id`, `reference_code`, motivo; `balance_after` 48750 e 7700; `average_cost_after` iguais às médias; resultado com `requested = posted`, `shortfall` 0, `reason` None, total 11.50; sem `commit` |
| 02 | Arredondamento: Tomate 1250,4 → 1250; 1250,5 → 1251; Ovo 12,3456 → 12.346; Tomate 0,3 | `requested` 1250, 1251, 12.346; 0,3 vira `requested` 0, `posted` 0, sem linha e sem falta |
| 03 | Tomate com 1000 g e pedido de 1500 | `posted` 1000, `shortfall` 500, `reason` NO_STOCK, `balance_after` 0, `level_after` OUT_OF_STOCK; uma linha de −1000 |
| 04 | Cebola sem nenhuma linha no livro; pedido de 300 | `posted` 0, `shortfall` 300, NO_STOCK, `unit_cost` None, `total_value` 0.00; **nenhuma linha**; o livro continua vazio para o insumo |
| 05 | Tomate com 50000 g e reserva ativa de 45000 (`make_reservation`); pedido de 50000 | Baixa os 50000 (a reserva é ignorada); a reserva continua `active` |
| 06 | Molho com 10000 g, 4000 separados (`make_separation`); pedido de 8000 | `posted` 6000, `shortfall` 2000, NO_STOCK; o separado intacto (4000) |
| 07 | Molho: lote A de 5000 vencido, lote B de 3000 válido, sem "Sem lote"; pedido de 4000 | `posted` 3000, `shortfall` 1000, `ONLY_EXPIRED`; `allocations` só o lote B; o lote A com 5000 |
| 08 | Mesmo Molho; pedido de 9000 | `posted` 3000, `shortfall` 6000 > vencido (5000) → NO_STOCK |
| 09 | PVPS: Molho com 2000 sem lote, lote OP-079 (5000, vence primeiro) e OP-084 (10000); pedido de 9000 | `allocations`: "Sem lote" 2000, OP-079 5000, OP-084 2000, nessa ordem; saldos dos lotes e `stock_lot_allocations` conferem |
| 10 | **Paridade com a Saída manual:** nos cenários dos casos 03, 06, 07 e 09 (sem reservas), o maior valor que `POST /movements` (Saída, admin) aceita | É igual ao `posted` do contrato; um grama a mais é recusado pela Saída manual |
| 11 | Insumo inativo (Tomate) | Baixado normalmente |
| 12 | Prévia dos casos 01, 03, 07 e 09 | Mesmos `requested`, `posted`, `shortfall`, `reason`, `total_value`, `unit_cost` e `allocations` do `post`; a prévia não cria linha e não altera lote nem separação; um espião em `repository.lots_with_balance` confirma que a prévia o chama com `for_update=False` e a baixa com `True` |
| 13 | Custo: Tomate com média 0,008 e depois de uma Entrada a 0,010 (média 0,009); pedido de 1000 | `unit_cost` 0.00900000, `total_value` 9.00; `average_cost_after` da linha igual à média anterior |
| 14 | Abaixo do mínimo (o `make_item` padrão tem `min_stock` 5000 e `max_stock` 30000; `CRITICAL_RATIO` 0,5): Tomate com 50000 g e pedido de 46000; depois pedido de 49000 | `balance_after` 4000 → `level_after` LOW e `below_minimum_after` True; `balance_after` 1000 → CRITICAL e True; no caso 01 (saldo 48750, acima do máximo) é False com `level_after` EXCESS |
| 15 | Violações: lista vazia; item repetido; quantidade 0 e −1; item da empresa B; item inexistente; origem `PRODUCTION`; código vazio e com 31 caracteres; motivo com 501 | `InventoryContractError`; nada gravado |
| 16 | Duas chamadas com a mesma referência (a segunda com o resto de uma falta, depois de uma Entrada) | A segunda grava uma linha nova com a mesma referência; as duas linhas somam o pedido |

**`test_sale_ledger_concurrency.py`** (dados confirmados com `committed_company`, como `test_reservations_concurrency.py`)

| # | Caso | Esperado |
|---|------|----------|
| 17 | Dois lançamentos simultâneos (`asyncio.gather`, sessões próprias) pedem 30000 g cada de um insumo com 50000 g | Um baixa 30000; o outro 20000 com falta de 10000; saldo final 0; duas linhas; nunca negativo |
| 18 | Dois lançamentos com dois insumos em ordem oposta (A,B e B,A) | Terminam sem deadlock; saldos certos |
| 19 | Dois lançamentos simultâneos de semi-preparado no mesmo lote de 5000 (3000 cada) | Soma das alocações 5000 e falta de 1000 num deles; saldo do lote 0, nunca negativo (`assert_lot_invariants`) |
| 20 | Lançamento de venda e Saída manual simultâneos no mesmo insumo | A soma baixada nunca passa do saldo; o `CHECK` nunca dispara |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | `src.modules.inventory.public.__all__` | `INVENTORY_PUBLIC_API` com os seis nomes do §6.5, além dos existentes |

**`test_units.py`**

| # | Caso | Esperado |
|---|------|----------|
| 22 | `round_to_base` | `Decimal("1250.5")`, g → 1251; `Decimal("1250.4")`, ml → 1250; `Decimal("12.3455")`, un → 12.346; `Decimal("0.4")`, g → 0 |
