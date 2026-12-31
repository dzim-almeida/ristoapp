# Tech-spec 28 — Pratos já cadastrados com mais de 1 porção (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) |
| Dependências | [Tech-spec 26](./SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) (`split_line`) |
| Bloqueia     | Aviso na ficha do prato |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 7, 20 e 35; [Figma](../../../docs/tech-spec/figma/LINKS.md) Ficha do prato 08 e 09 |

> **Revisão 1 (2026-12-30) — correção de fato (escrita da Tech-spec 30):** o §2 diz que o formulário ainda cria pratos com mais de 1 porção. Não cria: ele não mostra porções no prato (`RecipeDataSection.vue`). Só a API aceita esse valor. O escopo não muda.

> **Revisão 2 (2026-12-30) — implementação:** sem desvio de contrato. No `keep`, o fator e a `gross_base` gravados ficam como estão, sem recalcular. Os insumos do erro de quantidade zerada saem como "A, B e C".

> **Revisão 4 (2026-12-31), Sales 24:** o consumo esperado das vendas divide por `portions`, e o rendimento antigo do prato saiu da conta. A conversão continua gravando 1 prato.

> **Revisão 3 (2026-12-30), [Tech-spec 32](./SPEC-32-RECIPE-HISTORY-TECH-SPEC.md):** as duas respostas gravam uma entrada `single_dish` no histórico da ficha, com porções, valores, rendimento e insumos que mudaram. A prévia e a recusa não gravam. A nota da §7 sobre os textos vale até a Sales 24 ([Tech-spec 37](./SPEC-37-FRONT-FORM-TECH-SPEC.md) §6.7).

---

## 1. Objetivo

Transformar em ficha de **1 prato** um prato gravado com mais de 1 porção: dividindo tudo por N, ou só corrigindo o número quando as quantidades já são de 1 prato. Antes de gravar, mostrar como fica.

## 2. Escopo

**Dentro do escopo**
- Prévia e aplicação das duas respostas do aviso.
- Somar "Outros valores" aos gastos adicionais, se a pessoa quiser.

**Fora do escopo**
- Conversão em lote ou automática.
- Recalcular o consumo esperado de vendas já lançadas (decisão 7).
- Impedir novos pratos com mais de 1 porção pelo formulário. O acordo não trata disso; quem fizer verá o aviso.
- A tela.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/services/single_dish.py` | criar | §6 |
| `src/modules/recipes/schemas/recipes.py` | alterar | §5 |
| `src/modules/recipes/errors.py` | alterar | Três códigos (§4) |
| `src/modules/recipes/routers/recipes.py` | alterar | Duas rotas |
| `src/modules/recipes/README.md` | alterar | Linha de `services/` |
| `tests/modules/recipes/test_recipes_single_dish.py` | criar | §10 |

## 4. Contrato da API

Admin e estoquista. O mesmo corpo nas duas rotas:

| Rota | Sucesso |
|------|---------|
| `POST /api/v1/recipes/recipes/{recipe_id}/single-dish/preview` | `200`, `SuccessResponse[SingleDishPreviewOut]`; não grava |
| `POST /api/v1/recipes/recipes/{recipe_id}/single-dish` | `200`, `SuccessResponse[RecipeOut]`, a ficha já alterada |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `RECIPE_NOT_FOUND` | `404` | Não existe ou é de outra empresa | (existente) |
| `RECIPE_NOT_FINAL_DISH` | `422` | É uma produção | Só a ficha de um prato pode ser dividida. |
| `RECIPE_PORTIONS_CHANGED` | `409` | `portions` do corpo difere do gravado, ou a ficha já é de 1 prato | Esta ficha mudou. Abra de novo para ver como está. |
| `SINGLE_DISH_QUANTITY_ZERO` | `422` | Uma quantidade ficaria zerada | A quantidade de {insumos} fica zerada depois de dividir. Ajuste a ficha antes. |

## 5. Schemas

```python
class SingleDishMode(StrEnum):
    DIVIDE = "divide"  # quantities are of N dishes
    KEEP = "keep"  # quantities are already of 1 dish


class SingleDishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: SingleDishMode
    portions: Annotated[int, Field(ge=2, le=9999)]  # what the person saw on the screen
    merge_other_fees: StrictBool = False


class SingleDishLineOut(BaseModel):
    name: str
    unit_before: Unit
    gross_before: Decimal
    unit_after: Unit
    gross_after: Decimal


class SingleDishValuesOut(BaseModel):
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal
    cost_per_dish: Decimal  # consolidated cost per portion


