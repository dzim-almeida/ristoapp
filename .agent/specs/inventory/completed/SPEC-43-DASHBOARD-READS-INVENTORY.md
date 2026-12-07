# Inventory 43 — Leituras de hoje para o painel e filtros novos de Estoque e Lotes

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-05) |
| Camada       | Backend (FastAPI) |
| Dependências | A `feat/count-and-label` na `develop` (acordo, decisão 38). Código lido na ponta `6c705a1` dela: Inventory 03, 17, 27 e 36 |
| Bloqueia     | Dashboard 03, Dashboard 06, Inventory 47 (frontend dos filtros) |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 10 a 12, 28, 34, 37, 44, 45 e 50; fatos F14 e F22; Figma P1 `1677:1513` (estoque, riscos de vencimento) em [`LINKS.md`](../../../docs/dashboard/figma/LINKS.md) |

> **Revisão 4 (2026-12-07) — renumeração (acordo do dashboard, decisões 91 e 101):** era a Inventory 37; o número 37 é da Inventory 37 da `feat/count-and-label` (`CYCLE-DATES-READS`). O conteúdo não muda: as três leituras são da posição de **hoje** e não dependem do ciclo. Referências atualizadas: Inventory 41 → 47, Production 23 → 25; a Inventory 38 (posição numa data) saiu do plano (decisão 81), porque o estoque no fim do ciclo é o `closing_value` do contrato de ciclo (Stock-Count 33).

> **Revisão 1 (2026-12-05) — decisão 76 do acordo do dashboard:** a espera pela `feat/count-and-label` na `develop` deixou de valer. A `feat/dashboard` recebeu a `feat/count-and-label` (merges `fb44024` e `a162bcc`) e a série é implementada sobre ela: o código a conferir é o da `feat/dashboard`, não mais o de `origin/feat/count-and-label`.

> **Revisão 2 (2026-12-05) — decisão 77 do acordo do dashboard (F12 da `feat/count-and-label`):** insumo sem mínimo (`min_stock = 0`) nunca está abaixo do mínimo, mesmo zerado (`valuation.is_below_minimum`; o filtro `below_minimum` da lista já pede `min_stock > 0`). Por isso: (1) `StockLevelFilter` ganha também `BELOW_MINIMUM_OUT_OF_STOCK = "below_minimum_out_of_stock"` (sem estoque **e** `min_stock > 0`), e `BELOW_MINIMUM_WITH_BALANCE` também exige `min_stock > 0`; (2) `LevelCounts.out_of_stock` conta só os zerados com mínimo, e a invariante passa a ser: `out_of_stock` = total de `GET /items?stock_level=below_minimum_out_of_stock`, `below_minimum_with_balance` = total de `?stock_level=below_minimum_with_balance`, e os dois somam o `below_minimum` do resumo; o filtro `out_of_stock` da lista não muda (continua o nível "Sem estoque", com ou sem mínimo); (3) o caso 10 ganha um insumo zerado com mínimo 0, que não entra em nenhum contador; os casos 13 e 23 usam `below_minimum_out_of_stock` no lugar de `out_of_stock`; caso novo 24b: `stock_level=below_minimum_out_of_stock` não traz o zerado com mínimo 0, e `stock_level=out_of_stock` traz. O `below_minimum_out_of_stock` é aceito para o cozinheiro, como o `below_minimum_with_balance` (D6).

> **Revisão 3 (2026-12-05) — implementação:** (1) "hoje" do filtro "2 a 3 dias" sai do mesmo `now` passado a `lot_status_filter` (`now.astimezone(ZoneInfo(timezone)).date()`), não de um segundo `datetime.now`: o contador e a lista usam um só relógio, e o teste congela `lots.now_utc`. (2) O último desempate da rosca (por `category_id`) existe, mas não tem teste: o nome normalizado da categoria é único por empresa, então dois nomes iguais não se constroem (caso 3). (3) O caso 6 cobre só o saldo zero: o livro recusa saldo negativo (`balance_after_not_negative`). (4) Fora da lista: `.agent/rules/backend-architecture.md` §4 (contrato do `inventory`), documentação do contrato.

