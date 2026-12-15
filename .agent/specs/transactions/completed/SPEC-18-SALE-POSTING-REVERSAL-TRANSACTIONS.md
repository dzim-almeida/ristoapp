# Transactions 18 — Estorno do lançamento de vendas inteiro no livro-razão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 16, Inventory 23, [Transactions 04](./SPEC-04-REVERSAL-TRANSACTIONS.md) |
| Bloqueia     | Sales 08 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 7 e 8 e fatos F3 e F4; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) decisões 1, 2 e 4; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.4 |

> **Revisão 2 (2026-12-01) — série da contagem e da etiqueta:** `reverse_sale_posting` removida (Sales 20). `replay_average` com conjunto continua, para o estorno da contagem.

> **Revisão 1 (2026-11-19) — implementação:** D2 (estorno com insumo inativo) foi aprovada pelo usuário no acordo de 2026-11-19. Fora da lista: `test_sale_reversal_concurrency.py` reaproveita `_ctx`, `_raw_item` e `slow_balance_read` de `test_sale_ledger_concurrency.py` (apoio de teste). Os casos 13 a 15 foram provados falhando sem a trava do insumo (14 e 15) e sem a tradução da corrida perdida no índice único (13).

---

## 1. Objetivo

Dar ao `sales` uma função do `inventory/public.py` que **desfaz o conjunto inteiro de linhas de um lançamento de vendas** (ADR-001, decisão 1):

1. uma linha `reversal` por linha original (as da confirmação **e** as da resolução de divergências), com a mesma origem e a mesma referência (decisão 8);
2. nos **mesmos lotes** de onde cada linha saiu;
3. com o **custo médio refeito como se o conjunto nunca tivesse existido** (`replay_average` passa a aceitar um conjunto de ids);
4. tudo numa transação, sem `commit`, com um insumo travado por vez em ordem de id.

A senha do admin e a justificativa são conferidas pelo `sales` (decisão 8): esta função recebe a justificativa pronta.

## 2. Escopo

**Dentro do escopo**
- `valuation.replay_average` com conjunto; `services/sales_ledger.py` com `reverse_sale_posting`, os DTOs e a exceção; `repository.sale_lines_of`; exportação no `public.py`; `test_architecture`.

**Fora do escopo**
- Conferir senha, justificativa mínima, papel, encerrar divergências pendentes e a situação "estornado" do lançamento: Sales 08. O `sales` trava o lançamento antes de chamar esta função.
- Estorno de linha solta: continua recusado (Transactions 16).
- `reverse_movement` não muda.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/valuation.py` | alterar | `replay_average(lines, skip=)` aceita um id ou um conjunto (§6.1) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `sale_lines_of` (§6.2) |
| `backend/src/modules/inventory/services/sales_ledger.py` | alterar | DTOs, `SaleReversalConflictError`, `reverse_sale_posting` (§5, §6.3) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta o §5 (§6.4) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os nomes novos (caso 18) |
| `backend/tests/modules/inventory/test_valuation.py` | alterar | Casos 16 e 17 |
| `backend/tests/modules/inventory/test_sale_reversal_public.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/inventory/test_sale_reversal_concurrency.py` | criar | Casos 13 a 15 |

`services/sales_ledger.py` nasce na Inventory 23; esta spec só acrescenta.

Conferido no código (2026-11-18):
- **`reverse_movement`** (`services/movements.py:393-462`) é o modelo: `lots.plan_reversal` devolve as partes (`Part`) nos mesmos lotes e `lots.write_parts` grava; a linha de estorno copia `input_quantity`, `input_unit`, `package_id`, `applied_factor` e `unit_cost` do original com sinal trocado e `average_cost_after = replay_average(lines, skip=original.id)`; o índice único `uq_stock_movements_reversal_of_id` barra o segundo estorno (`IntegrityError`).
- **`replay_average`** (`valuation.py:50-65`) pula a linha `skip`, as já estornadas e os próprios `reversal`; refaz saldo e média só com as entradas com custo. Uma saída **não muda a média**, mas muda o **saldo** que pesa na média da entrada seguinte: por isso um conjunto de saídas precisa sair do replay inteiro, não uma a uma.
- **`ledger_for_replay`** (`repository.py:395-412`) devolve todas as linhas do insumo em ordem de `entry_number`, com "já estornada"; as linhas do conjunto ainda não estão estornadas quando ele é lido.
- **`plan_reversal`** (`lots.py:282-315`) só devolve `None` quando uma **parte negativa** não cabe no lote (estorno de entrada). Estorno de saída devolve quantidade positiva e sempre cabe: a Saída volta para a parte guardada do mesmo lote, mesmo vencido ou esgotado (decisão 71 de lotes).
- **`reversal_links`** (`repository.py:495`) dá "{original: estorno}" para uma lista de linhas.
- **`ix_stock_movements_company_reference`** (`company_id`, `reference_id`) serve a busca das linhas do lançamento.
- **Insumo inativo:** `reverse_movement` recusa (`item_inactive`, `movements.py:416`); a produção grava em inativo (decisão 20 da produção). Esta função **aceita** (D2).
- `ledger.append` preenche empresa, autor, saldo; o `CHECK balance_after >= 0` não dispara: estornar uma saída só soma.

## 4. Contrato da API

Nenhuma rota HTTP: só o contrato Python do `public.py`. O `sales` expõe `POST /sales/postings/{posting_id}/reversal` (Sales 08).

## 5. Schemas (DTOs do contrato)

```python
@dataclass(frozen=True, slots=True)
class ReversedSaleLine:
    """What came back to the stock of one item. Base unit; values positive."""

    item_id: uuid.UUID
    quantity: Decimal  # sum of the reversed lines of the item
    total_value: Decimal  # 2 places, the sum of the original values
    lines: int  # how many ledger lines were reversed for the item
    average_cost_after: Decimal | None  # the replayed average, 8 places; None when the balance stays 0


