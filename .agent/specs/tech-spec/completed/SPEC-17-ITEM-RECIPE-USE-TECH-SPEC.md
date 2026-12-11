# Tech-spec 17 — Uso direto ou só em sub-receita

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | — (Tech-spec 09 concluída) |
| Bloqueia     | Stock-Count 18 |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 118; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 72 e 75 (mantidas); [ADR-002](../../../docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) §7 |

---

## 1. Objetivo

Dizer, para um conjunto de insumos, se cada um entra **direto em prato final** ou **só em sub-receita**. O relatório da contagem (Stock-Count 18) usa isso quando não há vendas: o insumo só de sub-receita é julgado pela estimativa das OPs, e o de uso direto mostra "sem vendas para comparar" (118).

## 2. Escopo

**Dentro do escopo**
- Uma leitura no `recipes/public.py`, por `TenantContext`.

**Fora do escopo**
- A classe "revenda": já vem de `StockItemInfo.is_resale` (`inventory`). Juntar as três classes é da Stock-Count 18.
- Rota de API: nenhuma.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/item_use.py` | criar | `ItemRecipeUse` e `get_item_recipe_use` (§6.2) |
| `backend/src/modules/recipes/database/repository.py` | alterar | `recipe_types_using_items` (§6.1) |
| `backend/src/modules/recipes/public.py` | alterar | Reexporta os dois nomes; comentário "Stock count (Tech-spec 17)" |
| `backend/src/modules/recipes/README.md` | alterar | `item_use` na linha de `services/`; `stock_count` em "Quem usa" |
| `backend/tests/test_architecture.py` | alterar | Lista do `recipes` |
| `backend/tests/modules/recipes/test_item_recipe_use.py` | criar | Casos 01 a 08 |
| `.agent/rules/backend-architecture.md` | alterar | Contrato do `recipes` |
| `.agent/CODEMAP.md` | **não muda** | A dependência `stock_count → recipes` entra quando o `stock_count` importar (Stock-Count 18) |

Conferido no código (2026-12-01):
- `recipe_items.inventory_item_id` sempre aponta um insumo, inclusive o semi de uma sub-receita (decisão 3 do `tech-spec`), e tem o índice `ix_recipe_items_company_item`.
- `where_used` sobe **a árvore inteira** e não serve: aqui interessa só o uso imediato. Um bruto que só entra no molho é "só em sub-receita", mesmo que o molho entre num prato.
- O nome `test_item_recipe_use.py` não existe em `tests/` (nome único, aprendizado `pytest-unique-test-basenames`).

## 4. Contrato da API

Nenhuma rota.

## 5. Tipos

```python
class ItemRecipeUse(StrEnum):
    DIRECT = "direct"                    # some active final dish uses the item itself
    SUB_RECIPE_ONLY = "sub_recipe_only"  # only active sub-recipes use it
```

## 6. Especificação técnica

### 6.1. `repository.recipe_types_using_items`

```python
async def recipe_types_using_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> list[tuple[uuid.UUID, str]]:
    """Distinct (item, recipe type) of the active recipes whose lines use the item."""
```

Uma consulta: `recipe_items` com `recipes`, as duas tabelas filtradas por `company_id`, `Recipe.is_active`, `distinct`. Lista vazia de ids não consulta.

### 6.2. `services/item_use.py`

```python
async def get_item_recipe_use(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ItemRecipeUse]:
    """How the active recipes use each item (count decision 118). An item in both uses is DIRECT
    (write-off decision 72). Items no active recipe uses, and ids of another company, are absent."""
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Só fichas **ativas** contam | Ficha inativa não está no cardápio. Contá-la deixaria o insumo para sempre em "sem vendas para comparar". Se um prato inativo ainda vende, as vendas o trazem no esperado, sem depender desta classe |
| D2 | Insumo fora de toda ficha fica ausente | Não é uma terceira classe do acordo. Quem chama decide: sem ficha, nada o explica, e o consumo inteiro é "não explicado" |
| D3 | Só o uso imediato, sem subir a árvore | É a definição da 72: quem chega ao prato pela sub-receita é explicado pela OP |
| D4 | Calculado na leitura, com a ficha de hoje | O relatório é calculado na leitura (116); guardar a classe por contagem não foi pedido |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Uma única consulta para qualquer quantidade de insumos.
- [x] Nenhum dado de outra empresa.
- [x] `test_architecture` e suíte completa do backend verdes; `check_harness.py` limpo.

## 10. Casos de teste

**`test_item_recipe_use.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Bruto só numa sub-receita ativa | `SUB_RECIPE_ONLY` |
| 02 | Bruto num prato final ativo | `DIRECT` |
| 03 | Bruto nos dois | `DIRECT` |
| 04 | Bruto na sub-receita que um prato usa | Bruto `SUB_RECIPE_ONLY`; o semi da sub-receita, `DIRECT` |
| 05 | Prato final inativo e sub-receita ativa | `SUB_RECIPE_ONLY` |
| 06 | Só fichas inativas; insumo sem ficha | Ausentes |
| 07 | Empresa B com prato que usa insumo próprio; pedido da empresa A com ids das duas | Só os da A |
| 08 | Dez insumos; lista vazia | Uma consulta (evento `before_cursor_execute`); nenhuma |