> **Numeração:** os arquivos citados abaixo foram conferidos em `origin/feat/count-and-label` (2026-12-03). A renumeração da decisão 91 já foi aplicada (Revisão 4).

---

## 1. Objetivo

O painel mostra três números de **hoje** que o `inventory` ainda não entrega prontos: o valor do estoque por categoria, quantos insumos estão abaixo do mínimo (separando os zerados) e quantos lotes estão vencidos ou perto de vencer. Esta spec cria as leituras públicas que o módulo `dashboard` vai chamar e os filtros que o clique de cada número abre, para que **o número e a lista tenham a mesma população** (decisão 11).

## 2. Escopo

**Dentro do escopo**
- Três funções públicas, só leitura: `get_stock_position`, `get_level_counts`, `get_expiry_risks` (§6.1 a §6.3).
- Filtro novo de Estoque por nível: `below_minimum_with_balance` (críticos e baixos, sem os zerados) e o filtro `without_cost` (saldo sem custo) (§6.4).
- Filtro novo de Lotes: `status=in_2_to_3_days` (§6.5).
- Constante do fuso do restaurante no `inventory` (D4).

**Fora do escopo**
- Posição do estoque **numa data passada** (valor no fim do período), compras recebidas e maiores compras: a Inventory 38 saiu do plano (decisão 81); o estoque no fim e as compras vêm do ciclo fechado (Stock-Count 33).
- Rota HTTP nova: as funções são só contrato público. O painel as lê pela rota própria (Dashboard 03 e 06).
- Telas dos filtros (Estoque e Lotes na URL): Inventory 47 (Estoque) e Production 25 (Lotes).
- Mudar o nível de estoque, o custo médio ou o status de lote existentes.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/services/position_reads.py` | criar | `StockPosition`, `CategoryPosition`, `LevelCounts`, `ExpiryRisks` e as três funções (§6.1 a §6.3) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `position_rows`, `level_counts`, `count_lots_by_band` (§6.6); filtros em `list_items` (§6.4); `lot_status_filter` ganha a faixa nova e o fuso (§6.5) |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `StockLevelFilter.BELOW_MINIMUM_WITH_BALANCE`; `ListItemsQuery.without_cost` |
| `backend/src/modules/inventory/schemas/lots.py` | alterar | `LotStatusFilter`; `ListLotsQuery.status` passa a usar o filtro |
| `backend/src/modules/inventory/services/items.py`, `services/lots.py` | alterar | Recusar `without_cost` para o cozinheiro; passar o fuso ao filtro de lotes |
| `backend/src/modules/inventory/constants.py`, `errors.py` | alterar | `LOCAL_TIMEZONE`, `EXPIRY_BAND_LAST_DAY_OFFSET`; `cost_filter_not_allowed` |
| `backend/src/modules/inventory/public.py` | alterar | Exportar os quatro tipos e as três funções |
| `backend/tests/test_architecture.py` | alterar | Aceitar as novas entradas no contrato do `inventory` |
| `backend/tests/modules/inventory/test_position_reads.py` | criar | §10 |
| `backend/tests/modules/inventory/test_items_list.py`, `test_lots_api.py` | alterar | Casos dos filtros (§10) |
| `backend/src/modules/inventory/README.md` | alterar | Citar `position_reads.py` na linha de `services/` |

Conferido no código de `origin/feat/count-and-label` (2026-12-03):
- `list_items` (repositório) já calcula `severity` em SQL com o `balance_after` da última linha do livro (`_latest_of_each_item`); `BELOW_MINIMUM` é `severity <= 2` (zerado, crítico e baixo).
- `get_summary` conta `below_minimum` só dos insumos **ativos** e soma o valor de **todos** os insumos, ativos ou não (Inventory 03 D4). As leituras novas seguem as duas regras.
- `lot_status_filter` só é chamado por `list_lots` (`grep` em `src/` e `tests/`). `EXPIRING_SOON_HOURS = 24` e o status `expiring` é `now < expires_at < now + 24 h`.
- `unlotted_items_count` já existe no repositório (semi-preparado com saldo acima da soma dos lotes).
- O módulo `inventory` não tem fuso: as leituras do `stock_count` recebem `timezone` por parâmetro e a contagem usa `America/Sao_Paulo` (`stock_count/constants.py`, decisão 9 da contagem).
- `can_view_costs(ctx)` é `role != COOK` (`services/items.py`).
- `get_summary` está em `services/items.py` e `tests/modules/inventory/test_items_summary.py` o cobre; o contrato do `inventory` é fixado por lista em `tests/test_architecture.py`.

## 4. Contrato da API

Nenhuma rota nova. Duas rotas existentes ganham valores de filtro:

| Rota | Mudança |
|------|---------|
| `GET /inventory/items` | `stock_level=below_minimum_with_balance` (crítico e baixo) e `without_cost=true` (saldo positivo e sem custo médio). Os dois se combinam com os filtros que já existem |
| `GET /inventory/lots` | `status=in_2_to_3_days` (lotes com saldo, não vencidos e fora de "Em 24 horas", que vencem até o fim do 3.º dia local) |

**Erros novos:**

| Código | Status | Mensagem |
|--------|--------|----------|
| `COST_FILTER_NOT_ALLOWED` | `403` | "Só administradores e estoquistas filtram por custo." (cozinheiro com `without_cost`) |

Valor de `stock_level` ou de `status` fora do enum continua `422 VALIDATION_ERROR`. A saída de `LotListOut.status` **não muda** (D5).

## 5. Schemas

```python
# schemas/items.py
class StockLevelFilter(StrEnum):
    ...
    BELOW_MINIMUM = "below_minimum"  # out_of_stock + critical + low (unchanged)
    BELOW_MINIMUM_WITH_BALANCE = "below_minimum_with_balance"  # critical + low

