# Transactions 25 — Estorno que compensa a correção de custo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Transactions 04](./SPEC-04-REVERSAL-TRANSACTIONS.md), [Inventory 60](../../inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md) |
| Bloqueia     | Transactions 26, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 17 a 22; [ADR-004](../../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md) §2.5; pendência da Inventory 60 (revisão 1, item 3) |

> **Revisão 1 (2026-12-23) — implementação:** (1) A prévia não trava nem grava, e não confere os lotes de insumo produzido: só o estorno confere. O custo deles nunca é ajustado à mão (D5), então o aviso não muda. (2) `movement_code` foi de `services/movements.py` para `services/ledger.py`, porque a compensação também precisa dele; `movements.py` continua exportando o nome. (3) Fora da lista da §3: `tests/test_architecture.py` (a compensação entrou na lista dos pontos que escolhem a data do fato, D4). (4) Caso 7: o estorno só zera saldo **e** custo se uma compra posterior substituiu o custo ajustado; o teste monta esse livro. (5) Caso 24: os livros aleatórios passam pelos casos de uso (`stage_movement`, `adjust_cost`, `stage_reversal`), não por HTTP, para caber em 40 s; os casos 25 e 26 são por HTTP, com commits reais. (6) Mutações conferidas numa cópia: sem a compensação, 11 testes falham; com a compensação entrando no replay da média, falha o caso 9. (7) O `downgrade` rodou só no banco descartável do teste da migração, não no banco de desenvolvimento.


---

## 1. Objetivo

Estornar um lançamento **anterior** a uma correção de custo deixa o livro diferente do valor do estoque. Esta spec grava, junto do estorno, uma linha com a diferença. O custo corrigido continua valendo.

| Exemplo | Hoje: estoque × livro | Compensação | Depois |
|---------|-----------------------|-------------|--------|
| Compra de 10 kg por R$ 700 com outros 10 kg de R$ 500; custo corrigido para R$ 45/kg; compra estornada | R$ 450 × R$ 200 | +R$ 250 | R$ 450 × R$ 450 |
| Compra digitada R$ 5.000 no lugar de R$ 500; custo corrigido para R$ 50/kg; compra estornada | R$ 500 × −R$ 4.000 | +R$ 4.500 | R$ 500 × R$ 500 |
| Saída de 4 kg a R$ 50; custo corrigido para R$ 40/kg; saída estornada | R$ 400 × R$ 440 | −R$ 40 | R$ 400 × R$ 400 |

## 2. Escopo

**Dentro do escopo**
- Linha de compensação no estorno manual, no de compra recebida e no de contagem.
- Prévia do estorno: custo e valor que ficam.
- Relatório dos estornos já feitos que ficaram sem compensação, e o comando que os corrige.

**Fora do escopo**
- Divergência de estorno **sem** ajuste de custo no meio (aceita, decisão 13 do [acordo](../../../docs/transactions/ACORDO.md) do `transactions`).
- Estorno de leitura de etiqueta: só existe em insumo produzido, que não aceita ajuste de custo.
- Tela (Transactions 26).

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `alembic/versions/<rev>_inventory_reversal_compensation.py` | criar | Coluna, índice e `CHECK` da §5 |
| `src/modules/inventory/database/model.py` | alterar | `StockMovement.compensates_id`; `COST_ADJUSTMENT_SHAPE` |
| `src/modules/inventory/database/repository.py` | alterar | `last_cost_adjustment_after`; `ledger_for_replay` sem as compensações; `movement_refs` para o vínculo |
| `src/modules/inventory/services/compensation.py` | criar | `stage_compensation` (§6.1) |
| `src/modules/inventory/services/movements.py` | alterar | `stage_reversal`, `_typed_unit_cost`, `build_movement_outs`, `preview_reversal` |
| `src/modules/inventory/services/count_ledger.py` | alterar | `reverse_stock_count` |
| `src/modules/inventory/schemas/movements.py`, `routers/movements.py` | alterar | `MovementOut.compensates`; `ReversalPreviewOut` e a rota |
| `scripts/reversal_compensation.py` | criar | Relatório e correção (§6.5) |
| `tests/modules/inventory/test_reversal_compensation.py`, `test_reversal_compensation_stress.py`, `test_reversal_compensation_migration.py` | criar | §10 |
| `src/modules/inventory/README.md` | alterar | `services/compensation.py` não é primeiro nível: só o texto da linha de `services/`, se citar os arquivos |

