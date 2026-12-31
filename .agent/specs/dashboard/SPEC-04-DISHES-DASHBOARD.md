# Dashboard 04 — Pratos (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Dashboard 01](./SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md), [Sales 44](../sales/SPEC-44-DISH-SALES-READ-SALES.md), [Tech-spec 24](../tech-spec/completed/SPEC-24-DISH-FINANCIALS-CONTRACT-TECH-SPEC.md) e [39](../tech-spec/SPEC-39-DISH-HEALTH-TECH-SPEC.md) |
| Bloqueia     | [Dashboard 06](./SPEC-06-FULL-EXAMPLE-DASHBOARD.md) |
| Referência   | [Especificação](../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3; [visão](../../docs/dashboard/VISAO-DE-NEGOCIO.md) decisões 15, 19 e 20; Figma telas 1, 4, 5, 6, 11-1 e 14-1; **decisão B em aberto** ([índice](./README.md)) |

---

## 1. Objetivo

Dizer quais pratos custam caro para o preço que têm e, quando há vendas confiáveis, quais saem mais. Funciona sem vendas, com os valores da ficha de hoje.

## 2. Escopo

**Dentro do escopo:** `GET /dashboard/dishes/chart` e `GET /dashboard/dishes`.
**Fora do escopo:** posição e tamanho das bolinhas (tela); prato inativo.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/router.py` | alterar | As duas rotas |
| `backend/src/modules/dashboard/schemas/dishes.py` | criar | §5 |
| `backend/src/modules/dashboard/services/dishes.py` | criar | §6: função pura `dish_rows` e a leitura |
| `backend/src/modules/dashboard/constants.py` | alterar | `CHART_DISHES_MAX = 300` |
| `backend/tests/modules/dashboard/test_dish_rows.py`, `test_dashboard_dishes_api.py` | criar | §10 |

## 4. Contrato da API

As duas rotas recebem os parâmetros de período (Dashboard 01 §4.2).

**`GET /dashboard/dishes/chart`** → `200 SuccessResponse[DishChartOut]`: os pratos com custo e preço, até 300 (`api-contract` §4.7, resultado com limite fixo). Declarada antes de `/dishes`.

**`GET /dashboard/dishes`** → `200 PaginatedResponse[DishRowOut]`: todos, com a situação dos que ficaram fora do gráfico.

| Parâmetro | Valores |
|-----------|---------|
| `search` | Parte do nome |
| `out_of_chart` | `true` = só os sem CMV % ("Ver quais") |
| `sort` | `-cmv_percent` (padrão), `cmv_percent`, `-cost`, `-sold`, `name` |

Prato sem CMV % fica no fim em toda ordenação, menos `name`.

## 5. Schemas

```python
class DishIssue(StrEnum):
    MISSING_COST = "missing_cost"  # "Ficha sem custo"
    NO_PRICE = "no_price"  # "Sem preço próprio": a resale item sold without a value


class DishRowOut(BaseModel):
    kind: Literal["dish", "resale"]
    id: uuid.UUID  # recipe or stock item: where the row leads to
    name: str
    cost: Decimal | None  # R$ of one, 2 places
    cmv_percent: Decimal | None  # 1 place
    health: Health | None
    sold: Decimal | None  # units, 3 places; None without sales
    estimated: bool  # part of the sales had no recorded cost: today's was used
    issue: DishIssue | None


class DishChartOut(BaseModel):
    source: Literal["sales", "recipes"]  # recipes: today's cost and price, "com os valores das fichas de hoje"
    cycles: int  # of the period; 1 when open
    cycles_with_sales: int  # the ones whose quantities entered
    dishes: list[DishRowOut]
    dishes_total: int  # above len(dishes) only past the limit
    out_of_chart: int
```

## 6. Especificação técnica

### 6.1. De onde vêm os valores

| Situação | `source` | Pratos |
|----------|----------|--------|
| Vendas desligadas, ou nenhuma janela com vendas confiáveis | `recipes` | Ativos, pela ficha de hoje; `sold` nulo; sem itens de revenda |
| Alguma janela confiável | `sales` | Ativos, mais os itens de revenda vendidos |
| `no_count` | `recipes` | Idem à primeira |

As janelas: `sales_window` de cada ciclo do período. Em aberto, `open_sales_window` até o último dia lançado (`get_posted_days`), porque os dias seguintes ainda não venceram; sem lançamento depois da contagem, não há janela.

**Decisão B (em aberto).** A recomendação: somar as quantidades **só dos ciclos com vendas confiáveis** e dizer quantos entraram ("vendas de 1 de 2 ciclos"), como já se faz no CMV %. Sem nenhum, a forma sem vendas. O desenho aprovado (tela 6, vendas incompletas) mostra o tamanho pela quantidade vendida, e isso é mantido.

O que muda nas alternativas, só nesta seção:

- **Tudo ou nada:** um ciclo com problema leva o gráfico inteiro para a ficha de hoje. Troca a condição da tabela para "todas as janelas confiáveis".
- **Somar o que foi lançado:** exige que a Sales 44 devolva também os pratos de janelas com problema, e uma semana lançada duas vezes contaria em dobro.

"Confiável" aqui é ter as quantidades (`dishes` não nulo na Sales 44). Lançamento sem valor em R$ conta.

### 6.2. Custo e preço de um prato vendido

Somando as janelas usadas, com `rest = sold − costed_units`:

| Caso | Custo total | Preço total | `estimated` |
|------|-------------|-------------|-------------|
| `rest` = 0 | `cost_value` | `menu_value` | não |
| `rest` > 0 e a ficha de hoje tem custo completo | `cost_value` + `rest` × custo de hoje | `menu_value` + `rest` × preço de hoje | sim |
| `rest` > 0, ficha de hoje incompleta, algum custo gravado | Só `cost_value` | Só `menu_value` | sim |
| Nada gravado e ficha incompleta | — | — | `issue = missing_cost` |

`cost` = custo total ÷ unidades somadas; `cmv_percent` e `health` = `dish_cmv(custo total, preço total)`. Prato ativo que não vendeu: ficha de hoje e `sold` zero.

### 6.3. Item de revenda

- **Preço:** `revenue ÷ priced_units`, o que foi cobrado em média. Sem nenhuma venda com valor: `no_price`.
- **Custo:** o gravado; para o resto, o custo médio de hoje do insumo, se ele ainda for contado em unidades. Sem custo: `missing_cost`.
- Insumo que trocou de unidade aparece pelo id novo (`get_item_lineage`). O nome é o atual do insumo.

### 6.4. Limite do gráfico

Acima de 300, ficam os mais vendidos e, sem vendas, os de maior CMV %. Ordem da resposta: `cmv_percent` crescente, `name`, `id`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Só pratos ativos, mesmo com vendas | É o que a especificação e o título da tela dizem ("Todos os pratos ativos") |
| D2 | Preço do prato é o do cardápio no dia da venda, não o cobrado | O selo da ficha compara com o cardápio; desconto do caixa não é problema da ficha |
| D3 | Revenda usa o preço cobrado | O sistema não tem preço de cardápio para insumo (Sales 23 D5) |
| D4 | `estimated` por prato | A especificação pede o aviso "estimado" nas vendas antigas |
| D5 | Limite de 300 no gráfico | Nenhuma lista sem teto na API; o desenho foi testado com 80 |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [ ] Sem vendas, os números de cada prato são os da tela da ficha.
- [ ] Com a chave das vendas ligada ou desligada, muda o conteúdo, não a forma da resposta.
- [ ] Casos da §10 verdes (só os arquivos desta spec; a suíte completa roda no fim do lote).

## 10. Casos de teste

`test_dish_rows.py` (puros):

| # | Caso | Esperado |
|---|------|----------|
| 1 | Vendido com custo gravado, dois custos diferentes | Média pela quantidade; não estimado |
| 2 | Metade sem custo gravado | Completa com a ficha de hoje; estimado |
| 3 | Resto sem custo e ficha incompleta | Só o gravado; estimado |
| 4 | Nada gravado e ficha incompleta | `missing_cost` |
| 5 | Ativo que não vendeu | Ficha de hoje, `sold` zero |
| 6 | Revenda com valor, sem valor e sem custo | CMV % pelo preço cobrado; `no_price`; `missing_cost` |
| 7 | 301 pratos | 300 e `dishes_total` 301 |

`test_dashboard_dishes_api.py`:

| # | Caso | Esperado |
|---|------|----------|
| 8 | Vendas desligadas, com lançamentos | `recipes`, `sold` nulo |
| 9 | Ligadas, dois ciclos completos | `sales`, 2 de 2, quantidades somadas |
| 10 | Um dos ciclos com dias faltando | `sales`, 1 de 2, só as quantidades do outro |
| 11 | Nenhum ciclo confiável; mês sem ciclo; sem contagem | `recipes` nos três |
| 12 | Mesma semana lançada duas vezes, sem confirmar | Não conta em dobro: o ciclo fica fora |
| 13 | Em aberto com lançamentos até ontem; e sem nenhum | `sales`; `recipes` |
| 14 | Prato inativo vendido; sub-receita | Fora |
| 15 | Lista: cada `sort`, busca, `out_of_chart=true` | Ordem certa, sem CMV % no fim; só os que faltam |
| 16 | `out_of_chart` do gráfico e o total da lista filtrada | Iguais |
| 17 | Empresa B; papéis | Nada de B; `403` |
| 18 | 5 e 60 pratos | Mesmo número de consultas |