class ListItemsQuery(PaginationParams):
    ...
    without_cost: bool | None = None  # True: balance above zero and no average cost; None or False: no filter

# schemas/lots.py
class LotStatusFilter(StrEnum):
    VALID = "valid"
    EXPIRING = "expiring"
    EXPIRED = "expired"
    DEPLETED = "depleted"
    IN_2_TO_3_DAYS = "in_2_to_3_days"  # filter only: never an output status (D5)

class ListLotsQuery(PaginationParams):
    ...
    status: LotStatusFilter | None = None
```

`without_cost=False` não filtra (como `is_resale=None`): a tela só manda `true`.

## 6. Especificação técnica

### 6.1. `get_stock_position` (valor por categoria, decisão 10)

```python
@dataclass(frozen=True, slots=True)
class CategoryPosition:
    category_id: uuid.UUID
    name: str
    value: Decimal              # R$, 2 places: what is known
    items_with_balance: int
    items_without_cost: int     # balance above zero and no average cost

@dataclass(frozen=True, slots=True)
class StockPosition:
    as_of: datetime             # server clock, UTC
    total_value: Decimal        # R$, 2 places
    items_with_balance: int
    items_without_cost: int
    categories: list[CategoryPosition]

async def get_stock_position(session: AsyncSession, ctx: TenantContext) -> StockPosition: ...
```

- Base: todo insumo da empresa com **saldo positivo**, ativo ou inativo, de qualquer tipo (D1). O valor de cada um é `stock_value(balance, average_cost)` (o mesmo arredondamento do `get_summary`), somado por categoria. Insumo com saldo e sem custo vale `0.00` e entra em `items_without_cost`.
- `categories`: só as com pelo menos um insumo com saldo positivo, **inclusive categoria inativa**; ordem por `value` decrescente, depois `name` crescente (sem acento e sem caixa, `normalized_name`) e `category_id` (D2).
- Uma consulta (`position_rows`), sem consulta por insumo.
- Invariante: `total_value` é igual ao `total_stock_value` de `get_summary` sem `kind`, e a soma de `categories[].value` é igual ao `total_value`.

### 6.2. `get_level_counts` (abaixo do mínimo, decisões 11 e 45)

```python
@dataclass(frozen=True, slots=True)
class LevelCounts:
    out_of_stock: int                  # balance zero or less
    below_minimum_with_balance: int    # critical + low
    total: int                         # the sum of the two