class SingleDishPreviewOut(BaseModel):
    portions: int
    items: list[SingleDishLineOut]  # by position
    before: SingleDishValuesOut
    after: SingleDishValuesOut
```

## 6. Especificação técnica

`single_dish.py`, com um cálculo só para as duas rotas:

```python
async def preview_single_dish(...) -> SingleDishPreviewOut: ...
async def apply_single_dish(...) -> RecipeOut: ...
```

**Cálculo**

| Campo | `divide` | `keep` |
|-------|----------|--------|
| Bruta e líquida de cada linha | `split_line` com N (Tech-spec 26 §6.4) | iguais |
| Fator e `gross_base` | Recalculados pelas funções do módulo | iguais |
| Mão de obra e gastos adicionais | ÷ N, 2 casas | iguais |
| Outros valores | ÷ N, 2 casas | iguais |
| Preço no cardápio e markup | iguais | iguais |
| `portions` | 1 | 1 |
| Rendimento | 1 `un` (`yield_base` 1) | 1 `un` (`yield_base` 1) |

Com `merge_other_fees`, soma primeiro (gastos adicionais mais outros valores), divide uma vez e grava outros valores zerados.

O rendimento vai para 1 `un` porque o consumo esperado das vendas divide por `yield_base` (`sales/services/planning.py`). Um prato anterior à Tech-spec 13 pode ter rendimento de 4: dividir as quantidades e manter o 4 deixaria o consumo 4 vezes menor.

**Custos:** `compute_costs` para o antes; `cost_lines` e `final_dish_financials` para o depois.

**Aplicação:** `_get_locked` (as mesmas travas da edição), confere `portions`, altera as linhas no lugar (mantém id e posição) e a ficha, `commit` e log `recipes_recipe_single_dish` com `mode`, `portions` e `merged_fees`. Não usa `validate_lines`: insumo inativado depois do cadastro não impede a correção.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Conta no servidor, com prévia, em vez de a tela montar um `PATCH` | Arredondamento, troca de unidade e custo iguais aos da importação, e a mesma conta na prévia e na gravação |
| D2 | `portions` no corpo | Um segundo clique ou outra aba não divide duas vezes |
| D3 | O custo de 1 prato pode mudar centavos no `divide` | Cada linha é arredondada em separado. A prévia mostra o valor de verdade |
| D4 | No `keep`, o custo de cada prato sobe N vezes | É o efeito correto: hoje ele aparece dividido por engano. A prévia permite mostrar isso |

**Para a spec da tela:** o frame 08 diz "o consumo esperado sai N vezes maior". Isso só é verdade quando o rendimento gravado é 1. Com outro rendimento, o texto precisa ser outro, e o aviso atual de rendimento antigo (Tech-spec 14, "o valor antigo é só registro") está errado para as vendas.

## 8. Ajustes em outras specs

[Tech-spec 13](./SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md): nota de revisão. O rendimento antigo do prato não muda o custo, mas divide o consumo esperado das vendas.

## 9. Critérios de aceite

- [x] A aplicação grava exatamente o que a prévia mostrou.
- [x] Depois do `divide`, o consumo esperado de 1 venda é o de 1 prato, com rendimento antigo 1 ou 4.
- [x] A segunda aplicação seguida recebe `409` e não altera nada.
- [x] Somar "Outros valores" não muda o custo total além do arredondamento.
- [x] Suíte completa do backend verde.

## 10. Casos de teste

**`test_recipes_single_dish.py`**

1. `divide` de 4 porções: linhas, mão de obra e gastos divididos; preço e markup iguais; `portions` 1.
2. A prévia não grava; a aplicação devolve os mesmos números.
3. 0,05 kg por 8 vira 6,25 g, com `gross_base` 6,25.
4. `keep`: quantidades e custos iguais, `portions` 1, custo por prato multiplicado por N.
5. `merge_other_fees` nos dois modos: outros valores zerados e gastos somados antes de dividir.
6. Rendimento antigo de 4 un: vira 1 un nos dois modos; o consumo esperado de 1 venda depois do `divide` é o de 1 prato.
7. Quantidade que zera: `422` com o nome do insumo, nada gravado.
8. Produção: `RECIPE_NOT_FINAL_DISH`.
9. `portions` diferente do gravado e ficha já de 1 prato: `409`.
10. Duas aplicações ao mesmo tempo, com commits reais: uma divide, a outra recebe `409`.
11. Prato com insumo inativo: divide normalmente. Prato inativo também.
12. Ficha da empresa B: `404`. Cozinheiro: `403`.
13. `portions` 1, `mode` desconhecido e campo extra: `422 VALIDATION_ERROR`.
