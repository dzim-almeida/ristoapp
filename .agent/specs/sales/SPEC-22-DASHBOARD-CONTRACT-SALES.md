# Sales 22 — Contrato de vendas para o painel

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 20 (`get_sales_period`, janela por lançamento inteiro), concluída na `feat/count-and-label`, que entra na `develop` (acordo do dashboard, decisão 38) |
| Bloqueia     | Dashboard 01, 02, 04 e 06 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 13, 15 a 18, 28, 37, 42 e 43; fatos F3 e F19; Figma P1 `1677:1513` e P2 `1702:1293` |

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03), onde o `sales/public.py` já expõe `get_expected_consumption` e `get_sales_period`.

---

## 1. Objetivo

O painel precisa de três respostas do módulo de vendas que o `public.py` ainda não dá: se o restaurante **já lançou venda** (decisão 42: define se os blocos de venda aparecem), se as vendas estão **atrasadas** pelo ritmo configurado (decisão 28) e o **ranking dos pratos** vendidos num período, agrupado pela ficha ou pelo insumo de revenda pareado (decisões 15 a 18). A regra de janela é a de sempre: um lançamento só conta quando o período inteiro dele cabe no período do painel (F3).

## 2. Escopo

**Dentro do escopo**
- Reexportar `get_status` como `get_sales_status` (e o schema `SalesStatusOut`): dele saem "já lançou venda" e "vendas atrasadas" (D1).
- Função nova `get_menu_ranking` e os tipos dela (§5 e §6).
- Campo novo `expected_value` em `SalesPeriod`: o **CMV Teórico em R$ da janela inteira** (D7). Hoje o R$ só existe por dia, e só nos dias de lançamento de um dia (`SalesDay.items`).
- Atualizar o teste de arquitetura do contrato do `sales`.

**Fora do escopo**
- Faturamento, cobertura e esperado por dia: já existem em `get_sales_period`.
- Qualquer mudança em lançar, conferir, estornar ou parear vendas.
- Categoria da ficha: o `sales` não a conhece; o painel passa os ids das fichas da categoria (D3).
- Rota HTTP nova.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/services/ranking.py` | criar | `MenuGroup`, `MenuRanking`, `get_menu_ranking` (§6) |
| `backend/src/modules/sales/database/repository.py` | alterar | `products_of_postings` (§6.2) |
| `backend/src/modules/sales/services/expected.py` | alterar | `SalesPeriod.expected_value` e o cálculo dele em `get_sales_period` (§6.3) |
| `backend/src/modules/sales/public.py` | alterar | Exportar `get_sales_status`, `SalesStatusOut`, `Rhythm`, `MenuKind`, `MenuGroup`, `MenuRanking`, `get_menu_ranking` |
| `backend/tests/test_architecture.py` | alterar | `SALES_PUBLIC_API` ganha as novas entradas |
| `backend/tests/modules/sales/test_sales_ranking.py` | criar | §10 |
| `backend/tests/modules/sales/test_sales_period.py` | alterar | Casos 19 a 23 (§10) |
| `backend/src/modules/sales/README.md` | alterar | Linha de `services/ranking.py` |

Conferido no código (2026-12-03):
- `services/status.py` tem `get_status(session, ctx: TenantContext) -> SalesStatusOut` com `posted_until` (maior `period_end` dos lançamentos **confirmados**, sem os estornados), `rhythm`, `days_behind` e `overdue` (regra estrita: semanal com 9 dias não atrasa e com 10 atrasa). `posted_until is None` quando nunca houve lançamento válido (decisão 42).
- `SalePostingProduct` guarda `target_kind` (`recipe`, `resale_item`, `ignore`), `recipe_id`, `item_id`, `quantity`, `revenue` (pode ser `None`), `product_name` e as cópias `recipe_name` e `recipe_code` da hora do lançamento. `LinkTarget.IGNORE` não tem destino.
- `repository.postings_in_window(start, end)` lista os lançamentos **confirmados** cujo período toca a janela, e `services/expected._read` separa os inteiros dos que cruzam a borda. `products_of` só lê os produtos de um lançamento por vez.
- `SALES_PERIOD_MAX_DAYS = 366`; `get_sales_period` levanta `ValueError` para janela fora de ordem ou maior que isso.
- `SALES_PUBLIC_API` em `tests/test_architecture.py` fixa o contrato.

## 4. Contrato da API

Nenhuma rota. Contrato público do módulo.

## 5. Schemas

```python
class MenuKind(StrEnum):
    RECIPE = "recipe"
    RESALE = "resale_item"