async def get_level_counts(session: AsyncSession, ctx: TenantContext) -> LevelCounts: ...
```

- Só insumos **ativos**, de qualquer tipo (D3). O nível é o de `stock_level` (`valuation.py`); a consulta usa o mesmo `severity` de `list_items` (um `CASE` reaproveitado por `level_counts`, para os dois não divergirem).
- Invariante: `total` é igual ao `below_minimum` de `get_summary`; `out_of_stock` é a contagem de `GET /items?stock_level=out_of_stock`; `below_minimum_with_balance` é a de `GET /items?stock_level=below_minimum_with_balance` (os dois com `status=active`, o padrão).

### 6.3. `get_expiry_risks` (riscos de vencimento, decisões 12 e 44)

```python
@dataclass(frozen=True, slots=True)
class ExpiryRisks:
    as_of: datetime
    expired: int           # lots with balance, expires_at <= now
    within_24h: int        # lots with balance, now < expires_at < now + 24 h
    in_2_to_3_days: int    # lots with balance, not expired, not within_24h, local day of expiry <= today + 2
    unlotted_items: int    # semi-prepared items with balance above the sum of their lots

async def get_expiry_risks(
    session: AsyncSession, ctx: TenantContext, *, timezone: str = LOCAL_TIMEZONE
) -> ExpiryRisks: ...
```

- Conta **lotes** (não insumos) com saldo maior que zero. As três faixas não se sobrepõem. "a vencer" é `within_24h + in_2_to_3_days`, somado pelo painel.
- "Em 24 horas" usa o mesmo corte do status `expiring` (`EXPIRING_SOON_HOURS`): vence antes de `now + 24 h`; a linha exata de 24 h cai em "2 a 3 dias".
- "2 a 3 dias" conta o dia de hoje como dia 1: vale o lote de `now + 24 h` ou mais cuja data local de vencimento é, no máximo, `hoje + 2 dias` (`EXPIRY_BAND_LAST_DAY_OFFSET = 2`). Quem vence a ≥ 24 h já está, no mínimo, na data local de amanhã, então não sobra buraco entre as faixas. Exemplo (hoje 03/12, 08:00): vence 04/12 às 23:00 (39 h) e 05/12 às 23:59 contam; vence 06/12 às 00:00 não conta.
- A data local de vencimento é `DATE(timezone(tz, expires_at))` no banco; "hoje" é a data local do relógio do servidor no mesmo fuso. `timezone` inválido levanta `ZoneInfoNotFoundError`: erro de programação, não de usuário.
- `unlotted_items` reaproveita `unlotted_items_count` (decisão 12, aviso condicional).
- Uma consulta de contagem por faixa com `COUNT(*) FILTER`, mais a de `unlotted_items`.

### 6.4. Filtros de Estoque (`list_items`, decisões 34 e 45)

- `BELOW_MINIMUM_WITH_BALANCE`: `severity in (1, 2)` (crítico ou baixo). Entra em `_LEVEL_SEVERITY_FILTER` por duas severidades, então o código usa uma tupla no lugar do inteiro para essa chave; `OUT_OF_STOCK` continua `severity == 0`.
- `without_cost=True`: `balance > 0 AND average_cost_after IS NULL`, lido da mesma linha `latest` de `_latest_of_each_item` (sem nova consulta por linha).
- O serviço `list_items` levanta `cost_filter_not_allowed()` quando `without_cost` vem verdadeiro e `can_view_costs(ctx)` é falso. O filtro de nível já existente continua aceito por todos os papéis.

### 6.5. Filtro de Lotes (`lot_status_filter`, decisão 44)

`lot_status_filter(status, now, timezone=LOCAL_TIMEZONE)` ganha a chave `"in_2_to_3_days"`:

```python
soon = now + timedelta(hours=EXPIRING_SOON_HOURS)
last_day = datetime.now(ZoneInfo(timezone)).date() + timedelta(days=EXPIRY_BAND_LAST_DAY_OFFSET)
local_day = cast(func.timezone(timezone, StockLot.expires_at), Date)
"in_2_to_3_days": and_(StockLot.balance > 0, StockLot.expires_at >= soon, local_day <= last_day)
```

- A mesma expressão alimenta `count_lots_by_band` (§6.6): o contador do painel e o filtro da lista não divergem (decisão 11).
- `list_lots` recebe `timezone` e o repassa; o serviço passa `LOCAL_TIMEZONE`.

### 6.6. Repositório

- `position_rows(session, *, company_id)` → `(category_id, category_name, normalized_name, balance, average_cost)` dos insumos com saldo positivo, com o `LATERAL` de `_latest_of_each_item`. A conta do valor fica no serviço (`stock_value`), para o arredondamento ser o mesmo do resumo.
- `level_counts(session, *, company_id)` → `(out_of_stock, with_balance)` dos insumos ativos, pelo `CASE` de `list_items` extraído para uma função do repositório (`_severity_case`), usada pelos dois.
- `count_lots_by_band(session, *, company_id, now, timezone)` → `(expired, within_24h, in_2_to_3_days)`, com o `lot_status_filter` de cada faixa.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O valor e a cobertura do estoque contam insumos ativos e inativos | Mercadoria parada continua sendo estoque (Inventory 03 D4); o total bate com o card de Estoque |
| D2 | Categoria inativa com saldo entra na rosca | O valor some do total se ela sair |
| D3 | Os contadores de nível contam só insumos ativos | Mesma população do `below_minimum` do resumo e do padrão `status=active` da lista (decisão 11) |
| D4 | O fuso é a constante `LOCAL_TIMEZONE = "America/Sao_Paulo"` do `inventory`, também usada como padrão do parâmetro | O fuso por empresa ficou fora da V1 da contagem (decisão 9 da contagem). O `dashboard` passa o próprio fuso por parâmetro, porque um módulo não lê as constantes do outro |
| D5 | `in_2_to_3_days` é valor do **filtro**, não do status de saída: o lote dessa faixa continua `valid` | `LotStatus` é exclusivo e já usado pelo frontend e pela cozinha; mudar a saída quebra o contrato (`api-contract` §7) |
| D6 | `without_cost` é recusado ao cozinheiro (`403`), e `below_minimum_with_balance` não | Cozinheiro não vê custo (decisão 16 do `inventory`); o filtro de nível já é aceito para ele e não revela valor |
| D7 | "2 a 3 dias" começa em 24 h, não na data de amanhã | Sem buraco entre "Em 24 horas" e "2 a 3 dias" (um lote de 39 h cai na segunda) |
| D8 | As três leituras não filtram por papel: quem chama é o `dashboard`, que é só admin | Contrato público devolve o dado; o papel é do chamador (padrão do `stock_count`) |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão em spec concluída: nada que ela descreve muda de comportamento (só acrescenta valores de filtro).
- A **Inventory 47** (frontend) usa estes filtros e o `status=in_2_to_3_days` na URL.
- Acordo do dashboard, fato F14: o único filtro novo de Lotes é "2 a 3 dias" (decisão 44), como esta spec entrega.

## 9. Critérios de aceite

- [x] `get_stock_position` devolve o valor por categoria, e `total_value` é igual ao `total_stock_value` de `get_summary`.
- [x] Insumo com saldo e sem custo vale R$ 0,00 e aparece em `items_without_cost` da categoria e do total.
- [x] `get_level_counts` separa zerados dos críticos e baixos, e `total` é igual ao `below_minimum` do resumo.
- [x] `GET /items?stock_level=below_minimum_with_balance` e `?stock_level=out_of_stock` devolvem exatamente as populações de `get_level_counts`.
- [x] `get_expiry_risks` conta Vencidos, Em 24 horas e 2 a 3 dias sem sobreposição nem buraco, pelo dia local do fuso dado.
- [x] `GET /lots?status=in_2_to_3_days` devolve exatamente os lotes que `get_expiry_risks.in_2_to_3_days` conta, e o `status` de saída deles segue `valid`.
- [x] `without_cost=true` lista só insumos com saldo positivo e sem custo; o cozinheiro recebe `403 COST_FILTER_NOT_ALLOWED`.
- [x] Nada de outra empresa entra em nenhuma leitura.
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/inventory/test_position_reads.py`**

