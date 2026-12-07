# Tech-spec 20 — Contrato de fichas para o painel (CMV unitário do cardápio)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | Tech-spec 02 e 04 (custeio e painel de fichas) e Tech-spec 17 (uso do insumo), na `feat/count-and-label`, que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Dashboard 04 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 13 a 15, 18 a 20 e 37; fatos F4, F5 e F21; Figma P1 `1677:1513` (CMV unitário do cardápio) |

> **Revisão 2 (2026-12-07) — conferência pela ADR-003 (acordo do dashboard, decisões 86, 91 e 99):** nada muda. O número 20 não colide (a `feat/count-and-label` tem a Tech-spec só até a 19), o `recipes` não mudou na CAL e o CMV unitário é da **Ficha atual**, fora do ciclo (decisão 86). A decisão 99 confirma o contador da D1 ("N fichas com custo incompleto", ficha com algum insumo sem custo médio).

> **Revisão 1 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 2 (2026-12-05) — implementação:** (1) o caso 2 compara o lucro com o detalhe (`GET /recipes/{id}`, `financials.profit`), porque a lista não traz o lucro. (2) `Health` não entra no contrato: `MenuDish.health` é um `StrEnum`, e o painel lê o valor. (3) Fora da lista: `.agent/rules/backend-architecture.md` §4 (contrato do `recipes`).

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03); `recipes/public.py` é igual lá e aqui nos pontos que esta spec toca.

---

## 1. Objetivo

O card "CMV unitário do cardápio" lista os pratos de maior CMV% da **ficha de hoje** (decisão 13): prato, custo por porção, preço, lucro líquido unitário e CMV%, com a classificação da ficha (Lucrativo, Equilibrado, Alerta CMV). Essas contas já existem em `recipes/costing.py` e `services/costing.compute_costs`, mas o `public.py` do `recipes` não as expõe. Esta spec abre duas leituras: o **CMV unitário** das fichas finais ativas, e a lista **enxuta das fichas ativas** (para o painel contar "N fichas ativas sem venda no período", decisão 15).

## 2. Escopo

**Dentro do escopo**
- Função pública `get_menu_costs` com as linhas ordenadas por CMV% (§6.1).
- Função pública `get_active_dishes` (§6.2).
- Teste de arquitetura do contrato do `recipes`.

**Fora do escopo**
- Mudar a conta do custo, do CMV%, do lucro ou da classificação (F4 e F5 ficam como estão).
- Cruzar com vendas (CMV unitário "não segue o seletor", decisão 13): só a ficha atual.
- Rota HTTP nova.
- Revenda: não tem ficha nem preço (decisão 19) e fica fora.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/menu_costs.py` | criar | `MenuDish`, `MenuCosts`, `DishRef`, `get_menu_costs`, `get_active_dishes` (§5 e §6) |
| `backend/src/modules/recipes/database/repository.py` | alterar | `active_final_dishes` com categoria (§6.3) |
| `backend/src/modules/recipes/public.py` | alterar | Exportar as quatro entradas novas |
| `backend/tests/test_architecture.py` | alterar | O conjunto do contrato do `recipes` ganha as entradas |
| `backend/tests/modules/recipes/test_menu_costs_public.py` | criar | §10 |
| `backend/src/modules/recipes/README.md` | alterar | Linha de `services/menu_costs.py` |

Conferido no código (2026-12-03):
- `compute_costs(session, ctx, recipe_ids)` calcula os custos na leitura em número fixo de consultas e devolve `RecipeCost.financials` (`FinalDishFinancials` num prato) e `missing_cost` (insumo sem custo médio conta zero, decisão 21).
- `FinalDishFinancials` traz `cost_per_portion`, `menu_price`, `profit` (preço menos o custo consolidado por porção, o "Lucro líquido unitário"), `cmv_percent` (1 casa, custo de insumos por porção sobre o preço) e `health` (`health_of`: abaixo de 28 lucrativo, 28 a 35 equilibrado, acima de 35 alerta).
- `get_summary` já usa `active_final_dish_ids` + `compute_costs` para as médias do painel de fichas: é o mesmo caminho.
- **Toda ficha final tem preço:** a constraint `type_fields_consistent` obriga `menu_price` não nulo (e maior que zero) em `final_dish`. O contador "N fichas sem preço" da decisão 19 nunca seria maior que zero; ver D1.
- `get_recipe_ids_in_category` já está no contrato (qualquer tipo e situação).

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo.

## 5. Schemas

```python
@dataclass(frozen=True, slots=True)
class MenuDish:
    recipe_id: uuid.UUID
    code: str                  # "REC-007"
    name: str
    category_id: uuid.UUID
    category_name: str
    cost_per_portion: Decimal  # ingredients per portion, 2 places
    menu_price: Decimal        # 2 places
    profit: Decimal            # "Lucro líquido unitário": price − consolidated cost per portion, 2 places
    cmv_percent: Decimal       # 1 place
    health: Health             # profitable | balanced | alert
    missing_cost: bool         # some ingredient has no average cost and counted as zero

@dataclass(frozen=True, slots=True)
class MenuCosts:
    total_dishes: int          # active final dishes (of the category, when asked)
    missing_cost_count: int    # of those, how many have missing_cost
    dishes: tuple[MenuDish, ...]  # highest cmv_percent first