`services/purchase_ledger.py` não muda: usa `stage_reversal`. `services/label_uses.py` não muda (§7, D5).

## 4. Contrato da API

### 4.1. `GET /api/v1/inventory/movements/{movement_id}/reversal/preview`

`AdminContext` (o mesmo papel do estorno). Não trava nada e não pede senha. Resposta `200`, `SuccessResponse[ReversalPreviewOut]`:

```json
{ "cost_adjusted": true, "unit": "kg", "stock_after": "10.000", "average_cost_after": "45.0000", "stock_value_after": "450.00" }
```

- `cost_adjusted`: há ajuste feito por uma pessoa depois do lançamento.
- `average_cost_after`: por unidade de exibição, 4 casas; `null` se não sobra saldo nem custo.
- Erros: `MOVEMENT_NOT_FOUND` (404, também de outra empresa) e os mesmos `409` do estorno que não dependem da senha (`MOVEMENT_ALREADY_REVERSED`, `MOVEMENT_NOT_REVERSIBLE`, as recusas por origem, `ITEM_INACTIVE`, `INSUFFICIENT_STOCK`).

### 4.2. `MovementOut`

Campo novo `compensates: MovementRefOut | null` (`id` e `code` do estorno). Só acrescenta (`api-contract` §7.2). A linha de compensação sai com `movement_type = "cost_adjustment"`, `quantity = "0.000"` e `is_reversible = false`.

`POST /movements/{movement_id}/reversal` não muda de contrato: responde o estorno. A compensação aparece na lista.

## 5. Dados

`stock_movements.compensates_id UUID NULL`, chave para `stock_movements.id`, com índice único parcial `uq_stock_movements_compensates_id` (`WHERE compensates_id IS NOT NULL`): **uma compensação por estorno**, mesmo em corrida.

```python
COST_ADJUSTMENT_SHAPE = (
    "movement_type <> 'cost_adjustment' OR ("
    "quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL"
    " AND unit_cost IS NOT DISTINCT FROM average_cost_after"
    " AND (compensates_id IS NOT NULL OR unit_cost IS NOT NULL)"
    " AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL)"
)
# Only a cost adjustment line compensates a reversal
"compensates_id IS NULL OR movement_type = 'cost_adjustment'"  # name="compensates_only_cost_adjustment"
```

O custo pode ser nulo **só** na compensação: o estorno pode zerar o saldo e deixar o insumo sem custo (10 casos em ~100 mil estornos simulados). Com o `CHECK` de hoje, esse estorno daria erro 500.

A migração só acrescenta a coluna (nula, sem reescrever a tabela) e troca o `CHECK`. O `downgrade` recusa se houver linha com `compensates_id`, como a `e3a91c5d7b20`. Confira a cabeça com `alembic heads` antes de criar.

## 6. Especificação técnica

### 6.1. `services/compensation.py`

```python
@dataclass(frozen=True, slots=True)
class CostState:
    """Balance and average of the item at one point of the ledger."""

    balance: Decimal
    average: Decimal | None


async def stage_compensation(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    *,
    original_entry: int,          # entry_number of the first reversed line of the item
    reversal: StockMovement,      # the last reversal line, already in the ledger
    reversed_value: Decimal,      # sum of total_value of the reversal lines of the item
    before: CostState,
) -> StockMovement | None:
    """Closes the ledger with the stock value when a person adjusted the cost after the reversed line
    (Transactions 25). None when there was no adjustment or nothing is missing. The item is locked."""
```

