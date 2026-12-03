# Dashboard 04 — Vendas e cardápio: `GET /dashboard/sales-menu`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (período e `uses_sales`); Sales 22 (`get_sales_status`, `get_menu_ranking`, `get_sales_period`); Tech-spec 20 (`get_menu_costs`, `get_active_dishes`); `recipes.public` (`list_recipe_category_options`, `get_recipe_ids_in_category`) |
| Bloqueia     | Dashboard 10 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 13 a 20, 42, 43 e 49; mapa dos campos: "Desempenho de vendas" e "CMV unitário"; Figma P1 `1677:1513`, P2 `1702:1293`, P2-A `1702:1951`, E1 `1712:1317` |

---

## 1. Objetivo

A seção "Vendas e cardápio" tem dois cards com tempos diferentes (decisão 13): **"Desempenho de vendas"**, que segue o seletor de período (ranking dos pratos vendidos, com a cobertura e o filtro por categoria), e **"CMV unitário do cardápio"**, que mostra a **ficha de hoje** e não segue o seletor. Esta rota entrega os dois e as informações de que o frontend precisa para os estados vazios (decisões 42 e 49).

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/sales-menu` com período e filtro de categoria (§4) e os schemas da §5.
- Ranking por prato e por revenda, pela regra de janela (F3), com a contagem "N fichas ativas sem venda".
- As 5 fichas de maior CMV% com custo, preço, lucro e classificação.

**Fora do escopo**
- Calcular custo, CMV% ou classificação (Tech-spec 20), ou agrupar vendas (Sales 22).
- Variação contra o período anterior: esses dois cards **não** têm variação (decisão 41 vale só para os quatro cards do topo).
- Mostrar ou esconder blocos (decisão 42): o backend devolve `uses_sales`; o frontend desenha.
- Tela de destino dos atalhos (Fichas técnicas e Vendas): já existem.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/sales_menu.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/sales_menu.py` | criar | `get_sales_menu` (§6) |
| `backend/src/modules/dashboard/routers/sales_menu.py` | criar | `GET /dashboard/sales-menu` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_sales_menu.py` | criar | Casos 1 a 32 (§10) |

Conferido no código (2026-12-03):
- `recipes/public.py` expõe `list_recipe_category_options` (categorias ativas, `RecipeCategoryOptionOut`) e `get_recipe_ids_in_category` (receitas de qualquer tipo e situação; categoria desconhecida ou de outra empresa devolve `[]`).
- Pelas specs de contrato: `get_menu_ranking(window, recipe_ids, include_resale)` devolve só grupos com venda maior que zero; `get_menu_costs(category_id, limit)` devolve as fichas finais ativas por CMV% decrescente, com `total_dishes` e `missing_cost_count` de **todas** as fichas ativas; `get_active_dishes(category_id)` devolve `DishRef`.
- O `SalesCoverage` (em `schemas/common.py`) e o conjunto de lacunas (`SalesGap`) vêm da Dashboard 02 §5.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/sales-menu` | `admin` | `200` com `SuccessResponse[SalesMenuOut]` |

Query: a do período (Dashboard 01 §4) mais:

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `category` | texto | `all` (padrão), `resale` ou o `id` de uma categoria de ficha (decisão 18). Qualquer outro valor: `422 VALIDATION_ERROR` |

`category` filtra **só o ranking**; o CMV unitário do cardápio não segue o seletor nem o filtro (decisão 13). Categoria inexistente ou de outra empresa devolve ranking vazio (sem erro, como `get_recipe_ids_in_category`). Erros: `403 FORBIDDEN_ROLE`, `422 DASHBOARD_PERIOD_INVALID`.

## 5. Schemas