@dataclass(frozen=True, slots=True)
class MenuGroup:
    kind: MenuKind
    target_id: uuid.UUID        # recipe_id or item_id
    name: str                   # the name copied by the most recent posting that sold it
    quantity: Decimal           # portions or units sold, 3 places, above zero
    revenue: Decimal | None     # 2 places; None when any posting that sold it has no value

@dataclass(frozen=True, slots=True)
class MenuRanking:
    window: SalesWindow
    counted_postings: int       # postings whole inside the window
    left_out_postings: int      # postings that touch the window and cross an edge (F3)
    groups: tuple[MenuGroup, ...]   # quantity desc, then name, then target_id
```

`get_sales_status` e `SalesStatusOut` são os que já existem (§3).

## 6. Especificação técnica

### 6.1. `get_menu_ranking`

```python
async def get_menu_ranking(
    session: AsyncSession,
    ctx: TenantContext,
    window: SalesWindow,
    *,
    recipe_ids: Collection[uuid.UUID] | None = None,
    include_resale: bool = True,
) -> MenuRanking: ...
```

- Janela fora de ordem ou maior que `SALES_PERIOD_MAX_DAYS` levanta `ValueError` (como `get_sales_period`).
- Conta **só lançamentos confirmados cujo período inteiro está na janela** (F3). Os que tocam a janela e cruzam uma borda ficam fora e entram em `left_out_postings`; lançamentos que se sobrepõem somam (como em `get_expected_consumption`).
- Entram os produtos com destino `recipe` e `resale_item`; `ignore` fica fora (decisão 17). Os produtos agrupam por `recipe_id` (kind `recipe`) ou `item_id` (kind `resale_item`); dois nomes do mesmo código no arquivo viram um grupo só.
- Filtro de categoria (decisão 18): `recipe_ids` limita os grupos de ficha às fichas dadas (`None` = todas as fichas); `include_resale=False` tira a revenda. "Revenda" na tela é `recipe_ids=[]` com `include_resale=True`; "Todas" é `None` com `True`.
- Só grupos com `quantity > 0` (decisão 15). Quantidade e faturamento são a soma dos produtos dos lançamentos contados.
- O nome do grupo é o da cópia mais recente (`confirmed_at` do lançamento) que o vendeu.
- Duas consultas: `postings_in_window` e `products_of_postings` (uma para todos os lançamentos contados).

### 6.2. Repositório

`products_of_postings(session, *, company_id, posting_ids)` → `SalePostingProduct` de todos os lançamentos dados, com `target_kind != 'ignore'`, ordenados por `posting_id`, `position`. Lista vazia devolve `[]` sem consulta.

### 6.3. `SalesPeriod.expected_value`

```python
@dataclass(frozen=True, slots=True)
class SalesPeriod:
    ...
    revenue: Decimal | None
    expected_value: Decimal | None = None  # R$, 2 places; None with a gap
