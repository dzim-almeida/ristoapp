# Tech-spec 18 — Ficha técnica sem nível de estoque para o cozinheiro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | — (Tech-spec 15 concluída) |
| Bloqueia     | Tech-spec 19 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 122 e 137, fato F36 |

---

## 1. Objetivo

A ficha técnica deixa de **enviar** o nível de estoque de cada ingrediente ao cozinheiro, no app e no aparelho (decisão 137). O campo some da resposta: não vai vazio nem nulo (decisão 122).

## 2. Escopo

**Dentro do escopo**
- `GET /recipes/recipes/{recipe_id}` e `GET /operational/recipes/recipes/{recipe_id}`: schema próprio para o cozinheiro.

**Fora do escopo**
- Tela e o link "Ver insumo no estoque": Tech-spec 19.
- Leituras do estoque, dos lotes e das movimentações do cozinheiro: Inventory 33. Leituras da OP: Production 20.
- Custo e R$ da ficha, já nulos para o cozinheiro (decisão 31 do `tech-spec`): não mudam (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/schemas/recipes.py` | alterar | Três schemas do cozinheiro; os de hoje passam a herdar deles (§5) |
| `backend/src/modules/recipes/services/recipes.py` | alterar | `get_recipe_out` escolhe o schema pelo papel (§6.1) |
| `backend/src/modules/recipes/routers/recipes.py` | alterar | `response_model` do `GET /recipes/{recipe_id}` (§6.2) |
| `backend/src/modules/operational/routers/reading.py` | alterar | `response_model` do `GET /recipes/recipes/{recipe_id}` (§6.2) |
| `backend/src/modules/recipes/public.py` | alterar | Reexporta `RecipeCookOut` |
| `backend/tests/test_architecture.py` | alterar | `RecipeCookOut` na lista do `recipes` |
| `backend/tests/modules/recipes/test_recipes_cook_detail.py` | criar | Casos 01 a 05 |
| `backend/tests/modules/operational/test_operational_device_read.py` | alterar | Caso 06 |
| `.agent/rules/backend-architecture.md` | alterar | `RecipeCookOut` no contrato do `recipes` |

Conferido no código (2026-12-01):
- `RecipeLineItemOut.stock_level` (`schemas/recipes.py:315`) é o **único** campo de estoque das respostas de ficha. `RecipeListOut`, `RecipeItemRefOut` e `RecipeByItemOut` não trazem saldo nem nível.
- O papel do aparelho já é `cook` (`DeviceReadCtx`), e `get_recipe_out` já decide por `ctx.role`.
- Criar, editar e mudar o status usam `RecipeWriterContext` (admin e estoquista): a resposta deles continua com o nível.
- Nenhum teste de `recipes` ou `operational` cita `stock_level`. `test_recipes_tenant_reads` compara aparelho e cozinheiro e continua valendo.
- **Biblioteca conferida** com teste descartável: `SuccessResponse[RecipeOut | RecipeCookOut]` devolve cada instância pelo próprio schema, com e sem o envelope tipado, e o campo não aparece para o cozinheiro.

## 4. Contrato da API

| Rota | Papel | Mudança |
|------|-------|---------|
| `GET /api/v1/recipes/recipes/{recipe_id}` | `cook` | `items[].inventory_item` **sem** `stock_level` |
| `GET /api/v1/operational/recipes/recipes/{recipe_id}` | dispositivo | Igual |
| As mesmas, `POST`, `PATCH` e `PATCH .../status` | `admin`, `stockist` | Sem mudança |

**O que o frontend ajusta (Tech-spec 19):** `stock_level` opcional em `recipeLineSchema` (`recipe.schema.ts:22`) e o selo do `RecipeCompositionRow.vue` só quando o campo vier. `itemOptionSchema` não muda (é de quem edita). **Até a Tech-spec 19, a ficha aberta pelo cozinheiro falha no zod**; as duas vão no mesmo PR.

## 5. Schemas

```python
class RecipeLineItemCookOut(BaseModel):
    """An ingredient as the cook sees it: no stock information (count decision 137)."""

    id: uuid.UUID
    name: str
    kind: ItemKind
    unit: Unit
    is_active: bool
    sub_recipe_id: uuid.UUID | None


class RecipeLineItemOut(RecipeLineItemCookOut):
    stock_level: StockLevel


class RecipeLineCookOut(BaseModel):      # today's RecipeLineOut
    inventory_item: RecipeLineItemCookOut
    ...


class RecipeLineOut(RecipeLineCookOut):
    inventory_item: RecipeLineItemOut


class RecipeCookOut(BaseModel):          # today's RecipeOut
    items: list[RecipeLineCookOut]
    ...


class RecipeOut(RecipeCookOut):
    items: list[RecipeLineOut]
```

Os demais campos ficam como estão, na classe do cozinheiro.

## 6. Especificação técnica

### 6.1. `services/recipes.py`

`get_recipe_out(session, ctx, recipe_id) -> RecipeOut | RecipeCookOut`. O mesmo corpo de hoje; `shows_values` continua decidindo os R$, e a escolha das classes usa o mesmo papel (`ctx.role == CompanyRole.COOK`). As consultas não mudam.

### 6.2. Routers

`response_model=SuccessResponse[RecipeOut | RecipeCookOut]` nas duas leituras. As escritas continuam com `SuccessResponse[RecipeOut]`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Classe própria em vez de campo opcional | A 122 manda não enviar o campo; um opcional nulo continuaria no contrato e poderia voltar a vazar por engano |
| D2 | `cost` e `financials` continuam nulos para o cozinheiro | A 137 trata só do nível; o valor já não é enviado e mudar isso quebraria as telas sem ganho |
| D3 | A classe do admin herda da do cozinheiro | Campo novo na ficha nasce visível nos dois; campo de estoque só entra na classe de baixo |

## 8. Ajustes em outras specs

- Tech-spec 03 (§4.5) e Tech-spec 15: nota de revisão "o cozinheiro não recebe `stock_level`".

## 9. Critérios de aceite

- [x] Cozinheiro e aparelho não recebem a **chave** `stock_level` em nenhum nível do JSON da ficha.
- [x] Admin e estoquista recebem como hoje, na leitura e depois de criar, editar e mudar o status.
- [x] `test_architecture` verde e suíte completa do backend (`TEST_DB=local uv run pytest`) verde.
- [x] `python .agent/tools/check_harness.py` sem achados.

## 10. Casos de teste

**`test_recipes_cook_detail.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET` da ficha pelo cozinheiro, com insumo bruto e semi-preparado | 200; a chave `stock_level` não existe em nenhum ponto do JSON; os outros campos da linha existem |
| 02 | O mesmo por admin e por estoquista | `stock_level` presente em cada linha |
| 03 | `POST`, `PATCH` e `PATCH /status` pelo estoquista | Resposta com `stock_level` |
| 04 | `get_recipe_out` com `TenantContext` de papel `cook` | Instância de `RecipeCookOut` que não é `RecipeOut` |
| 05 | Cozinheiro da empresa B lê a ficha da empresa A | `404 RECIPE_NOT_FOUND` |

**`test_operational_device_read.py`**

| # | Caso | Esperado |
|---|------|----------|
| 06 | `GET /operational/recipes/recipes/{id}` com o cookie do aparelho | Igual ao do cozinheiro no app; sem `stock_level` |
