# Dashboard 04 — Vendas e cardápio: `GET /dashboard/sales-menu`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (`load_cycles`, `pick_cycle`, `CycleRef`); Sales 22 (`get_sales_status`, `get_menu_ranking`, `get_sales_period`); Stock-Count 33 (`sales_window_of`); Tech-spec 20 (`get_menu_costs`, `get_active_dishes`); `recipes.public` (`list_recipe_category_options`, `get_recipe_ids_in_category`) |
| Bloqueia     | Dashboard 10 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 13 a 20, 42, 49, 86, 93, 99, 112, 117, 119 e 121; mapa dos campos: "Desempenho de vendas" e "CMV unitário"; frame D1 (`1913:1251`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 1 (2026-12-07) — ciclo fechado e frames (acordo, decisões 82, 86, 93, 99, 112, 117, 119 e 121):** (1) o ranking não segue mais um seletor de período: ele segue o **último ciclo fechado** (decisão 121: só os cards financeiros têm filtro), com a janela de vendas do ciclo, `sales_window_of(cycle.start, cycle.end)` da Stock-Count 33, a mesma regra de dias do CMV (decisão 86). Saem `PeriodOut`, `DASHBOARD_PERIOD_INVALID` e o faturamento (`revenue`), que o frame não mostra: as linhas são **unidades vendidas**. (2) O convite "Consultar vendas" não existe (decisão 93) e o frame mostra a seção mesmo sem selo de comparação; "Desempenho de vendas" continua escondido de quem nunca lançou venda (decisão 42; `uses_sales` fica aqui, não no contexto). (3) O contador do cardápio é "N fichas com custo incompleto" (decisão 99), e o CMV unitário é só "Ficha atual" (decisão 117). (4) A classificação aparece como selo com texto (decisão 119): o backend já devolve `health`. (5) O `SalesCoverage`, que a Dashboard 02 definia, passa a ser desta spec (a 02 não o usa mais). (6) Sem ciclo fechado, a seção mostra só o cardápio (§6).

> **Revisão 2 (2026-12-07) — implementação (B8 do roteiro):** (1) `category` é validada no schema (`all`, `resale` ou uuid; o uuid é devolvido em minúsculas); `cycle` e `period` na query caem no `extra="forbid"` (`422`). (2) **`bottom`** guarda a posição real de cada linha em `rank` (o 5º menos vendido de 8 grupos tem `rank` 8). (3) Os casos 17, 22, 33 e 34 estão cobertos pelas asserções dos casos 4, 13 e 16 (sem campo de faturamento; ficha inativa que vendeu aparece e não conta; venda fora do ciclo mantém `uses_sales`; o agrupamento por código é do contrato do `sales`, já testado lá). (4) **Caso 32:** teto de 60 consultas (o `get_menu_costs` e o `stock_count` fazem consultas por ficha e por ciclo); sem laço por prato do painel. (5) O caso 27 usa dois cortes no mesmo dia operacional em horas diferentes (22:00 e 23:00): dois cortes no mesmo instante quebram `get_cycle_ledger_totals`, que exige instantes crescentes.

---

## 1. Objetivo

A seção "Vendas e cardápio" tem dois cards com tempos diferentes (decisão 13): **"Desempenho de vendas"**, que segue o último ciclo fechado (ranking dos pratos vendidos em unidades, com a cobertura e o filtro por categoria), e **"CMV unitário do cardápio"**, que mostra a **ficha atual** e não segue ciclo. Esta rota entrega os dois e as informações de que o frontend precisa para os estados vazios (decisões 42 e 49).

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/sales-menu` com o filtro de categoria (§4) e os schemas da §5; o ciclo é sempre o último.
- Ranking por prato e por revenda, pela regra de janela (F3), com a contagem "N fichas ativas sem venda".
- As 5 fichas de maior CMV% com custo, preço, lucro e classificação.

**Fora do escopo**
- Calcular custo, CMV% ou classificação (Tech-spec 20), ou agrupar vendas (Sales 22).
- Variação contra o ciclo anterior: esses dois cards **não** têm variação (a decisão 87 vale só para os quatro cards do topo).
- Faturamento e valor das vendas (o frame mostra unidades) e a comparação com o CMV (decisão 82).
- Escolher o ciclo do ranking: não há menu (decisão 121).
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
| `backend/tests/modules/dashboard/test_sales_menu.py` | criar | Casos 1 a 36 (§10) |

Conferido no código (2026-12-03):
- `recipes/public.py` expõe `list_recipe_category_options` (categorias ativas, `RecipeCategoryOptionOut`) e `get_recipe_ids_in_category` (receitas de qualquer tipo e situação; categoria desconhecida ou de outra empresa devolve `[]`).
- Pelas specs de contrato: `get_menu_ranking(window, recipe_ids, include_resale)` devolve só grupos com venda maior que zero; `get_menu_costs(category_id, limit)` devolve as fichas finais ativas por CMV% decrescente, com `total_dishes` e `missing_cost_count` de **todas** as fichas ativas; `get_active_dishes(category_id)` devolve `DishRef`.
- `SalesGap` vem de `sales.public`; o `SalesCoverage` é definido aqui (§5).
- `get_sales_period(window)` devolve `days`, `gaps` e `missing_days`; a cobertura sai deles. `sales_window_of` devolve `None` com dois fechamentos no mesmo dia operacional.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/sales-menu` | `admin` | `200` com `SuccessResponse[SalesMenuOut]` |

Query (sem ciclo: a rota é sempre do último):

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `category` | texto | `all` (padrão), `resale` ou o `id` de uma categoria de ficha (decisão 18). Qualquer outro valor: `422 VALIDATION_ERROR` |

`category` filtra **só o ranking**; o CMV unitário do cardápio não segue ciclo nem filtro (decisão 13). Campo desconhecido na query (como `cycle`): `422 VALIDATION_ERROR`. Categoria inexistente ou de outra empresa devolve ranking vazio (sem erro, como `get_recipe_ids_in_category`). Erros: `403 FORBIDDEN_ROLE` e `422 VALIDATION_ERROR`.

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

class SalesCoverage(BaseModel):
    covered_days: int
    days: int
    gaps: list[str]                   # SalesGap values
    missing_days: list[date]

class PerformanceState(StrEnum):
    READY = "ready"                   # every day covered by whole postings
    PARTIAL = "partial"               # some posting crosses the edge or some day has none, but there are sales to show
    NO_SALES = "no_sales"             # no whole posting in the cycle: "Usa vendas, mas nenhuma no ciclo"
    NO_WINDOW = "no_window"           # two closings on the same operational day: the cycle has no sales day

class SalesPerformance(BaseModel):
    state: PerformanceState
    coverage: SalesCoverage | None    # None with no_window
    counted_postings: int
    left_out_postings: int            # postings that cross an edge of the cycle window (decision 16)
    total_groups: int                 # distinct dishes and resale items with sales (after the filter)
    top: list[RankingRow]             # the 5 most sold
    bottom: list[RankingRow]          # the 5 least sold with sales, least first; empty when total_groups <= 5
    dishes_without_sales: int | None  # "N fichas ativas sem venda no ciclo"; None without full coverage or in "resale"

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
    missing_cost: bool                # an ingredient without a cost counted as zero (the recipe is in the counter)

class MenuCostsBlock(BaseModel):
    total_dishes: int                 # active final dishes
    missing_cost_count: int           # recipes with an ingredient without an average cost: "N fichas com custo incompleto" (decision 99)
    dishes: list[MenuRow]             # the 5 highest CMV%

class SalesMenuOut(BaseModel):
    generated_at: datetime
    cycle: CycleRef | None            # the last closed cycle; None without any
    uses_sales: bool
    category: str                     # the filter applied: "all", "resale" or the id
    category_options: list[CategoryOption]
    performance: SalesPerformance | None   # None when uses_sales is false (decision 42) or there is no closed cycle
    menu_costs: MenuCostsBlock
```


## 6. Especificação técnica

`get_sales_menu(session, ctx, category)` usa `load_cycles` (Dashboard 01) e lê em sequência. O ciclo é `pick_cycle(summaries, None)`, o último.

**Cardápio (sempre).** `get_menu_costs(session, ctx, limit=5)` sem categoria; os campos de `MenuDish` viram `MenuRow` (o `health` vai como texto estável `profitable`, `balanced` ou `alert`; o rótulo e a cor "Lucrativo", "Equilibrado" e "Alerta CMV" são do frontend, decisão 51). Sem fichas ativas, `total_dishes == 0` e `dishes == []`, e o frontend mostra "Nenhuma ficha com preço" (mapa).

**Desempenho (só com `uses_sales` e com ciclo).** `uses_sales` vem de `get_sales_status(...).posted_until is not None`. Quem nunca lançou venda, ou não tem ciclo fechado, recebe `performance = None` e `category_options = []` (o filtro some junto).
1. `window = sales_window_of(cycle.start, cycle.end)` (Stock-Count 33); `None` devolve `performance` com `state = no_window`, `coverage` nulo, `top` e `bottom` vazios e `total_groups = 0`, sem chamar o ranking. Com janela, `sales = get_sales_period(session, ctx, window)` para a cobertura (`days = len(sales.days)`, `covered_days = days − len(sales.missing_days)`, `gaps`, `missing_days`).
2. Filtro de categoria para o ranking:

   | `category` | `recipe_ids` | `include_resale` |
   |------------|--------------|------------------|
   | `all` | `None` | `True` |
   | `resale` | `[]` | `True` |
   | id de categoria | `get_recipe_ids_in_category(id)` | `False` |

   O texto que não é `all`, `resale` nem UUID é erro de validação da query.
3. `ranking = get_menu_ranking(session, ctx, window, recipe_ids=..., include_resale=...)` (a mesma `window` do passo 1).
4. `top` = os 5 primeiros do ranking (`rank` a partir de 1); `bottom` = os 5 últimos com venda, do menos vendido para o mais, e **vazio** quando `total_groups <= 5` (para os dois não repetirem a mesma linha). `total_groups = len(ranking.groups)`.
5. `state`: `no_sales` quando `ranking.counted_postings == 0`; `ready` quando não há lacuna em `sales.gaps` e `left_out_postings == 0`; senão `partial`.
6. `dishes_without_sales` só quando o estado é `ready` e `category != resale`: fichas ativas do filtro (`get_active_dishes(category_id ou todas)`) cujo `recipe_id` **não** aparece entre os grupos `recipe` do ranking (decisão 15; com cobertura integral). Nos outros casos, `None`.
7. `category_options = list_recipe_category_options(...)` (categorias ativas, por nome); "Todas" e "Revenda" são do frontend.

Empate no ranking segue a ordem do contrato (quantidade, nome sem acento, id), então `rank` é estável. A quantidade não tem unidade comum (porção e unidade de revenda), e o frontend não soma linhas. Sem `commit`, sem escrita, tudo por `ctx.company_id`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `top` e `bottom` com 5 linhas cada, no backend | O design mostra "Mais vendidos" (decisão 15) e o "Menos vendidos" não tem frame (P9); devolver os dois evita voltar à rota. O corte em 5 é o do CMV unitário (decisão 19); **ponto a validar** com o frame |
| D2 | `no_sales` quando não há lançamento inteiro na janela do ciclo | "Usa vendas, mas nenhuma no ciclo": o card fica e diz o motivo |
| D3 | `dishes_without_sales` só com cobertura integral | Decisão 15 ("com cobertura integral"); com lacuna, "sem venda" seria mentira, o dia pode estar sem lançamento |
| D4 | `missing_cost_count` conta fichas com custo incompleto | Decisão 99: o contador conta fichas, não insumos; toda ficha final tem preço (Tech-spec 20 D1), então "sem preço" não existe |
| D5 | O filtro de categoria só vale para o ranking | Decisão 13: o CMV unitário é a ficha atual, sem filtro; decisão 18 põe o filtro no card de desempenho |
| D8 | O ranking segue o último ciclo, sem menu | Decisão 121 e frame D1: o filtro de ciclo existe só nos cards financeiros e nas maiores compras; o ranking mostra "ciclo 23/11 a 29/11" do último |
| D9 | A janela de vendas é a do contrato da contagem, não `[start_at, end_at)` | Decisão 86: o ranking e o CMV da CAL leem os mesmos dias (do dia seguinte ao corte inicial até o dia do corte final); um corte no meio do dia deixa o dia do corte inteiro no ciclo (P1) |
| D6 | Sem variação nesses dois cards | A decisão 41 trata dos cards do topo; o ranking compara pratos, e o CMV unitário é "hoje" |
| D7 | `category_options` vem das categorias **ativas** | `list_recipe_category_options` é o que a tela de fichas usa; ficha de categoria inativa continua no ranking de "Todas" e fica fora das opções |

## 8. Ajustes em outras specs

- Acordo: a decisão 53 foi fechada na 99; "menos vendidos" fica pronto no backend (P9 do acordo).
- **Dashboard 02:** o `SalesCoverage` não é mais definido lá.
- **Dashboard 10:** lê `cycle`, `performance.state` (incl. `no_window`) e `missing_cost_count`.
- Nenhuma nota de revisão em spec concluída.

## 9. Critérios de aceite

- [x] O ranking soma só lançamentos inteiros na janela de vendas do último ciclo, avisa a cobertura parcial e conta os que cruzam a borda.
- [x] "N fichas ativas sem venda no ciclo" só aparece com cobertura integral e fora de "Revenda".
- [x] O filtro por categoria recorta o ranking como a tela pede (`all`, `resale`, categoria).
- [x] O CMV unitário lista as 5 fichas de maior CMV% com custo, preço, lucro e classificação iguais aos de `GET /recipes`, e não muda com o ciclo nem com o filtro.
- [x] Quem nunca lançou venda, ou não tem ciclo fechado, recebe `performance` nulo e o cardápio normalmente.
- [x] Dois fechamentos no mesmo dia operacional dão `no_window`, sem erro.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_sales_menu.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Nunca lançou venda: `uses_sales == false`, `performance` nulo, `category_options` vazio; `menu_costs` preenchido.
3. Depois de estornar o único lançamento: volta a `uses_sales == false`.
4. Dois lançamentos inteiros na janela do ciclo com o mesmo prato: uma linha com as quantidades somadas e `rank == 1`.
5. `top` tem no máximo 5 linhas, ordenadas por quantidade, nome e id; `rank` começa em 1.
6. `bottom` traz os 5 menos vendidos, o menos vendido primeiro; com 5 grupos ou menos, `bottom == []`.
7. Produto ignorado no pareamento não aparece; revenda aparece com `kind == "resale_item"`.
8. Produto com quantidade zero não aparece; `total_groups` conta só os que têm venda.
9. `category=resale`: só revenda; `dishes_without_sales` é `None`.
10. `category=<id>`: só as fichas da categoria, sem revenda.
11. `category=all`: fichas e revenda juntas.
12. `category=<id de outra empresa>` e `category=<uuid inexistente>`: ranking vazio, sem erro; `category=abc`: `422 VALIDATION_ERROR`.
13. Cobertura integral da janela do ciclo: `state == ready`, `dishes_without_sales` conta as fichas ativas sem venda.
14. Lançamento que cruza a borda da janela: `state == partial`, `left_out_postings == 1`, `dishes_without_sales` nulo.
15. Dia sem lançamento: `state == partial`, `coverage.missing_days` lista o dia.
16. Nenhum lançamento inteiro na janela: `state == no_sales`, `top == []`, `total_groups == 0`.
17. Lançamento sem valor (produto sem preço): a linha continua no ranking pela quantidade; o corpo não traz faturamento.
18. `menu_costs.dishes` tem até 5 fichas por CMV% decrescente, com `cost_per_portion`, `menu_price`, `profit`, `cmv_percent` e `health` iguais aos de `GET /recipes`.
19. `menu_costs.total_dishes` e `missing_cost_count` contam **todas** as fichas ativas, mesmo com 5 linhas.
20. Ficha inativa e sub-receita não entram no cardápio nem na contagem de "sem venda".
21. O cardápio não muda quando o ciclo ou a categoria mudam.
22. Ficha ativa vendida aparece no ranking e não conta em `dishes_without_sales`; ficha inativa vendida aparece no ranking e não entra na contagem.
23. Sem nenhuma ficha: `total_dishes == 0`, `dishes == []`.
24. `category_options` traz só categorias ativas, por nome.
25. Sem ciclo fechado: `cycle` nulo, `performance` nulo, `category_options` vazio e `menu_costs` preenchido.
26. A janela é a de `sales_window_of`: lançamento do dia seguinte ao corte inicial entra; o do dia do corte inicial, não; o do dia do corte final entra, mesmo com o corte às 10:00.
27. Dois fechamentos no mesmo dia operacional (ciclo sem dia de venda): `state == no_window`, `coverage` nulo, `top == []` e nenhuma chamada ao ranking.
28. Com dois ciclos fechados, o ranking é do mais novo, e `cycle.execution_id` é o do fechamento final dele.
29. `cycle` ou `period` na query: `422 VALIDATION_ERROR`.
30. `missing_cost_count` conta fichas com algum insumo sem custo, não insumos: uma ficha com dois insumos sem custo conta 1.
31. Empresa B com vendas e fichas não aparece em nenhuma lista nem contagem.
32. Número de consultas limitado (ciclos, status, ranking, vendas do período, categorias, custos, ativas), sem laço por prato.
33. `uses_sales` verdadeiro com lançamento de qualquer data, mesmo fora do ciclo.
34. Dois nomes do mesmo código no arquivo viram um grupo (regra do contrato).
35. O `health` sai como `profitable`, `balanced` ou `alert` nas fronteiras 27,9, 28,0, 35,0 e 35,1.
36. Nenhuma escrita acontece na rota.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | Corte no meio do dia: o dia do corte final entra inteiro nas vendas do ciclo (regra do CMV da CAL), mesmo o fechamento sendo às 10:00. A decisão 11 fala em `(corte anterior, corte]` por instante, e as vendas são por dia | **Seguir o dia**, como o CMV da CAL: o ranking e o CMV leem o mesmo conjunto de dias (decisão 86). O texto do card diz "ciclo 23/11 a 29/11" |
| P2 | A seção "Desempenho de vendas" aparece com o ciclo sem janela (`no_window`)? | **Sim**, com o aviso "Sem dia de venda neste ciclo"; é raro e some no ciclo seguinte |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