```

- Soma de `total_value` das linhas (`SalePostingLine`) dos lançamentos **inteiros** na janela, ao custo médio do momento do lançamento (F2). Lançamentos sobrepostos somam (como a receita).
- `None` quando há qualquer lacuna (`gaps` não vazio): a mesma regra de `revenue`. Janela sem lançamento algum tem lacuna (`MISSING_DAYS`), então também é `None`.
- Uma consulta a mais, com `lines_of_postings` sem filtro de insumo, dos lançamentos inteiros (a que já existe para os dias de um dia só passa a ler todos os lançamentos inteiros e reparte entre o dia e o total; no máximo uma leitura de linhas por chamada).
- O campo entra com valor padrão `None`, então `stock_count` (que só lê `days`, `gaps` e `revenue`) segue igual.

### 6.4. Quem lê o quê (resumo para o painel)

| Pergunta do painel | Leitura | Regra |
|--------------------|---------|-------|
| Já lançou venda? | `get_sales_status(...).posted_until is not None` | Lançamento válido (confirmado, não estornado), qualquer data (decisão 42) |
| Vendas atrasadas? | `get_sales_status(...).overdue` e `posted_until` | Pelo ritmo (decisão 28): "lançadas até DD/MM" |
| Faturamento e cobertura do período | `get_sales_period(...)` (já existe) | `revenue` `None` com lacuna |
| Ranking e `N fichas sem venda` | `get_menu_ranking(...)` | O painel conta fichas ativas menos os `recipe` com venda |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Já lançou venda" sai de `posted_until is not None`, sem função própria | O resultado é exatamente "existe lançamento confirmado e não estornado": é a decisão 42 e evita uma segunda consulta e um segundo contrato |
| D2 | O ranking só conta lançamentos inteiros na janela e informa os que ficaram fora | Mesma regra de F3 e do CMV; o card mostra "cobertura parcial" (decisão 16) |
| D3 | A categoria da ficha chega como lista de ids, pronta | O `sales` não importa `recipes`; o `dashboard` lê as fichas da categoria em `recipes` e passa a lista |
| D4 | O nome do grupo é o da cópia mais recente | A ficha pode ter sido renomeada; o ranking mostra o nome que o restaurante vê no último lançamento |
| D5 | Produto sem valor (`revenue` `None`) faz o grupo ter `revenue` `None` | Não fingir faturamento; o painel mostra o ranking por quantidade |
| D6 | Sem limite de linhas no contrato | O cardápio tem poucas centenas de pratos; o painel corta o top N |
| D7 | `SalesPeriod` ganha `expected_value` (CMV Teórico em R$ da janela) | O painel mostra o CMV Teórico e a diferença entre CMVs (decisões 5 e 7) também quando as vendas são lançadas por semana, e só o total da janela tem R$ nesse caso; o R$ por dia só existe em lançamento de um dia (`single_day`). Campo opcional, sem quebrar quem já lê o `SalesPeriod` |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão: nenhuma regra de vendas muda.
- Acordo do dashboard, decisão 42: a definição de "já lançou venda" fica resolvida por D1.

## 9. Critérios de aceite

- [ ] `get_menu_ranking` soma só lançamentos inteiros na janela e conta os que cruzam a borda em `left_out_postings`.
- [ ] Produto ignorado no pareamento não aparece; revenda aparece com `kind="resale_item"`.
- [ ] Os grupos saem por quantidade decrescente e só com venda maior que zero.
- [ ] O filtro por categoria (`recipe_ids`) e por revenda (`include_resale`) recorta o ranking como a tela pede.
- [ ] `get_sales_status` é lido pelo contrato e dá "nunca lançou venda" com `posted_until is None`, inclusive depois de estornar o único lançamento.
- [ ] Nada de outra empresa entra.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/sales/test_sales_ranking.py`**

1. Dois lançamentos inteiros na janela com o mesmo prato: uma linha com as quantidades somadas.
2. Lançamento que cruza a borda esquerda ou direita fica fora, e `left_out_postings` é 1.
3. Lançamento estornado não conta (nem em `counted_postings`).
4. Produto com destino `ignore` não entra; produto de ficha e produto de revenda entram com os `kind` certos.
5. Dois produtos de arquivo (códigos diferentes) pareados à mesma ficha viram um grupo.
6. Ordem: quantidade decrescente, empate por nome sem acento e depois por `target_id`.
7. Produto com quantidade zero não aparece.
8. `recipe_ids` com duas fichas deixa só elas (e a revenda, se `include_resale`); `recipe_ids=[]` com `include_resale=True` deixa só a revenda; `include_resale=False` tira a revenda.
9. Faturamento do grupo soma os produtos; com um produto sem valor, `revenue` é `None`.
10. O nome do grupo é o do lançamento confirmado mais recente.
11. Janela fora de ordem e janela de 367 dias levantam `ValueError`.
12. Sem lançamento nenhum: `groups == ()`, `counted_postings == 0`.
13. Lançamentos sobrepostos somam, sem erro.
14. Empresa B com lançamentos não aparece no ranking da empresa A.
15. Duas consultas SQL, independentemente do número de produtos (contagem de statements).
16. `get_sales_status`: sem lançamento, `posted_until` é `None`; com um lançamento confirmado, é o `period_end`; depois de estornar o único, volta a `None`.
17. `overdue` segue a regra do ritmo (semanal: 9 dias não atrasa, 10 atrasa), lida pelo contrato.

**`tests/modules/sales/test_sales_period.py`** (alterar)

19. Uma janela com dois lançamentos inteiros: `expected_value` é a soma de `total_value` das linhas dos dois.
20. Lançamento semanal inteiro na janela: `expected_value` tem o R$ mesmo sem `single_day` em nenhum dia.
21. Janela com lacuna (dia sem lançamento ou lançamento que cruza a borda): `expected_value` é `None`, como `revenue`.
22. Lançamento estornado não soma; lançamento de outra empresa não soma.
23. Lançamentos sobrepostos somam o R$; sem lançamento, `None`; o `stock_count` segue recebendo `days`, `gaps` e `revenue` sem mudança (regressão da Stock-Count 23).

**`tests/test_architecture.py`** (alterar)

18. `SALES_PUBLIC_API` inclui `get_sales_status`, `SalesStatusOut`, `Rhythm`, `MenuKind`, `MenuGroup`, `MenuRanking` e `get_menu_ranking`, e o teste continua sem nenhum model exportado.