1. `get_stock_position`: `total_value` é igual ao `total_stock_value` de `get_summary` sem `kind`.
2. A soma de `categories[].value` é igual a `total_value`.
3. Duas categorias: a de maior valor vem primeiro; empate de valor desempata por nome sem acento e depois por id.
4. Insumo com saldo e sem custo: valor `0.00`, conta em `items_without_cost` da categoria e do total.
5. Insumo inativo com saldo entra no valor e na cobertura.
6. Insumo com saldo zero ou negativo não entra em `items_with_balance`.
7. Categoria sem nenhum insumo com saldo não aparece; categoria inativa com saldo aparece.
8. Semi-preparado com saldo e custo entra no valor da categoria dele.
9. Empresa B com saldo não aparece na posição da empresa A.
10. `get_level_counts`: zerado, crítico, baixo, ideal e excesso, um de cada: `out_of_stock=1`, `below_minimum_with_balance=2`, `total=3`.
11. Insumo inativo abaixo do mínimo não conta.
12. `total` é igual ao `below_minimum` de `get_summary` no mesmo cenário.
13. Os contadores batem com o `total` de `GET /items?stock_level=out_of_stock` e de `?stock_level=below_minimum_with_balance` (`meta.total_items`).
14. Empresa B não entra nos contadores.
15. `get_expiry_risks`: lote vencido, lote a 23 h 59 min, lote a exatos 24 h e lote com vencimento em hoje + 2: contam em `expired`, `within_24h`, `in_2_to_3_days` e `in_2_to_3_days`.
16. Lote que vence em hoje + 3 (data local) não conta em nenhuma faixa.
17. Fuso: com "agora" em 03/12 às 10:00 locais, o lote que vence em 05/12 às 22:00 locais (06/12 à 01:00 UTC) conta em `in_2_to_3_days` com o fuso de São Paulo e **não** conta com `timezone="UTC"`.
18. Lote com saldo zero não entra em nenhuma faixa.
19. `unlotted_items` conta o semi-preparado com saldo acima da soma dos lotes e não conta insumo bruto.
20. Lote de outra empresa não entra.
21. `timezone` inexistente levanta `ZoneInfoNotFoundError`.