1. `adjustment = repository.last_cost_adjustment_after(item_id, entry_number=original_entry)`: o último `cost_adjustment` com `compensates_id IS NULL`. Sem ele, retorna `None`.
2. `difference = stock_value(reversal.balance_after, reversal.average_cost_after) − stock_value(before.balance, before.average) − reversed_value`. Zero → `None`.
3. Grava por `ledger.append` a linha com `quantity = 0`, `input_unit = item.unit`, `applied_factor = factor_to_base(item.unit)`, `total_value = difference`, `unit_cost = average_cost_after = reversal.average_cost_after`, `compensates_id = reversal.id`, `reason = "Compensação do estorno {código}"` e `effective_at = max(reversal.effective_at, adjustment.effective_at)`.

`ledger.append` calcula `balance_after` pela última linha (o estorno); quantidade zero mantém o saldo.

### 6.2. `stage_reversal`

Guarda `before = CostState(latest.balance_after, latest.average_cost_after)` antes de gravar e chama `stage_compensation` **dentro** do mesmo `begin_nested`, depois de `revert_entry_price`. Estorno e compensação vão ou voltam juntos. A função continua devolvendo o estorno.

### 6.3. `reverse_stock_count`

Para cada insumo comprado, uma vez, depois da última linha de estorno dele: `before` vem de `stock` (saldo e custo antes do estorno da contagem), `original_entry` é o menor `entry_number` das linhas estornadas e `reversed_value` é a soma delas. O insumo produzido é pulado: não aceita ajuste.

### 6.4. Recálculo da média

`ledger_for_replay` filtra `compensates_id IS NULL`: a linha de compensação não entra no recálculo. Se entrasse como ajuste, fixaria um custo que ninguém digitou e erraria a média do estorno seguinte (4.800 de 100 mil livros simulados).

Os outros leitores não mudam. `get_latest_markers` e `lines_after` já ignoram `cost_adjustment`, então a compensação não força recontagem. O CMV já põe o tipo em "Ajuste de custo", fora do CMV.

`_typed_unit_cost` devolve `None` quando `unit_cost` é nulo.

### 6.5. `scripts/reversal_compensation.py`

```
uv run python -m scripts.reversal_compensation                         # report only
uv run python -m scripts.reversal_compensation --apply --company <uuid>
```

- **Relatório (padrão):** transação `READ ONLY`. Lista estorno sem compensação que tem um ajuste de pessoa entre o original e ele. Mostra empresa (id), insumo, código do estorno e a diferença, com o total por empresa.
- **`--apply`:** exige `--company`, trava cada insumo e grava a compensação com data de agora e custo médio atual. Rodar de novo não grava nada (índice único).
- Imprime o host do banco e, em `--apply`, pede para digitar o id da empresa. **O agente nunca roda `--apply` fora do banco local** (`AGENT.md` §6.3).

A diferença de um estorno antigo sai das próprias linhas: `stock_value(estorno) − stock_value(linha anterior) − estorno.total_value`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Linha à parte, não um valor diferente no estorno | O estorno é o espelho exato do original; mudar o valor dele mascararia o que foi desfeito e mudaria as compras do CMV |
| D2 | O tipo continua `cost_adjustment` | O efeito é o mesmo (valor sem quantidade) e o CMV, o consumo e a recontagem já o tratam |
| D3 | Coluna própria, não `reversal_of_id` | Aquela coluna tem índice único e significa "desfaz esta linha" |
| D4 | Data = a mais recente entre estorno e ajuste | Estorno de contagem recebe a data da contagem; a compensação nessa data mudaria o valor do estoque no fechamento anterior ao ajuste |
| D5 | Etiqueta fora | `refuse_semi_prepared` barra o ajuste em insumo produzido; um teste garante que as duas regras andam juntas (caso 14) |
| D6 | Correção dos já afetados por comando do usuário, não na migração | Migração que grava valor em produção não dá para conferir antes |

## 8. Ajustes em outras specs

- [Inventory 60](../../inventory/completed/SPEC-60-COST-ADJUSTMENT-INVENTORY.md): nota de revisão "a pendência do item 3 da revisão 1 foi resolvida pela Transactions 25".
- [Transactions 04](./SPEC-04-REVERSAL-TRANSACTIONS.md): nota de revisão com a linha de compensação.

