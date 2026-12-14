# Stock-Count 35 — Contagem completa pelos grupos que contam no CMV

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-13) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 50](../../inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) (`list_cmv_countable_item_ids`, `has_cmv_group`), [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md), [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 36](./SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md); spec de frontend da série (depois do design) |
| Referência   | [Acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) decisões 180 e 181 (parte do inativo com saldo) e leve L3, Revisão 1; [acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 115, 136 e 150 (Revisão 11) |

> "Grupo" nesta spec é o **grupo de insumo do inventory** (`inventory_groups`). Os grupos de contagem (`stock_count_groups`, rotinas e contagem avulsa "por grupos") não mudam nesta série; saem na série seguinte (acordo, Revisão 1, R2).

> **Revisão 1 (2026-12-13) — implementação:** o `test_all_items_routines_api.py` (Stock-Count 25, caso 10) ganhou um grupo marcado e vazio: sem nenhum grupo marcado a recusa agora é `COUNT_NO_CMV_GROUPS`, e o teste queria `SELECTION_EMPTY`. Fora esse, os testes de hoje seguem sem ajuste. **Numeração:** a série nasceu como Stock-Count 33, 34 e 35 e foi renumerada para 35, 36 e 37 em 2026-12-14, porque outra sessão já tinha concluído a 33 (estoque do ciclo) e a 34 (anéis do cartão).

> **Revisão 2 (2026-12-14) — divisão por grupo ([Stock-Count 38](./SPEC-38-CMV-COMPLETE-COUNT-BY-GROUP-STOCK-COUNT.md)):** a D2 (lista única) deixa de valer: por pedido do usuário a contagem completa passa a ser dividida pelos grupos de insumo, com a opção mínima (a execução aponta também para o grupo de insumo).

---

## 1. Objetivo

A **contagem completa** (`scope="all"` na avulsa e a rotina "Todos os insumos") passa a trazer só os insumos contáveis dos grupos do inventory que contam no CMV: os ativos e os inativos com saldo (180; 150 revista). Sem nenhum grupo marcado, ela é recusada com mensagem própria (L3). Como todos os grupos começam marcados (L1), nada muda até o admin desmarcar um grupo.

O fechamento de ciclo e o CMV passam a seguir a opção na [Stock-Count 36](./SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md).

## 2. Escopo

**Dentro do escopo**
- Composição de `scope="all"` e de `all_items` pelos insumos CMV, na ordem de hoje (categoria e nome), em lista única.
- `COUNT_NO_CMV_GROUPS` na prévia e na criação da avulsa e no início da ocorrência; a prévia da rotina não recusa e mostra 0.
- `cmv_item_ids` em `composition.py`, para a Stock-Count 36.

**Fora do escopo**
- Fechamento, completude e CMV pela opção: Stock-Count 36.
- Dividir a contagem completa por grupo do inventory na medição: fica para a série que remove os grupos de contagem (D2).
- Telas e o rótulo "Todos os insumos": spec de frontend, depois do design.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/services/composition.py` | alterar | `_of_all`, `count_all`, `cmv_item_ids` (§6.1) |
| `backend/src/modules/stock_count/errors.py` | alterar | `count_no_cmv_groups` (§6.2) |
| `backend/src/modules/stock_count/README.md` | alterar | Linha de `services/` (`composition`: contagem completa pelos grupos CMV) |
| `backend/tests/modules/stock_count/test_cmv_complete_count_api.py` | criar | Casos 01 a 12 |

Conferido no código (2026-12-13):
- A contagem completa passa por três pontos: `compose` com `scope="all"`, `compose_routine` com `all_items` (os dois via `_of_all`) e `count_all` (prévia e lista de rotinas, `services/routines.py:91` e `:319`). `covers_all_ids` e `_completeness` também leem os contáveis; são da Stock-Count 36.
- `_of_all` devolve `Composition(items=...)` sem grupos (lista única); `create_ad_hoc` e o início da ocorrência (`executions/occurrences.py:79`) chamam `check_size` depois de compor, então a lista vazia já vira `SELECTION_EMPTY` e acima de 1.000 já vira `SELECTION_TOO_LARGE` (avulsa) ou `COUNT_TOO_MANY_ITEMS` (rotina).
- Nos testes, todo insumo tem grupo do inventory (Inventory 47) e o grupo nasce marcado (Inventory 50): os testes de hoje com `scope="all"` e `all_items` continuam valendo sem ajuste.

## 4. Contrato da API

Nenhuma rota ou campo novo.

| Rota | Mudança |
|------|---------|
| `POST /executions/preview` e `POST /executions` com `scope="all"` | Itens = insumos CMV contáveis |
| `POST /routines/preview` com `all_items=true` | `unique_item_count` = insumos CMV contáveis; 0 sem grupo marcado, sem erro |
| Início da ocorrência de rotina com `all_items` | Mesma composição |

Erro novo:

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `COUNT_NO_CMV_GROUPS` | `422` | Contagem completa e nenhum grupo do inventory conta no CMV | "Nenhum grupo conta no CMV. Marque \"Conta no CMV\" em ao menos um grupo de insumos para fazer a contagem completa." |

O texto é proposta; o design pode trocá-lo por revisão (D3).

## 5. Schemas

Sem mudança.

## 6. Especificação técnica

### 6.1. `services/composition.py`

```python
from src.modules.inventory.public import has_cmv_group, list_cmv_countable_item_ids


async def cmv_item_ids(session: AsyncSession, ctx: SecurityContext) -> list[uuid.UUID]:
    """The items a complete count holds now (decision 180): the active ones and the inactive ones with
    a balance, of the groups that count in the CMV. The limit plus one means "too many"."""
    return await list_cmv_countable_item_ids(session, ctx, limit=EXECUTION_ITEMS_MAX + 1)


async def _of_all(session: AsyncSession, ctx: SecurityContext) -> Composition:
    """What a complete count holds (decisions 115 and 136, revised by 180; L3)."""
    if not await has_cmv_group(session, ctx):
        raise errors.count_no_cmv_groups()
    ids = await cmv_item_ids(session, ctx)
    stock = await get_stock_items(session, ctx, ids)
    return Composition(items=[stock[item_id] for item_id in ids])


async def count_all(session: AsyncSession, ctx: SecurityContext) -> int:
    """How many items a complete count would have now; 0 without a CMV group."""
    return len(await cmv_item_ids(session, ctx))
```

- `list_countable_item_ids` sai do import de `composition.py` quando a Stock-Count 36 trocar `covers_all_ids`; até lá continua usado por ela.
- Grupo marcado só com insumos inativos sem saldo: `has_cmv_group` é verdadeiro e a lista vem vazia, então `check_size` dá `SELECTION_EMPTY`, como hoje.

### 6.2. `errors.py`

```python
def count_no_cmv_groups() -> AppError:
    return _unprocessable(
        "COUNT_NO_CMV_GROUPS",
        'Nenhum grupo conta no CMV. Marque "Conta no CMV" em ao menos um grupo de insumos para fazer a contagem completa.',
    )
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `scope="all"` e `all_items` mantêm o nome na API, com o significado novo. A rotina "Todos os insumos" (136) segue a 180 | Confirmada pelo usuário em 2026-12-13 (Q1). Sem quebra de contrato; o rótulo da tela é do design |
| D2 | A contagem completa continua em lista única, sem dividir por grupo do inventory | Os grupos congelados da execução apontam para `stock_count_groups` (`StockCountExecutionGroup.group_id`); dividir por grupo do inventory muda o model e casa com a remoção dos grupos de contagem, na série seguinte |
| D3 | O texto de `COUNT_NO_CMV_GROUPS` é proposta | Ainda sem frame |
| D4 | A prévia da rotina com `all_items` não recusa sem grupo marcado: mostra 0 | O formulário da rotina só informa; a recusa vale ao abrir a contagem (L3) |

## 8. Ajustes em outras specs (ao concluir)

- [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md): revisão — `scope="all"` pelos insumos CMV e `COUNT_NO_CMV_GROUPS`.
- [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md): revisão — a rotina "Todos os insumos" compõe pelos insumos CMV.

## 9. Critérios de aceite

- [ ] Contagem completa avulsa e da rotina só com os insumos CMV contáveis (casos 01 a 07).
- [ ] Sem grupo marcado, `422 COUNT_NO_CMV_GROUPS` na avulsa e no início da ocorrência; prévia da rotina com 0 (casos 08 a 10).
- [ ] Isolamento por empresa (caso 12).
- [ ] Suíte completa do backend verde (`TEST_DB=local uv run pytest`), sem ajuste nos testes de hoje.

## 10. Casos de teste (`test_cmv_complete_count_api.py`)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Grupos "Secos" (marcado) com Arroz e Feijão e "Limpeza" (desmarcado) com Detergente; prévia `scope="all"` | `item_count=2`; `closing` segue a regra da época (Stock-Count 36 muda) |
| 02 | Criar `scope="all"` do caso 01 | Itens congelados Arroz e Feijão, na ordem de categoria e nome |
| 03 | Insumo inativo com saldo em grupo marcado | Entra |
| 04 | Insumo inativo com saldo em grupo desmarcado | Fica fora |
| 05 | Insumo inativo sem saldo em grupo marcado | Fica fora |
| 06 | Todos os grupos marcados (padrão) | Mesma composição de antes desta spec |
| 07 | Iniciar ocorrência de rotina `all_items` do caso 01 | Mesma composição do caso 02 |
| 08 | Todos os grupos desmarcados; prévia e criação `scope="all"` | `422 COUNT_NO_CMV_GROUPS`; nada gravado |
| 09 | Todos desmarcados; iniciar ocorrência de rotina `all_items` | `422 COUNT_NO_CMV_GROUPS`; nada gravado |
| 10 | Todos desmarcados; `POST /routines/preview` com `all_items=true` | `200`, `unique_item_count=0` |
| 11 | Contagem completa aberta; depois o admin desmarca o grupo do Feijão | A contagem aberta mantém Arroz e Feijão (composição congelada, decisão 23; L5) |
| 12 | Grupo marcado e insumos da empresa B | Fora da contagem completa da empresa A |