@dataclass(frozen=True, slots=True)
class SaleReversal:
    lines: list[ReversedSaleLine]  # one per item, ordered by item id
    total_value: Decimal  # sum, 2 places
    reversed_lines: int  # ledger lines written


class SaleReversalConflictError(InventoryContractError):
    """The posting's lines are already reversed (or reversed in part): the sales module maps it
    to POSTING_ALREADY_REVERSED."""
```

## 6. Especificação técnica

### 6.1. `valuation.py`

```python
def replay_average(lines: Sequence[ReplayLine], *, skip: uuid.UUID | AbstractSet[uuid.UUID]) -> Decimal | None:
    """... as if `skip` (one line or a set) had never existed."""
    skipped = {skip} if isinstance(skip, uuid.UUID) else skip
    ...
        if line.id in skipped or line.is_reversed or line.movement_type == MovementType.REVERSAL:
            continue
```

O resto não muda; os chamadores de hoje (`skip=original.id`) continuam iguais.

### 6.2. `repository.py`

```python
async def sale_lines_of(session, *, company_id, reference_id) -> list[StockMovement]:
    """The consumption lines of a sale posting (confirmation and shortfall resolutions), by item
    and ledger order."""
    stmt = (select(StockMovement)
            .where(StockMovement.company_id == company_id,
                   StockMovement.reference_id == reference_id,
                   StockMovement.origin == "sales",
                   StockMovement.movement_type == MovementType.SALE_CONSUMPTION)
            .order_by(StockMovement.item_id, StockMovement.entry_number))
    return list(await session.scalars(stmt))