@dataclass(frozen=True, slots=True)
class DishRef:
    recipe_id: uuid.UUID
    name: str
    category_id: uuid.UUID
```

## 6. Especificação técnica

### 6.1. `get_menu_costs`

```python
async def get_menu_costs(
    session: AsyncSession, ctx: TenantContext, *, category_id: uuid.UUID | None = None, limit: int | None = None
) -> MenuCosts: ...
```

- Fichas **finais ativas** da empresa (e da categoria, quando dada). Sub-receita e ficha inativa ficam fora.
- Custos por `compute_costs` em lote, como `get_summary`. Ordem: `cmv_percent` decrescente, depois `name` sem acento e sem caixa, depois `recipe_id`.
- `limit` corta só `dishes`; `total_dishes` e `missing_cost_count` contam **todas** as fichas ativas do filtro. `limit` menor que 1 levanta `ValueError`.
- Devolve R$ qualquer que seja o papel: esconder do cozinheiro é de quem exibe (como `get_theoretical_costs`). O `dashboard` só entrega a admin.
- Categoria desconhecida ou de outra empresa: `MenuCosts(0, 0, ())`.

### 6.2. `get_active_dishes`

```python
async def get_active_dishes(
    session: AsyncSession, ctx: TenantContext, *, category_id: uuid.UUID | None = None
) -> list[DishRef]: ...
```

As fichas finais ativas (e da categoria), por `name` sem acento e `recipe_id`. Sem custo: uma consulta. É o que o painel cruza com o ranking de vendas (Sales 22) para contar "fichas ativas sem venda" (decisão 15).

### 6.3. Repositório

`active_final_dishes(session, *, company_id, category_id)` → `(Recipe, RecipeCategory)` das fichas finais ativas, em uma consulta com o join da categoria. `get_menu_costs` e `get_active_dishes` usam a mesma consulta.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O contador "N fichas sem preço" (decisão 19) vira **`missing_cost_count`**, "N fichas com custo incompleto" | Toda ficha final tem preço (constraint do banco), então "sem preço" seria sempre zero. O dado que pode estar errado numa linha do CMV% é o custo (insumo sem custo conta zero e **subestima** o CMV%). **Divergência do acordo, aceita pelo usuário em 2026-12-05** (decisão 53; a Dashboard 04 usa o texto novo) |
| D2 | `profit` é o "Lucro líquido unitário" da ficha (`FinalDishFinancials.profit`) | Decisão 20; é o número que a tela de fichas já mostra |
| D3 | A classificação vem do `health_of` da ficha, sem refazer | Decisões 14 e F4: mesmos rótulos e cores |
| D4 | O contrato devolve valores sem checar papel | O `recipes` já faz assim em `get_theoretical_costs`; o painel é só admin |
| D5 | Sem limite fixo no contrato | O `dashboard` pede 5; o teste e outras telas podem pedir mais |

## 8. Ajustes em outras specs

- Acordo do dashboard, decisão 19: o contador "N fichas sem preço" é revisto por D1 e entra como a decisão 53 do acordo.
- Nenhuma nota de revisão em spec concluída: nenhuma regra de custo muda.

## 9. Critérios de aceite

- [x] `get_menu_costs` lista só fichas finais ativas, do maior CMV% para o menor, com custo, preço, lucro, CMV% e classificação iguais aos de `GET /recipes`.
- [x] `total_dishes` e `missing_cost_count` contam todas as fichas ativas do filtro, mesmo com `limit`.
- [x] Sub-receita e ficha inativa não aparecem.
- [x] `get_active_dishes` devolve as mesmas fichas, sem custo.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/recipes/test_menu_costs_public.py`**

1. Três fichas finais ativas: ordem por CMV% decrescente; empate por nome.
2. Cada linha tem `cost_per_portion`, `menu_price`, `profit`, `cmv_percent` e `health` iguais aos de `GET /recipes` e do detalhe.
3. Fronteiras da classificação: 27,9 lucrativo, 28,0 e 35,0 equilibrado, 35,1 alerta.
4. Ficha inativa e sub-receita não entram.
5. Insumo sem custo: `missing_cost` verdadeiro e `missing_cost_count` conta; o CMV% usa custo zero para ele (decisão 21 de Tech-spec).
6. `limit=2` devolve duas linhas, mas `total_dishes` e `missing_cost_count` seguem os totais.
7. `category_id` filtra; categoria de outra empresa e id inexistente devolvem `MenuCosts(0, 0, ())`.
8. `limit=0` levanta `ValueError`.
9. Sem nenhuma ficha: `total_dishes == 0` e `dishes == ()`.
10. `get_active_dishes` devolve as fichas finais ativas por nome, com a categoria; com `category_id`, só as dela.
11. Empresa B com fichas não aparece em nenhuma das duas leituras.
12. O número de consultas SQL de `get_menu_costs` não cresce com o número de fichas.

**`tests/test_architecture.py`** (alterar)

13. O conjunto do contrato do `recipes` inclui `MenuDish`, `MenuCosts`, `DishRef`, `get_menu_costs` e `get_active_dishes`, e o teste continua sem nenhum model exportado.