**`tests/modules/inventory/test_items_list.py`** (alterar)

22. `stock_level=below_minimum_with_balance` devolve críticos e baixos, sem zerados.
23. `below_minimum` é a união de `out_of_stock` e `below_minimum_with_balance` (conjuntos de ids).
24. `without_cost=true` devolve só insumos com saldo positivo e sem custo médio; saldo zero e insumo com custo ficam de fora.
25. `without_cost=true` com `status=all` inclui o inativo; com o padrão (`active`), não.
26. `without_cost=true` do cozinheiro: `403 COST_FILTER_NOT_ALLOWED`; do estoquista: `200`.
27. `without_cost=false` não filtra.

**`tests/modules/inventory/test_lots_api.py`** (alterar)

28. `status=in_2_to_3_days` devolve só os lotes da faixa e `meta.total_items` bate com `get_expiry_risks.in_2_to_3_days`.
29. Os lotes dessa lista voltam com `status="valid"` na saída.
30. Os status antigos (`valid`, `expiring`, `expired`, `depleted`) respondem como antes; valor desconhecido: `422 VALIDATION_ERROR`.

**`tests/test_architecture.py`** (alterar)

31. O contrato do `inventory` aceita `StockPosition`, `CategoryPosition`, `LevelCounts`, `ExpiryRisks`, `get_stock_position`, `get_level_counts` e `get_expiry_risks`.
