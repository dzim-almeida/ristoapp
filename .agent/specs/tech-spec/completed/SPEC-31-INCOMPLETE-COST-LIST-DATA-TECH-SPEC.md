# Tech-spec 31 — Custo incompleto e dados da lista de fichas (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | `feat/recipes-import-remodel` e `feat/dashboard` na `develop` ([roteiro](../ROTEIRO-REVISAO-FICHAS.md) §1); Tech-spec 03, 04, 10 e 20 |
| Bloqueia     | Tech-spec 36, 37 e 38 |
| Referência   | [Acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) R1, R2, R4 e R5 |

> **Revisão 1 (2026-12-30), ordem do usuário:** implementada sem esperar `feat/recipes-import-remodel` e `feat/dashboard` ([roteiro](../ROTEIRO-REVISAO-FICHAS.md) §1, revisão 1). O conteúdo não muda.

> **Revisão 2 (2026-12-30), implementação:** (1) `repository.active_final_dish_ids` ficou (o `recipes/public.py` da `feat/dashboard` o usa), ao lado de `active_recipe_ids`. (2) O resumo custeia as fichas ativas do tipo pedido uma vez só, para a contagem e as médias. (3) Fora da lista: `tests/modules/inventory/test_ledger.py`, com a mesma correção que a `feat/recipes-import-remodel` já traz (`77e585ae`), porque a suíte da `develop` falhava nele antes desta série.

---

## 1. Objetivo

Parar de avaliar como "Lucrativo" uma ficha com insumo sem custo, e dar à lista os números que a tela precisa: custo total, rendimento, custo por unidade e validade.

## 2. Escopo

**Dentro do escopo**
- Nulos com custo incompleto no detalhe, na prévia e na lista; filtro "custo incompleto"; médias sem essas fichas.
- Campos novos na lista e no resumo.

**Fora do escopo**
- `get_dish_financials` (contrato do painel e de Vendas): já entrega `missing_cost`, e quem lê decide. Não muda.
- Faixas de saúde e margem; custo médio R$ 0,00, que é custo conhecido.
- Telas (Tech-spec 36 a 38).

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/schemas/recipes.py` | alterar | §5 |
| `src/modules/recipes/services/recipes.py` | alterar | `_financials_out`, `_preview_final_dish` e `costing_preview` (§6.1) |
| `src/modules/recipes/services/listing.py` | alterar | `_row`, `list_recipes`, `get_summary` (§6.2, §6.3) |
| `src/modules/recipes/services/shelf_lives.py` | alterar | `list_shelf_lives` no lugar de `has_shelf_life` (§6.2) |
| `tests/modules/recipes/test_recipes_incomplete_cost.py` | criar | §10 |
| `tests/modules/recipes/test_recipes_list.py` | alterar | Conjunto exato de chaves da linha (linha 24) e `test_missing_cost_on_the_row` |
| `tests/modules/recipes/test_recipes_summary.py`, `test_recipes_costing_preview.py`, `test_recipes_create.py`, `test_recipes_tenant_reads.py` | alterar | Só as asserções de ficha com insumo sem custo e as chaves novas |

`has_shelf_life` (função) só é usada em `listing.py`. `RecipeListOut` também sai pelo aparelho (`operational/routers/reading.py`): recebe os campos novos sem mudança de código.

## 4. Contrato da API

Nenhuma rota nova. Campos novos são opcionais para quem já lê; campos que passam a vir `null` já eram anuláveis no schema zod da lista, do detalhe e da prévia.

**`GET /api/v1/recipes/recipes`**: `health` aceita também `incomplete` (só pratos; `403` ao cozinheiro, como hoje).

**`GET /api/v1/recipes/recipes/summary`**: ganha `incomplete_cost`.

**`GET /api/v1/recipes/recipes/{id}`, `POST` e `PATCH` da ficha, e `POST /api/v1/recipes/recipes/costing`**: com `missing_cost` num prato, `suggested_price`, `profit`, `margin_percent`, `margin_band`, `cmv_percent` e `health` vêm `null`.

## 5. Schemas

```python
class HealthFilter(StrEnum):
    """The health bands plus the dishes that have none because a cost is missing."""

    PROFITABLE = "profitable"
    BALANCED = "balanced"
    ALERT = "alert"
    INCOMPLETE = "incomplete"


class RecipeListShelfLifeOut(BaseModel):
    name: str  # conservation mode
    shelf_life: ShelfLifeOut


class RecipeListOut(BaseModel):
    ...  # the fields of today
    consolidated_cost: Decimal | None  # the whole recipe, every cost; null for cooks
    yield_quantity: Decimal
    yield_unit: Unit
    cost_per_unit: Decimal | None  # sub-recipe only, consolidated / yield, 4 places; null for cooks
    shelf_lives: list[RecipeListShelfLifeOut] | None  # by position, the first is the default; null on a dish


class RecipesSummaryOut(BaseModel):
    ...
    incomplete_cost: int | None  # active recipes of the type with a missing cost; null for cooks
