# Inventory 60 — Ajuste manual do custo médio (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Nenhuma em aberto |
| Bloqueia     | Stock-Count 42, Inventory 61, Transactions 24, Inventory 62 |
| Referência   | [Acordo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 3 a 10; [ADR-004](../../../docs/inventory/adr/ADR-004-TROCA-DE-UNIDADE-E-CUSTO-MANUAL.md); [ADR-001](../../../docs/inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md) |

> **Revisão 1 (2026-12-22) — implementação:** (1) Arquivos fora da lista da §3: `services/labels.py` (rótulo "Ajuste de custo" da exportação), docstrings de `services/count_reads.py`, dois casos novos em `tests/modules/inventory/test_valuation.py` (replay) e o caso 21 em `tests/modules/stock_count/test_write_off_api/test_write_off_cost_adjustment.py`, porque usa as fixtures da contagem. (2) O replay (`replay_average`) passa a devolver o custo ajustado mesmo com saldo zero, quando o último fato de custo foi um ajuste (decisão 7: o custo dado a um insumo sem estoque não some ao estornar uma saída). (3) **Limitação aceita por ora, pendente de decisão do usuário:** o caso 9 (estornar uma compra **anterior** ao ajuste mantém o custo ajustado) faz a soma do livro divergir de saldo × custo. Exemplo: 10 kg a R$ 50, compra de 10 kg por R$ 700, ajuste para R$ 45, estorno da compra → livro R$ 200 contra estoque R$ 450. É a mesma classe da D5 da Transactions 04, maior. Recomendação: recusar o estorno de linhas anteriores a um ajuste, como o ADR-004 §4 faz para a troca de unidade. O critério 2 vale para todo fluxo sem esse estorno. (4) `alembic upgrade head` e `alembic check` limpos no banco local; **`downgrade` não rodado** (pede confirmação do usuário, AGENT.md §6.2). (5) Testes escritos logo depois do código, não estritamente antes.

> **Revisão 2 (2026-12-22) — unidade de referência (pedido do usuário):** o corpo aceita `unit` opcional (`kg`, `g`, `l`, `ml`, `un`), a unidade a que `unit_cost` se refere. Sem ela, vale a unidade de exibição, como antes. Unidade de outra grandeza: `422 UNIT_NOT_ALLOWED` no campo `unit`. A linha guarda a unidade digitada em `input_unit` e `applied_factor`, e o histórico mostra o custo por ela. Motivo: num insumo em `g`, R$ 10,85/kg é 0,01085/g e não cabia nas 4 casas. Sem migração.

> **Revisão 3 (2026-12-23), [Transactions 25](../../transactions/completed/SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md):** a pendência do item 3 da Revisão 1 foi resolvida. O estorno de um lançamento anterior ao ajuste grava uma linha de compensação com a diferença; o custo ajustado continua valendo e o livro fecha com o valor do estoque.


---

## 1. Objetivo

Permitir que admin e estoquista corrijam o custo médio de um insumo comprado, com motivo, por um lançamento próprio que mantém o valor do estoque igual ao livro-razão.

Exemplo: 10 kg a R$ 50,00/kg (R$ 500,00). Ajuste para R$ 40,00/kg: linha com quantidade 0 e valor −R$ 100,00; estoque de R$ 400,00.

## 2. Escopo

**Dentro do escopo**
- Tipo `cost_adjustment` no livro-razão, com migração.
- `POST /items/{item_id}/cost-adjustment`.
- Recálculo da média no estorno respeitando o ajuste.
- Leituras da contagem que não podem tratar o ajuste como movimento.

**Fora do escopo**
- Parcela no CMV: Stock-Count 42. Telas: Inventory 61, Transactions 24 e Stock-Count 43.
- Troca de unidade: Inventory 62.

## 3. Arquivos afetados

Em `backend/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/inventory/database/model.py` | alterar | `MovementType.COST_ADJUSTMENT`; `CHECK`s da §6.1 |
| `alembic/versions/<rev>_inventory_add_cost_adjustment.py` | criar | Troca dos `CHECK`s |
| `src/modules/inventory/schemas/items.py` | alterar | `CostAdjustmentRequest` |
| `src/modules/inventory/services/cost_adjustment.py` | criar | Caso de uso `adjust_cost` |
| `src/modules/inventory/routers/items.py` | alterar | Rota |
| `src/modules/inventory/valuation.py` | alterar | `ReplayLine.unit_cost`; `replay_average` |
| `src/modules/inventory/database/repository.py` | alterar | `ledger_for_replay`, `get_latest_markers`, leitura das linhas depois do marcador |
| `src/modules/inventory/services/movements.py` | alterar | `_typed_unit_cost` com quantidade zero |
| `src/modules/inventory/README.md` | alterar | `services/` cita `cost_adjustment.py` |
| `tests/modules/inventory/test_cost_adjustment.py` | criar | Casos da §10 |
| `tests/modules/inventory/test_cost_adjustment_reads.py` | criar | Casos da §10 |

## 4. Contrato da API

`POST /api/v1/inventory/items/{item_id}/cost-adjustment` · admin e estoquista

```json
{ "unit_cost": "40.00", "reason": "Preço da nota digitado errado" }
```

- `unit_cost`: R$ por unidade de exibição do insumo, maior que zero, até 4 casas (`UnitPrice`).
- `reason`: 3 a 200 caracteres (mesma regra de Saída, Perda e Ajuste).
- `200` com `SuccessResponse[ItemOut]` atualizado. Custo igual ao atual: `200`, sem gravar nada.

| Situação | Resposta |
|----------|----------|
| Insumo inexistente ou de outra empresa | `404 ITEM_NOT_FOUND` |
| Insumo inativo | `409 ITEM_INACTIVE` |
| Insumo produzido | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| Cozinheiro | `403` |
| Campo inválido | `422` de validação |

`GET /movements` passa a devolver e a filtrar o tipo `cost_adjustment`: `quantity` e `stock_quantity` zero, `unit_cost` com o custo novo por unidade, `total_value` com a diferença, `is_reversible: false`.

## 5. Schemas

```python
class CostAdjustmentRequest(BaseModel):
    """New average cost, per display unit of the item (Inventory 60)."""

    model_config = ConfigDict(extra="forbid")

    unit_cost: UnitPrice
    reason: AdjustmentReason
```

`AdjustmentReason` repete a definição de `RequiredReason` (`schemas/movements.py`) dentro de `schemas/items.py`: `movements.py` já importa de `items.py`, e o contrário criaria um ciclo.

## 6. Especificação técnica

### 6.1. Livro-razão

- `quantity_not_zero` passa a `quantity <> 0 OR movement_type = 'cost_adjustment'`.
- `movement_type_valid` recebe o tipo novo.
- `CHECK` novo `cost_adjustment_shape`:

```sql
movement_type <> 'cost_adjustment' OR (
  quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL AND unit_cost IS NOT NULL
  AND average_cost_after IS NOT NULL AND average_cost_after = unit_cost
  AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL
)
```

A migração não altera linhas. O `downgrade` falha com mensagem clara se houver linha `cost_adjustment`: apagá-la romperia o livro.

### 6.2. `adjust_cost`

Numa transação, com `lock_item` antes de qualquer leitura:

1. Recusa produzido e inativo.
2. `new = round_half_up(unit_cost / factor_to_base(unit), UNIT_COST_PLACES)`.
3. Lê `repository.latest_line`: saldo e média (0 e `None` sem linhas). Se `new` é a média atual, devolve o insumo sem gravar.
4. `total_value = stock_value(balance, new) - stock_value(balance, average)`.
5. `ledger.append` com quantidade 0, `input_unit` de exibição, `applied_factor` dela, `unit_cost = average_cost_after = new` e o motivo.
6. `commit`, log `inventory_item_cost_adjusted` (sem valores em R$) e `get_item_out`.

### 6.3. Recálculo no estorno

`replay_average` trata a linha assim, antes do ramo de entrada com custo:

```python
if line.movement_type == MovementType.COST_ADJUSTMENT:
    average = line.unit_cost  # the person set it: what came before no longer weighs
    continue
```

Estornar uma compra **anterior** ao ajuste mantém o custo ajustado. Estornar uma **posterior** volta a ele.

### 6.4. Contagem aberta

- `get_latest_markers`: `entry_number` é o da última linha que **não** é `cost_adjustment`. Saldo e média continuam da última linha de todas. Atualizar as docstrings dela e de `get_stock_markers`, que hoje prometem os três valores da mesma linha.
- `get_lines_since`: a consulta deixa de fora `cost_adjustment`.

Assim, ajustar o custo não força recontagem (acordo, decisão 10). A baixa da contagem já usa a média do momento.

### 6.5. Movimentações

`_typed_unit_cost` divide pelo valor digitado; com `cost_adjustment`, devolve `unit_cost × applied_factor` com 4 casas. Os cards do resumo (`_CARD_TYPES`) não mudam.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota própria, não um tipo de `POST /movements` | Não há quantidade, e a importação de movimentações usa aquele corpo |
| D2 | Sem registro na auditoria do insumo | Custo é do livro-razão, que já guarda autor, data e motivo (plano §8) |
| D3 | Não conta como "última compra" | Não é preço pago (ADR-001, decisão 2) |
| D4 | Depois do ajuste, o insumo deixa de ser recém-criado | O livro passa a ter um fato que a exclusão apagaria |

## 8. Ajustes em outras specs

Nota de revisão na [Transactions 04](../../transactions/README.md) (recálculo do estorno) e na Inventory 27 (marcador), ao concluir.

## 9. Critérios de aceite

- [x] O ajuste muda custo médio e valor do estoque, sem mudar o saldo.
- [x] A soma dos valores do livro continua igual ao valor do estoque, com 1 centavo de tolerância (exceto o estorno de compra anterior ao ajuste: Revisão 1, item 3).
- [x] Contagem aberta não pede recontagem por causa de um ajuste.
- [x] `alembic upgrade head` e `alembic check` limpos no banco local; `downgrade` testado só com confirmação do usuário (**não rodado**).
- [x] Suíte completa do backend verde (3695 passed).

## 10. Casos de teste

`test_cost_adjustment.py`

| # | Caso | Esperado |
|---|------|----------|
| 1 | 10 kg a R$ 50, ajuste para R$ 40 | Custo 40, valor 400, linha 0 / −100,00 |
| 2 | Ajuste para cima | Diferença positiva |
| 3 | Insumo em `un` | Fator 1, custo certo |
| 4 | Sem saldo, com histórico | Linha com valor 0; custo novo no `ItemOut` |
| 5 | Sem nenhum lançamento | Idem; `is_newly_created` passa a `false` |
| 6 | Custo igual ao atual | `200`, nenhuma linha nova |
| 7 | Compra depois do ajuste | Média pondera a partir do custo ajustado |
| 8 | Saída depois do ajuste | Sai pelo custo ajustado |
| 9 | Estorno de compra anterior ao ajuste | Custo ajustado mantido |
| 10 | Estorno de compra posterior ao ajuste | Volta ao custo ajustado |
| 11 | Estoquista ajusta; cozinheiro tenta | `200`; `403` |
| 12 | Inativo; produzido; outra empresa | `409`; `409`; `404` |
| 13 | Custo zero, negativo, 5 casas, número JSON; motivo ausente, curto, com 201 caracteres | `422` no campo |
| 14 | Dois ajustes simultâneos (`committed_company`) | Os dois gravados em ordem; soma dos valores fecha |
| 15 | `INSERT` direto fora da forma da §6.1 | `CheckViolation` |

`test_cost_adjustment_reads.py`

| # | Caso | Esperado |
|---|------|----------|
| 16 | `GET /movements` com o filtro do tipo | Só os ajustes, com custo por unidade e diferença |
| 17 | Estorno de um ajuste | `409 MOVEMENT_NOT_REVERSIBLE` |
| 18 | Cards do resumo no período do ajuste | Não mudam |
| 19 | `last_purchase_cost` | Não muda |
| 20 | Marcador antes e depois do ajuste | Mesmo `entry_number`, média nova |
| 21 | Contagem aberta, ajuste e validação | Sem recontagem; baixa pelo custo ajustado |