## 9. Critérios de aceite

- [x] Os três exemplos da §1 fecham com o valor do estoque.
- [x] Estorno sem ajuste no meio grava exatamente as mesmas linhas de hoje.
- [x] Estorno e compensação são atômicos; dois estornos ao mesmo tempo gravam uma compensação.
- [x] O CMV do ciclo é o mesmo com e sem a compensação; ela aparece em "Ajuste de custo".
- [x] A migração sobe e desce no banco local (o `downgrade` pede confirmação) e `alembic check` não acusa diferença.
- [x] O relatório não grava nada.
- [x] Os testes de estresse passam 5 vezes seguidas.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`test_reversal_compensation.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | Compra anterior ao ajuste estornada (R$ 700) | Compensação +250,00; soma do livro = valor do estoque |
| 2 | Compra digitada errada (R$ 5.000) | +4.500,00 |
| 3 | Saída anterior ao ajuste estornada | −40,00 |
| 4 | Compra posterior ao ajuste estornada | Nenhuma compensação |
| 5 | Compra, saída e estorno, sem ajuste | Nenhuma compensação; divergência aceita igual à de hoje |
| 6 | Diferença exatamente zero | Nenhuma linha |
| 7 | Estorno que zera saldo e custo, com compra depois do ajuste | `201`; compensação com custo nulo (hoje daria 500 com o `CHECK`) |
| 8 | Dois lançamentos anteriores ao mesmo ajuste estornados em sequência | Uma compensação por estorno; livro fecha |
| 9 | Compensação seguida de estorno de uma compra posterior | Média igual à do livro sem a compensação (§6.4) |
| 10 | Compra recebida cancelada (`reverse_purchase_entry`) e corrigida | Compensação gravada; preço do fornecedor volta como hoje |
| 11 | Contagem estornada depois de um ajuste | Uma compensação por insumo, com a data do ajuste (D4) |
| 12 | Contagem aberta com o insumo medido | A compensação sozinha não pede recontagem |
| 13 | CMV do ciclo com compra, ajuste e estorno | CMV igual ao do cenário sem erro; valor em `cost_adjustments_value` |
| 14 | Ajuste em insumo produzido | Continua recusado (D5) |
| 15 | `GET .../reversal/preview` com e sem ajuste | Valores iguais aos do estorno feito em seguida |
| 16 | Prévia e estorno de lançamento de outra empresa | `404 MOVEMENT_NOT_FOUND` |
| 17 | Prévia por estoquista e cozinheiro | `403` |
| 18 | Tentar estornar a compensação | `409 MOVEMENT_NOT_REVERSIBLE` |
| 19 | Falha provocada depois do estorno | Nem estorno nem compensação no banco |
| 20 | Relatório: um estorno afetado, um não afetado, outra empresa | Só o afetado; nada gravado |
| 21 | `--apply` duas vezes | Uma compensação; livro fecha |

`test_reversal_compensation_migration.py`

| # | Caso | Esperado |
|---|------|----------|
| 22 | `CHECK` e índice | Compensação sem motivo, com quantidade, ou segunda do mesmo estorno: recusadas pelo banco |
| 23 | `downgrade` com compensação gravada | Recusado |

`test_reversal_compensation_stress.py` (sessões e commits reais, `committed_company`)

| # | Caso | Esperado |
|---|------|----------|
| 24 | 200 livros aleatórios (semente fixa) pela API: compras, saídas, ajustes e estornos em qualquer ordem | Depois de cada estorno com ajuste no meio, a diferença entre livro e valor do estoque não muda (zero centavo) |
| 25 | 20 pedidos paralelos de estorno do **mesmo** lançamento | Um `201`, dezenove `409`; um estorno e uma compensação |
| 26 | 30 pedidos paralelos no mesmo insumo: estornos de lançamentos diferentes, compras, saídas e ajustes | Nenhum `500` nem deadlock; `balance_after` contínuo em `entry_number`; livro fecha nos estornos com ajuste |
