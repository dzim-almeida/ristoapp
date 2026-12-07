# Sales 22 — Contrato de vendas para o painel

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 20 (`get_sales_period`, janela por lançamento inteiro), na `feat/count-and-label`, já na `feat/dashboard` (decisão 76); [Stock-Count 33](../../stock-count/completed/SPEC-33-DASHBOARD-CYCLES-CONTRACT-STOCK-COUNT.md) (`sales_window_of`, a janela de vendas do ciclo) |
| Bloqueia     | Dashboard 01 e 04 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 13, 15 a 18, 28, 37, 42, 82, 86 e 93, e as decisões 8 (vendas atrasadas escondidas), 11 (janela do ciclo) e 13 (sem teórico) de 2026-12-07; fatos F3 e F19; Figma P1 `1677:1513` e P2 `1702:1293` |

> **Revisão 4 (2026-12-07) — ajuste pela ADR-003 (acordo do dashboard, decisões 82, 86 e 93):** o número fica (a CAL de 06/12 tem a Sales só até a 21; decisão 91). O módulo `sales` não mudou na CAL. O que muda: (1) **sai o CMV Teórico em R$**: `get_sales_totals` e `SalesTotal` saem do contrato e do código (§6.3 riscada, casos 19 a 25 saem, D7 riscada), porque a comparação com o teórico fica suspensa enquanto `SALES_COMPARISON_ENABLED` estiver desligada (decisão 82); nenhum consumidor sobra (P1). (2) **O ranking segue a janela do ciclo** (decisões 11 e 86): o `dashboard` monta a `SalesWindow` do ciclo com `sales_window_of(cycle.start, cycle.end)` da Stock-Count 33, a mesma regra de dias que o CMV da CAL usa; o contrato de `get_menu_ranking` não muda. Ciclo sem janela (dois fechamentos no mesmo dia operacional) não chama o ranking. (3) **Sai o "Consultar vendas"** (decisão 93): esta spec não tinha a tela, mas a decisão 43 saiu das referências; "já lançou venda" (`posted_until`) continua decidindo se "Desempenho de vendas" aparece (decisão 42). (4) "Vendas atrasadas" (`overdue`) fica no contrato, sem leitor enquanto a comparação estiver desligada (decisão 8 de 2026-12-07). Caso novo 26.

> **Revisão 1 (2026-12-04) — decisões 60 e 61 do acordo do dashboard:** o campo `SalesPeriod.expected_value` deu lugar à leitura `get_sales_totals` (§6.3), que lê várias janelas de uma vez e traz o Teórico parcial.

> **Revisão 2 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 3 (2026-12-05) — implementação:** (1) a validação da janela virou `check_window` em `services/expected.py`, usada por `get_sales_period`, `get_menu_ranking` e `get_sales_totals`; o ranking usa o mesmo `_read`. (2) O caso 7 não monta produto de quantidade zero: o banco o recusa (`quantity_positive`); o teste confere que só há grupos acima de zero. (3) O nome do grupo de ficha usa a cópia `recipe_name` do produto (ou o nome do arquivo, sem ela); o de revenda, o nome do produto. (4) Fora da lista: `.agent/rules/backend-architecture.md` §4 (contrato do `sales`).

> **Revisão 5 (2026-12-07) — implementação (B3 do roteiro):** `get_sales_totals`, `SalesTotal` e `test_sales_totals.py` (casos 19 a 25) saíram do código, do `public.py` e do teste de arquitetura; `check_window` e `repository.lines_of_postings` ficam (usados por `get_sales_period` e `get_expected_consumption`). O caso 26 entrou em `test_sales_ranking.py` com a janela que `sales_window_of` (Stock-Count 33) dá para cortes numa segunda às 10:00. O critério "ranking lido com a janela de um ciclo" está cumprido por ele. P1 (a).

> Os arquivos abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03), onde o `sales/public.py` já expõe `get_expected_consumption` e `get_sales_period`.

---

## 1. Objetivo

O painel precisa de três respostas do módulo de vendas que o `public.py` ainda não dá: se o restaurante **já lançou venda** (decisão 42: define se os blocos de venda aparecem), se as vendas estão **atrasadas** pelo ritmo configurado (decisão 28) e o **ranking dos pratos** vendidos num período, agrupado pela ficha ou pelo insumo de revenda pareado (decisões 15 a 18). A regra de janela é a de sempre: um lançamento só conta quando o período inteiro dele cabe no período do painel (F3).

## 2. Escopo

**Dentro do escopo**
- Reexportar `get_status` como `get_sales_status` (e o schema `SalesStatusOut`): dele saem "já lançou venda" e "vendas atrasadas" (D1).
- Função nova `get_menu_ranking` e os tipos dela (§5 e §6).
- ~~Função nova `get_sales_totals`: o **CMV Teórico em R$**, o faturamento e a cobertura de uma ou várias janelas (D7).~~ Saiu na Revisão 4 (decisão 82).
- Atualizar o teste de arquitetura do contrato do `sales`.