```python
class CategoryOption(BaseModel):
    id: uuid.UUID
    name: str

class RankingRow(BaseModel):
    rank: int                         # 1 = most sold
    kind: Literal["recipe", "resale_item"]
    target_id: uuid.UUID              # recipe_id or item_id
    name: str
    quantity: Decimal                 # portions or units, 3 places
    revenue: Decimal | None           # 2 places; None when a posting that sold it has no value

class PerformanceState(StrEnum):
    READY = "ready"                   # every day covered by whole postings
    PARTIAL = "partial"               # some posting crosses the edge or some day has none, but there are sales to show
    NO_SALES = "no_sales"             # no whole posting in the period: "Usa vendas, mas nenhuma no período" (P2-A)

class SalesPerformance(BaseModel):
    state: PerformanceState
    revenue: Decimal | None           # sales_period.revenue: only with full coverage and values
    coverage: SalesCoverage
    counted_postings: int
    left_out_postings: int            # postings that cross an edge of the period (decision 16)
    total_groups: int                 # distinct dishes and resale items with sales (after the filter)
    top: list[RankingRow]             # the 5 most sold
    bottom: list[RankingRow]          # the 5 least sold with sales, least first; empty when total_groups <= 5
    dishes_without_sales: int | None  # "N fichas ativas sem venda no período"; None without full coverage or in "resale"

class MenuRow(BaseModel):
    recipe_id: uuid.UUID
    code: str
    name: str
    category_name: str
    cost_per_portion: Decimal
    menu_price: Decimal
    profit: Decimal                   # "Lucro líquido unitário"
    cmv_percent: Decimal              # 1 place
    health: Literal["profitable", "balanced", "alert"]
    missing_cost: bool                # an ingredient without a cost counted as zero

class MenuCostsBlock(BaseModel):
    total_dishes: int                 # active final dishes
    missing_cost_count: int           # of them, with incomplete cost (Tech-spec 20 D1)
    dishes: list[MenuRow]             # the 5 highest CMV%

class SalesMenuOut(BaseModel):
    generated_at: datetime
    period: PeriodOut
    uses_sales: bool
    category: str                     # the filter applied: "all", "resale" or the id
    category_options: list[CategoryOption]
    performance: SalesPerformance | None   # None when uses_sales is false (decision 42)
    menu_costs: MenuCostsBlock
```

`SalesCoverage` é o schema da Dashboard 02 (`covered_days`, `days`, `gaps`, `missing_days`).

## 6. Especificação técnica

`get_sales_menu(session, ctx, query, category)` usa `load_period` (Dashboard 01) e lê em sequência.

**Cardápio (sempre).** `get_menu_costs(session, ctx, limit=5)` sem categoria; os campos de `MenuDish` viram `MenuRow` (o `health` vai como texto estável `profitable`, `balanced` ou `alert`; o rótulo e a cor "Lucrativo", "Equilibrado" e "Alerta CMV" são do frontend, decisão 51). Sem fichas ativas, `total_dishes == 0` e `dishes == []`, e o frontend mostra "Nenhuma ficha com preço" (mapa).

**Desempenho (só com `uses_sales`).** `uses_sales` vem de `get_sales_status(...).posted_until is not None` (Dashboard 01 §6.3). Quem nunca lançou venda recebe `performance = None` e `category_options = []` (o filtro some junto).
1. `sales = get_sales_period(session, ctx, SalesWindow(period.start, period.end))` para a cobertura, o faturamento e as lacunas.
2. Filtro de categoria para o ranking:

   | `category` | `recipe_ids` | `include_resale` |
   |------------|--------------|------------------|
   | `all` | `None` | `True` |
   | `resale` | `[]` | `True` |
   | id de categoria | `get_recipe_ids_in_category(id)` | `False` |

   O texto que não é `all`, `resale` nem UUID é erro de validação da query.
3. `ranking = get_menu_ranking(session, ctx, window, recipe_ids=..., include_resale=...)`.
4. `top` = os 5 primeiros do ranking (`rank` a partir de 1); `bottom` = os 5 últimos com venda, do menos vendido para o mais, e **vazio** quando `total_groups <= 5` (para os dois não repetirem a mesma linha). `total_groups = len(ranking.groups)`.
5. `state`: `no_sales` quando `ranking.counted_postings == 0`; `ready` quando não há lacuna em `sales.gaps` e `left_out_postings == 0`; senão `partial`.
6. `dishes_without_sales` só quando o estado é `ready` e `category != resale`: fichas ativas do filtro (`get_active_dishes(category_id ou todas)`) cujo `recipe_id` **não** aparece entre os grupos `recipe` do ranking (decisão 15; com cobertura integral). Nos outros casos, `None`.
7. `category_options = list_recipe_category_options(...)` (categorias ativas, por nome); "Todas" e "Revenda" são do frontend.

Empate no ranking segue a ordem do contrato (quantidade, nome sem acento, id), então `rank` é estável. A quantidade não tem unidade comum (porção e unidade de revenda), e o frontend não soma linhas. Sem `commit`, sem escrita, tudo por `ctx.company_id`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `top` e `bottom` com 5 linhas cada, no backend | O design mostra "Mais vendidos" (decisão 15) e o "Menos vendidos" não tem frame (P9); devolver os dois evita voltar à rota. O corte em 5 é o do CMV unitário (decisão 19); **ponto a validar** com o frame |
| D2 | `no_sales` quando não há lançamento inteiro no período | É o estado P2-A ("Usa vendas, mas nenhuma no período"): o card fica e diz o motivo |
| D3 | `dishes_without_sales` só com cobertura integral | Decisão 15 ("com cobertura integral"); com lacuna, "sem venda" seria mentira, o dia pode estar sem lançamento |
| D4 | `missing_cost_count` no lugar de "fichas sem preço" | Toda ficha final tem preço (Tech-spec 20 D1); o contador do desenho (decisão 19) vira "N fichas com custo incompleto" (decisão 53 do acordo). **Divergência registrada** |
| D5 | O filtro de categoria só vale para o ranking | Decisão 13: o CMV unitário é a ficha de hoje, sem filtro; decisão 18 põe o filtro no card de desempenho |
| D6 | Sem variação nesses dois cards | A decisão 41 trata dos cards do topo; o ranking compara pratos, e o CMV unitário é "hoje" |
| D7 | `category_options` vem das categorias **ativas** | `list_recipe_category_options` é o que a tela de fichas usa; ficha de categoria inativa continua no ranking de "Todas" e fica fora das opções |