```

`ListRecipesQuery.health` passa a `HealthFilter | None`. O enum `Health` não ganha valor: ele está no contrato público e no zod publicado.

## 6. Especificação técnica

### 6.1. Avaliação só com custo inteiro

Uma função em `services/recipes.py`, usada pelo detalhe e pela prévia:

```python
_NEEDS_FULL_COST = ("suggested_price", "profit", "margin_percent", "margin_band", "cmv_percent", "health")


def _without_verdict(out: FinalDishFinancialsOut) -> FinalDishFinancialsOut:
    """With a missing cost these would read better than the truth (review R1)."""
    return out.model_copy(update=dict.fromkeys(_NEEDS_FULL_COST))
```

- `_financials_out(financials, *, missing_cost)`; `costing.py` continua puro e sem saber disso.
- Na prévia, `missing_cost` é o de qualquer linha com custo calculado. Linha com `cost: null` (insumo desconhecido ou unidade errada) não entra nessa conta: é erro de preenchimento, já marcado na linha.
- No preparo, nada vira `null`: a tela mostra o custo parcial com o aviso.

### 6.2. Lista

- `_row`: `cmv_percent` e `health` `null` com `cost.missing_cost`. `consolidated_cost`, `cost_per_unit` e `cost_per_portion` seguem com o valor parcial; `missing_cost` avisa. Todos `null` para o cozinheiro.
- `list_shelf_lives(session, ctx, recipe_ids)` devolve os prazos por ficha com o nome do modo: uma consulta em `recipe_shelf_lives` e uma de `get_conservation_modes`, só para a página. `has_shelf_life` da linha sai de "a lista não está vazia".
- Com o filtro de saúde, `incomplete` casa com `cost.missing_cost`; as três faixas exigem `not cost.missing_cost`.

### 6.3. Resumo

- Médias só dos pratos ativos com `missing_cost` falso. Sem nenhum, `null`.
- `incomplete_cost` conta as fichas ativas do tipo pedido (ou de todos). Para o preparo isso passa a custear os preparos ativos: `repository.active_final_dish_ids` ganha o irmão `active_recipe_ids(company_id, recipe_type)`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `null` na API, e não só na tela | A mesma regra vale para lista, detalhe, prévia, aparelho e filtro |
| D2 | `incomplete` só no filtro, fora do enum `Health` | Valor novo num enum de resposta quebra a tela publicada antes da troca |
| D3 | Preço sugerido também some | Calculado sobre custo menor que o real, sugere vender barato |
| D4 | `cost_per_portion` do preparo continua na resposta | Contrato publicado; a tela deixa de usá-lo |

## 8. Ajustes em outras specs

Ao concluir, notas de revisão na [Tech-spec 02](./SPEC-02-RECIPE-TREE-COSTING-TECH-SPEC.md) (decisão 21: o zero vale para a soma, não para a avaliação) e na [Tech-spec 04](./SPEC-04-RECIPE-LIST-SUMMARY-TECH-SPEC.md) (campos, filtro e médias).

## 9. Critérios de aceite

- [x] Prato com um insumo sem custo nunca devolve faixa de saúde, em nenhuma rota.
- [x] O mesmo prato não muda as médias do resumo.
- [x] O custo por kg da lista é igual ao `cost_per_unit` do detalhe e ao `by-item` do Estoque.
- [x] A lista sem filtro de saúde faz no máximo 1 consulta a mais que hoje, com 1 ou 20 fichas.
- [x] O cozinheiro e o aparelho não recebem nenhum valor em R$.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_recipes_incomplete_cost.py`**

1. Prato com um de dois insumos sem custo: detalhe com custo parcial e os seis campos `null`.
2. Insumo sem custo dentro de um preparo do prato: mesmo resultado.
3. Insumo com custo médio R$ 0,00: não é incompleto; saúde calculada.
4. Prévia com insumo sem custo: seis campos `null`; ao trocar por um com custo, voltam.
5. Prévia com linha de unidade incompatível e o resto com custo: a avaliação aparece.
6. Lista: prato incompleto com `cmv_percent` e `health` `null`, `missing_cost` verdadeiro.
7. Filtro `incomplete` devolve só os incompletos, com total e páginas certos; `profitable` não os devolve.
8. Resumo: dois pratos completos e um incompleto: média dos dois, `incomplete_cost` 1. Só incompletos: médias `null`.
9. Resumo de preparos: `incomplete_cost` conta os preparos ativos; inativo não conta.
10. Preparo na lista: custo total com mão de obra e perdas, rendimento `2.500` `kg`, custo por kg com 4 casas.
11. Preparo com dois modos: prazos na ordem, com nome; sem prazo: lista vazia e `has_shelf_life` falso; prato: `null`.
12. Cozinheiro: `consolidated_cost`, `cost_per_unit` e `incomplete_cost` `null`; rendimento e validade presentes; `health=incomplete` → `403`.
13. Aparelho: a lista traz rendimento e validade, sem R$.
14. Empresa B não vê fichas nem conta incompletos da empresa A.
15. Número de consultas da lista igual com 1 e com 20 fichas.