**Fora do escopo**
- Esperado por dia: já existe em `get_sales_period`, que não muda.
- O CMV Teórico em R$ e o faturamento por janela: suspensos com a comparação com vendas (decisão 82; Revisão 4).
- A janela do ciclo: vem da Stock-Count 33 (`sales_window_of`).
- Qualquer mudança em lançar, conferir, estornar ou parear vendas.
- Categoria da ficha: o `sales` não a conhece; o painel passa os ids das fichas da categoria (D3).
- Rota HTTP nova.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/services/ranking.py` | criar | `MenuGroup`, `MenuRanking`, `get_menu_ranking` (§6) |
| `backend/src/modules/sales/database/repository.py` | alterar | `products_of_postings` (§6.2) |
| `backend/src/modules/sales/services/expected.py` | alterar | Saem `SalesTotal` e `get_sales_totals` (de 05/12); `check_window` fica (Revisão 3, item 1) |
| `backend/src/modules/sales/public.py` | alterar | Exportar `get_sales_status`, `SalesStatusOut`, `Rhythm`, `MenuKind`, `MenuGroup`, `MenuRanking`, `get_menu_ranking`; saem `SalesTotal` e `get_sales_totals` |
| `backend/tests/test_architecture.py` | alterar | `SALES_PUBLIC_API` ganha as novas entradas |
| `backend/tests/modules/sales/test_sales_ranking.py` | criar | §10 |
| `backend/tests/modules/sales/test_sales_totals.py` | remover | Casos 19 a 25, de 05/12 (Revisão 4) |
| `backend/tests/modules/sales/test_sales_ranking.py` | alterar | Caso 26 (§10) |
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

### 6.3. ~~`get_sales_totals`~~ (saiu na Revisão 4)

> O texto abaixo descreve a versão de 05/12 e fica como registro. Não implementar.

```python
@dataclass(frozen=True, slots=True)
class SalesTotal:
    expected_value: Decimal | None   # R$, 2 places, of the postings whole inside the window; None without any
    revenue: Decimal | None          # 2 places; None with a gap or a posting without values
    covered_days: int                # days some whole posting covers
    days: int
    gaps: tuple[SalesGap, ...]
    missing_days: tuple[date, ...]