```

### 6.3. `reverse_sale_posting`

**`reverse_sale_posting(session, ctx: SecurityContext, reference: StockReference, *, reason: str) -> SaleReversal`**

1. **Valida** (`InventoryContractError`, nada gravado): `reference.origin` é `SALES`; `reason` com 1 a 500 caracteres.
2. `lines = repository.sale_lines_of(...)`. Vazio → `InventoryContractError` (lançamento sem linhas de consumo, de outra empresa ou inexistente). Código diferente do `reference_code` das linhas → `InventoryContractError`.
3. `links = repository.reversal_links(...)` das linhas. Qualquer linha já estornada → `SaleReversalConflictError` (nada gravado; a função não estorna "o que falta").
4. Agrupa por insumo. Para cada insumo, **em ordem de id**, um por vez:
   1. trava com `repository.get_item(for_update=True)` (insumo desconhecido → `InventoryContractError`; **inativo é aceito**, D2);
   2. `history = repository.ledger_for_replay(...)` (uma vez); `average = replay_average(history, skip={ids das linhas do insumo no conjunto})`;
   3. para cada linha do insumo, em ordem de `entry_number`: `latest = repository.latest_line(...)`; `parts = lots.plan_reversal(session, ctx, item, original, latest.balance_after)` (`None` aqui é dado inconsistente: `assert`); grava, num `begin_nested()`, a linha:

      | Campo | Valor |
      |-------|-------|
      | `movement_type` | `reversal`, `reversal_of_id = original.id` |
      | `input_quantity`, `input_unit`, `package_id`, `applied_factor` | os do original, `input_quantity` com sinal trocado |
      | `quantity`, `total_value` | `−original.quantity`, `−original.total_value` |
      | `unit_cost` | `original.unit_cost` (a saída volta pelo custo com que saiu) |
      | `average_cost_after` | `average` do passo 4.2 (a mesma para todas as linhas do insumo) |
      | `reason` | o recebido |
      | `origin`, `reference_id`, `reference_code` | os do original |

      seguida de `lots.write_parts(...)`. `IntegrityError` no índice `uq_stock_movements_reversal_of_id` (corrida perdida) → `SaleReversalConflictError`, a transação inteira desfeita pelo chamador.
5. Log `inventory_sale_reversed` com `company_id`, `actor_id`, `reference_id`, linhas estornadas e insumos (sem valores).
6. Devolve `SaleReversal`. **Nenhum `commit`:** o `sales` encerra as divergências e marca o lançamento na mesma transação.

Efeito no saldo: cada linha devolve o que saiu, então o saldo de cada insumo volta ao que seria sem o conjunto; a média vem do replay do passo 4.2, que **também** refaz o efeito das Entradas posteriores sobre a média (a diferença aceita do estorno de entrada com baixas no meio, decisão 13 das Movimentações, não existe aqui: o conjunto inteiro sai do cálculo).

### 6.4. `public.py`

Entram no `__all__`: `ReversedSaleLine`, `SaleReversal`, `SaleReversalConflictError`, `reverse_sale_posting`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Falhar inteiro (`SaleReversalConflictError`) se qualquer linha já foi estornada | O conjunto só se desfaz inteiro (ADR-001); um estorno parcial deixaria o custo médio errado |
| D2 | O estorno aceita insumo **inativo** | O estoque precisa voltar; a produção grava em inativo (decisão 20 da produção). Recomendação do roteiro §3.4, adotada sem a conferência do usuário: marcada para revisão |
| D3 | A média de todas as linhas de um insumo é a do replay sem o conjunto | O `average_cost_after` só importa na última linha do insumo; usar a mesma evita um valor intermediário que nunca foi verdade |
| D4 | O `sales` trava o lançamento antes; o índice único é a última defesa | Dois estornos simultâneos do mesmo lançamento: um vence, o outro recebe o conflito (caso 13) |
| D5 | A justificativa chega pronta e vai em todas as linhas | O motivo é do estorno inteiro, e o histórico de cada insumo precisa dele |
| D6 | Sem `commit` | Igual à produção: o chamador encerra divergências e situação do lançamento na mesma transação |

## 8. Ajustes em outras specs e regras

- **Teste existente a conferir:** `test_valuation.py` chama `replay_average(..., skip=<uuid>)`; continua válido (caso 17). `test_movements_reversal.py` não muda.
- **Transactions 04:** "Revisão N — `replay_average` aceita conjunto (Transactions 18); o estorno do lançamento de vendas é do contrato do `sales`."
- `rules/backend-architecture.md` §4: acrescentar "**Estorno de venda (Transactions 18):** DTOs `ReversedSaleLine`, `SaleReversal`; exceção `SaleReversalConflictError`; função `reverse_sale_posting`."
- `docs/transactions/SUMMARY.md` e `CHANGELOG.md`: ao concluir.

## 9. Critérios de aceite

- [x] `reverse_sale_posting` grava uma linha `reversal` por linha original (inclusive as da resolução), com a mesma origem e referência, nos mesmos lotes, sem `commit`.
- [x] O saldo de cada insumo volta ao que seria sem o conjunto e a média é a do replay sem o conjunto, inclusive com Entradas no meio.
- [x] Segundo estorno, ou estorno parcial, → `SaleReversalConflictError`, nada gravado; corrida entre dois estornos termina com um só.
- [x] Funciona com insumo inativo e devolve para lote vencido ou esgotado.
- [x] Cards de Movimentações líquidos (Transactions 16) e `is_reversible` falso nas linhas.
- [x] Casos da §10, teste de arquitetura e suíte completa do backend verdes.

## 10. Casos de teste

Cenário base: Tomate (g/kg) com 10000 g a 0,010/g (média 0,010). Lançamento VD-2026-001 com `post_sale_consumption` (Inventory 23): Tomate 4000 g e Cebola (g/kg, 3000 g a 0,005) 500 g.

**`test_sale_reversal_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `reverse_sale_posting(reference, reason="Arquivo do período errado")` | Duas linhas `reversal` com `reversal_of_id`, `quantity` +4000 e +500, `total_value` +40.00 e +2.50, `unit_cost` do original, `input_quantity` positiva, origem `sales`, mesma `reference_id` e código, motivo; saldos 10000 e 3000; média 0.01000000 e 0.00500000; resultado com 2 insumos, total 42.50, `reversed_lines` 2; sem `commit` |
| 02 | Entrada de 6000 g a R$ 120,00 (total) **depois** da venda (média 0,015, saldo 12000); estorno | Saldo 16000; `average_cost_after` **0.01375000** (replay sem a venda: (10000 × 0,010 + 120) ÷ 16000), não 0,015 |
| 03 | Dois lançamentos no mesmo insumo (VD-001 de 4000 e VD-002 de 1000); estorno do VD-001 | Só as linhas do VD-001 são estornadas; o VD-002 intacto; saldo e média pelo replay sem o VD-001 |
| 04 | Lançamento com falta e resolução: confirmação baixou 3000 de 5000 pedidos; depois da Entrada, a resolução (mesma referência) baixou 2000; estorno | Duas linhas `reversal` para o insumo (3000 e 2000); `ReversedSaleLine.lines` 2, `quantity` 5000; saldo volta ao que era antes das duas baixas somado à Entrada |
| 05 | Semi-preparado: venda tirou 2000 do "Sem lote" e 3000 do lote OP-079 | O estorno devolve 2000 ao "Sem lote" e 3000 ao OP-079; saldos dos lotes de antes; alocações `+2000` e `+3000` nos mesmos lotes |
| 06 | O OP-079 venceu depois da venda; o estorno | Devolve ao mesmo lote (parte guardada); o lote continua vencido; nada vai para outro |
| 07 | Lote esgotado pela venda (saldo 0) | Volta a ter saldo; sem erro |
| 08 | Insumo inativado depois da venda | Estornado normalmente |
| 09 | Separação ativa do semi-preparado durante o estorno | A separação não muda |
| 10 | Segundo `reverse_sale_posting` da mesma referência | `SaleReversalConflictError`; nenhuma linha nova |
| 11 | Violações: referência sem linhas (inexistente, de outra empresa, de produção); código diferente; origem `PRODUCTION`; motivo vazio e com 501 caracteres | `InventoryContractError`; nada gravado |
| 12 | `GET /movements` depois do caso 01 | As linhas originais com `reversed_by` preenchido e `is_reversible` false; as de estorno com `origin` "sales", `reference.code` e `reversal_of`; `GET /movements/summary` do dia: `production_use_value` 0.00 e `reversals_count` 0 |

**`test_sale_reversal_concurrency.py`** (`committed_company`)

| # | Caso | Esperado |
|---|------|----------|
| 13 | Dois estornos simultâneos do mesmo lançamento | Um conclui; o outro recebe `SaleReversalConflictError`; exatamente um estorno por linha; saldo restaurado uma vez |
| 14 | Estorno e Entrada manual simultâneos no mesmo insumo | Terminam sem erro; saldo final = antes + devolvido + Entrada; a média da última linha é a do replay sem o conjunto, com a Entrada |
| 15 | Estorno de um lançamento e confirmação de outro simultâneos nos mesmos dois insumos | Sem deadlock (ordem de id nos dois); saldos certos |

**`test_valuation.py`**

| # | Caso | Esperado |
|---|------|----------|
| 16 | `replay_average(lines, skip={saida_a, saida_b})` com duas saídas e uma entrada depois | A média da entrada sobre o saldo sem as duas saídas |
| 17 | `replay_average(lines, skip=uuid)` | Igual ao comportamento de hoje |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | `src.modules.inventory.public.__all__` | `INVENTORY_PUBLIC_API` com os quatro nomes do §6.4, além dos existentes |