## 8. Ajustes em outras specs

- Acordo: decisão 53 (CMV unitário com "N fichas com custo incompleto") e a nota de que "menos vendidos" fica pronto no backend (P9).
- Nenhuma nota de revisão em spec concluída.

## 9. Critérios de aceite

- [ ] O ranking soma só lançamentos inteiros no período, avisa a cobertura parcial e conta os que cruzam a borda.
- [ ] "N fichas ativas sem venda" só aparece com cobertura integral e fora de "Revenda".
- [ ] O filtro por categoria recorta o ranking como a tela pede (`all`, `resale`, categoria).
- [ ] O CMV unitário lista as 5 fichas de maior CMV% com custo, preço, lucro e classificação iguais aos de `GET /recipes`, e não muda com o período nem com o filtro.
- [ ] Quem nunca lançou venda recebe `performance` nulo e o cardápio normalmente.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_sales_menu.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Nunca lançou venda: `uses_sales == false`, `performance` nulo, `category_options` vazio; `menu_costs` preenchido.
3. Depois de estornar o único lançamento: volta a `uses_sales == false`.
4. Dois lançamentos inteiros no período com o mesmo prato: uma linha com as quantidades somadas e `rank == 1`.
5. `top` tem no máximo 5 linhas, ordenadas por quantidade, nome e id; `rank` começa em 1.
6. `bottom` traz os 5 menos vendidos, o menos vendido primeiro; com 5 grupos ou menos, `bottom == []`.
7. Produto ignorado no pareamento não aparece; revenda aparece com `kind == "resale_item"`.
8. Produto com quantidade zero não aparece; `total_groups` conta só os que têm venda.
9. `category=resale`: só revenda; `dishes_without_sales` é `None`.
10. `category=<id>`: só as fichas da categoria, sem revenda.
11. `category=all`: fichas e revenda juntas.
12. `category=<id de outra empresa>` e `category=<uuid inexistente>`: ranking vazio, sem erro; `category=abc`: `422 VALIDATION_ERROR`.
13. Cobertura integral: `state == ready`, `revenue` preenchido, `dishes_without_sales` conta as fichas ativas sem venda.
14. Lançamento que cruza a borda: `state == partial`, `left_out_postings == 1`, `dishes_without_sales` nulo, `revenue` nulo.
15. Dia sem lançamento: `state == partial`, `coverage.missing_days` lista o dia.
16. Nenhum lançamento inteiro no período: `state == no_sales`, `top == []`, `total_groups == 0`.
17. Linha com valor ausente: `revenue` da linha é `None`; as outras linhas mantêm o valor.
18. `menu_costs.dishes` tem até 5 fichas por CMV% decrescente, com `cost_per_portion`, `menu_price`, `profit`, `cmv_percent` e `health` iguais aos de `GET /recipes`.
19. `menu_costs.total_dishes` e `missing_cost_count` contam **todas** as fichas ativas, mesmo com 5 linhas.
20. Ficha inativa e sub-receita não entram no cardápio nem na contagem de "sem venda".
21. O cardápio não muda quando o período ou a categoria mudam.
22. Ficha ativa vendida aparece no ranking e não conta em `dishes_without_sales`; ficha inativa vendida aparece no ranking e não entra na contagem.
23. Sem nenhuma ficha: `total_dishes == 0`, `dishes == []`.
24. `category_options` traz só categorias ativas, por nome.
25. Período `custom` inválido: `422 DASHBOARD_PERIOD_INVALID`.
26. Período parcial: o ranking usa a janela cortada em hoje.
27. Empresa B com vendas e fichas não aparece em nenhuma lista nem contagem.
28. Número de consultas limitado (status, vendas, ranking, categorias, custos, ativas), sem laço por prato.
29. `uses_sales` verdadeiro com lançamento de qualquer data, mesmo fora do período.
30. Dois nomes do mesmo código no arquivo viram um grupo (regra do contrato).
31. O `health` sai como `profitable`, `balanced` ou `alert` nas fronteiras 27,9, 28,0, 35,0 e 35,1.
32. Nenhuma escrita acontece na rota.