async def get_sales_totals(
    session: AsyncSession, ctx: TenantContext, windows: Sequence[SalesWindow]
) -> dict[SalesWindow, SalesTotal]: ...
```

- Cada janela é julgada sozinha com o mesmo `_read` de `get_sales_period` (lançamento inteiro dentro dela, F3), com as mesmas lacunas.
- `expected_value` é a soma de `total_value` das linhas (`SalePostingLine`) dos lançamentos inteiros, ao custo médio do momento do lançamento (F2). Lançamentos sobrepostos somam, como a receita. **Vem mesmo com lacuna**: é o Teórico parcial da decisão 60; quem precisa do total olha `gaps`.
- `revenue` segue a regra de `get_sales_period`: `None` com qualquer lacuna.
- Duas consultas para todas as janelas, como em `get_expected_consumption`: `postings_in_window` (do menor início ao maior fim) e `lines_of_postings` (de todos os lançamentos inteiros, sem filtro de insumo). Sem janela, `{}` sem consulta.
- Janela fora de ordem ou maior que `SALES_PERIOD_MAX_DAYS` levanta `ValueError`.
- `get_sales_period` e o `stock_count`, que o lê, não mudam.

### 6.4. Quem lê o quê (resumo para o painel)

| Pergunta do painel | Leitura | Regra |
|--------------------|---------|-------|
| Já lançou venda? | `get_sales_status(...).posted_until is not None` | Lançamento válido (confirmado, não estornado), qualquer data (decisão 42) |
| Vendas atrasadas? | `get_sales_status(...).overdue` e `posted_until` | Pelo ritmo (decisão 28): "lançadas até DD/MM". **Escondida** enquanto `SALES_COMPARISON_ENABLED` estiver desligada (decisão 8 de 2026-12-07) |
| ~~Teórico, faturamento e cobertura de um período ou de cada intervalo entre contagens~~ | — | Suspenso (decisão 82; Revisão 4) |
| Ranking e `N fichas sem venda` | `get_menu_ranking(session, ctx, sales_window_of(cycle.start, cycle.end), ...)` | Janela do ciclo (decisões 11 e 86; Stock-Count 33). O painel conta fichas ativas menos os `recipe` com venda |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Já lançou venda" sai de `posted_until is not None`, sem função própria | O resultado é exatamente "existe lançamento confirmado e não estornado": é a decisão 42 e evita uma segunda consulta e um segundo contrato |
| D2 | O ranking só conta lançamentos inteiros na janela e informa os que ficaram fora | Mesma regra de F3 e do CMV; o card mostra "cobertura parcial" (decisão 16) |
| D3 | A categoria da ficha chega como lista de ids, pronta | O `sales` não importa `recipes`; o `dashboard` lê as fichas da categoria em `recipes` e passa a lista |
| D4 | O nome do grupo é o da cópia mais recente | A ficha pode ter sido renomeada; o ranking mostra o nome que o restaurante vê no último lançamento |
| D5 | Produto sem valor (`revenue` `None`) faz o grupo ter `revenue` `None` | Não fingir faturamento; o painel mostra o ranking por quantidade |
| D6 | Sem limite de linhas no contrato | O cardápio tem poucas centenas de pratos; o painel corta o top N |
| ~~D7~~ | ~~`get_sales_totals` é uma leitura própria, com várias janelas~~ (saiu na Revisão 4: o Teórico está suspenso) | O painel mostra o Teórico também parcial (decisão 60) e por intervalo entre contagens (decisão 61); o total só existe por janela quando as vendas são semanais. Uma leitura por janela seria até 8 idas ao banco; pôr o campo no `SalesPeriod` mudaria um contrato que o `stock_count` já lê |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão: nenhuma regra de vendas muda.
- Acordo do dashboard, decisão 42: a definição de "já lançou venda" fica resolvida por D1.

## 9. Critérios de aceite

- [x] `get_menu_ranking` soma só lançamentos inteiros na janela e conta os que cruzam a borda em `left_out_postings`.
- [x] Produto ignorado no pareamento não aparece; revenda aparece com `kind="resale_item"`.
- [x] Os grupos saem por quantidade decrescente e só com venda maior que zero.
- [x] O filtro por categoria (`recipe_ids`) e por revenda (`include_resale`) recorta o ranking como a tela pede.
- [x] `get_sales_status` é lido pelo contrato e dá "nunca lançou venda" com `posted_until is None`, inclusive depois de estornar o único lançamento.
- [x] ~~`get_sales_totals` devolve o Teórico~~ (Revisão 4): `get_sales_totals` e `SalesTotal` não existem mais no código nem no contrato.
- [x] O ranking lido com a janela de `sales_window_of` de um ciclo conta só os lançamentos inteiros entre o dia seguinte ao corte inicial e o dia do corte final.
- [x] Nada de outra empresa entra.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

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

**~~`tests/modules/sales/test_sales_totals.py`~~** (sai na Revisão 4; os casos 19 a 25 ficam como registro)

19. Uma janela com dois lançamentos inteiros: `expected_value` é a soma de `total_value` das linhas dos dois, e `gaps` vazio.
20. Lançamento semanal inteiro na janela: `expected_value` tem o R$ mesmo sem nenhum dia de um dia só.
21. Janela com lacuna (dia sem lançamento): `expected_value` soma o lançado, `revenue` é `None`, `covered_days < days` e `missing_days` lista os dias; lançamento que cruza a borda fica fora da soma.
22. Janela sem lançamento inteiro: `expected_value` é `None` e `covered_days == 0`.
23. Lançamento estornado e de outra empresa não somam; lançamentos sobrepostos somam.
24. Oito janelas em uma chamada: cada uma com o seu resultado, em duas consultas; lista vazia devolve `{}` sem consulta.
25. Janela fora de ordem ou de 367 dias levanta `ValueError`.

**`tests/test_architecture.py`** (alterar)

18. `SALES_PUBLIC_API` inclui `get_sales_status`, `SalesStatusOut`, `Rhythm`, `MenuKind`, `MenuGroup`, `MenuRanking` e `get_menu_ranking`, **sem** `SalesTotal` e `get_sales_totals` (Revisão 4), e o teste continua sem nenhum model exportado.

**`tests/modules/sales/test_sales_ranking.py`** (Revisão 4)

26. Janela de terça a segunda (a que `sales_window_of` dá para cortes numa segunda às 10:00 e na segunda seguinte às 10:00; Stock-Count 33, caso 13), montada no teste como `SalesWindow`: um lançamento semanal de terça a segunda entra; um de segunda a domingo, que começa antes da janela, fica fora e conta em `left_out_postings`.

## 11. Perguntas em aberto

| # | Pergunta | Opções | Recomendação |
|---|----------|--------|--------------|
| P1 | A decisão 100 do acordo diz que "ficam ... o contrato de vendas" no código de 05/12; a decisão 82 suspende o Teórico, e `get_sales_totals` só servia a ele | (a) tirar `get_sales_totals` e `SalesTotal` (esta revisão); (b) manter no contrato, sem leitor, até a comparação voltar | **(a)**: sem consumidor, o código só envelhece; a CAL guarda a volta da comparação na chave `SALES_COMPARISON_ENABLED` e no `get_sales_period`, que ficam. Quando a comparação voltar, o Teórico por ciclo ganha spec própria |
