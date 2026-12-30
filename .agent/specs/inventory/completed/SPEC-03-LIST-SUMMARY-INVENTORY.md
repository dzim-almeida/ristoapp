# Inventory 03 — Lista de insumos e resumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 02 |
| Bloqueia     | Inventory 05 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 11, 16, 18, 21, 26; plano do time ([`README.md`](../../../docs/inventory/README.md)) §3 ("Listagem") e §6 ("Desempenho"); Figma "Visão Geral de Estoque (Light)" (`259-2`, [`LINKS.md`](../../../docs/inventory/figma/LINKS.md)) |

> **Revisão 4 (2026-12-01) — série da contagem e da etiqueta:** a [Inventory 33](./SPEC-33-COOK-READS-MOVEMENTS-INVENTORY.md) fecha o resumo e tira o estoque da lista para o cozinheiro.

> **Revisão 1 (2026-10-13) — ADR-001 (Inventory 09):** lista e resumo valoram pelo custo médio; `valuation_method` saiu de `ItemListOut` e `current_cost` virou `average_cost`.

> **Revisão 2 (2026-10-13) — Transactions 01:** `list_items` e `get_stock_snapshots` leem o saldo pelo `balance_after` da última linha (`LATERAL` sobre `(item_id, entry_number)`), não mais por `SUM`; resultados iguais.

> **Revisão 3 (2026-10-22) — Fichas técnicas (Inventory 11):** `ItemListOut` ganhou `kind` e `correction_factor`; `GET /items` e `GET /items/summary` filtram por `kind`. O resumo passou a ter um schema de query com `extra="forbid"`, que aceita só `kind`: o caso 28 virou `422` (Inventory 11, D4 e caso 13).

---

## 1. Objetivo

Entregar as duas leituras da Visão geral do estoque: **`GET /items`**, lista paginada de insumos com saldo, nível, custo e valor calculados a partir do livro-razão, com busca, filtros (categoria, status e nível, incluindo "abaixo do mínimo") e ordenação por gravidade (decisão 21); e **`GET /items/summary`**, os números dos quatro cards. Todos os papéis leem; o cozinheiro recebe os valores em R$ nulos (decisão 16).

## 2. Escopo

**Dentro:** as duas rotas, com filtro e ordenação de nível feitos **no banco** (paginação correta); a expressão SQL do nível, equivalente à função `stock_level` da Inventory 02 e testada contra ela.

**Fora:** tela (Inventory 05); saldo consolidado por trigger (plano §6, "Desempenho": o `SUM` com o índice `(item_id, entry_number)` basta no volume de um restaurante, otimização futura); ordenar por colunas além de nome e gravidade.

---

## 3. Arquivos afetados

| Arquivo (`backend/`) | Ação | O quê |
|----------------------|------|-------|
| `src/modules/inventory/constants.py` | alterar | `ITEM_SEARCH_MAX_LENGTH` (§6.1) |
| `.../valuation.py` | alterar | `STOCK_LEVEL_SEVERITY` (§6.1) |
| `.../schemas/items.py` | alterar | `ListItemsQuery`, `ItemListOut`, `ItemsSummaryOut`, enums (§5) |
| `.../routers/items.py` | alterar | `GET /items` e `GET /items/summary` (§6.4) |
| `.../services/items.py` | alterar | `list_items`, `get_summary` (§6.3) |
| `.../database/repository.py` | alterar | `list_items`, `list_item_states`, `count_active_categories` (§6.2) |
| `tests/modules/inventory/test_items_list.py`, `test_items_summary.py` | criar | §10 |

Nenhum teste existente muda. As rotas novas entram **antes** de `/items/{item_id}` no `routers/items.py` (`api-contract` §1.4).

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`, `Authorization: Bearer`, todos os papéis, `Cache-Control: no-store`.

### 4.1. `GET /items`

| Parâmetro | Tipo | Padrão | Regra |
|-----------|------|--------|-------|
| `page`, `page_size` | `int` | `1`, `20` | `PaginationParams` |
| `search` | `str` | — | Parte do nome (sem diferenciar maiúsculas e acentos) **ou** do SKU (sem diferenciar maiúsculas). Espaços nas pontas saem; vazio = sem busca. Até 120 caracteres; `%` e `_` literais |
| `category_id` | `uuid` | — | Categoria da empresa. De outra empresa ou inexistente: lista vazia (é filtro, não leitura de recurso) |
| `status` | `active` \| `inactive` \| `all` | `active` | Plano §3: ativos por padrão (decisão 21) |
| `stock_level` | `out_of_stock` \| `critical` \| `low` \| `ideal` \| `excess` \| `below_minimum` | — | `below_minimum` = `out_of_stock` + `critical` + `low` (card "Abaixo do mínimo") |
| `sort` | `name` \| `stock_level` | `name` | `stock_level`: do mais crítico para o menos (§6.2) |

Valor fora das listas, `search` acima de 120 caracteres ou parâmetro desconhecido: `422 VALIDATION_ERROR`. **Ordem `name`:** nome normalizado crescente, `id` de desempate. **Ordem `stock_level`:** gravidade (`out_of_stock` → `critical` → `low` → `ideal` → `excess`); dentro do nível, saldo ÷ mínimo crescente (mínimo zero vem depois dos outros do mesmo nível); nome normalizado; `id`.

`200` `PaginatedResponse[ItemListOut]`: `id`, `name`, `sku`, `category` (`{ id, name, is_active }`), `unit`, `valuation_method`, `stock`, `min_stock`, `stock_level`, `current_cost`, `stock_value`, `is_active`. Ex.: "Tomate Cereja Orgânico", `PROD-0112`, `kg`, `stock "1.500"`, `min_stock "5.000"`, `critical`, `current_cost "18.2000"`, `stock_value "27.30"`.

- Mesmas casas, conversões e regras de custo da Inventory 02 (§4.1 e §6.6). `current_cost` e `stock_value` são `null` para o cozinheiro.
- `valuation_method` permite à tela rotular a segunda linha da coluna de valor: "Custo médio" ou "Última compra" (decisão 21).
- "Exibindo N insumos" é o `meta.total_items`.

### 4.2. `GET /items/summary`

`200` `SuccessResponse[ItemsSummaryOut]`, ex.: `{ "total_stock_value": "72480.50", "active_items": 482, "below_minimum": 12, "active_categories": 14 }`.

| Campo | Regra |
|-------|-------|
| `total_stock_value` | Soma do `stock_value` (já arredondado, Inventory 02 §6.6) de **todos** os insumos com saldo, **ativos e inativos**: inativar preserva o saldo (plano §7) e a mercadoria continua no estoque. `null` para o cozinheiro |
| `active_items` | Insumos ativos (inativos não contam) |
| `below_minimum` | Insumos **ativos** com nível `out_of_stock`, `critical` ou `low` |
| `active_categories` | Categorias ativas da empresa |

Não muda com os filtros da lista: são os números da empresa inteira, como no `team` (Team 01 D3). Empresa sem nada: `"0.00"`, `0`, `0`, `0`.

---

## 5. Schemas — `schemas/items.py` (acréscimos)

| Schema | Campos |
|--------|--------|
| `ItemStatusFilter` (`StrEnum`) | `active`, `inactive`, `all` |
| `StockLevelFilter` (`StrEnum`) | `out_of_stock`, `critical`, `low`, `ideal`, `excess`, `below_minimum` |
| `ItemSort` (`StrEnum`) | `name`, `stock_level` |
| `ListItemsQuery(PaginationParams)` | `extra="forbid"` (o FastAPI aceita um único modelo de query, então ele carrega a página); `search` (aparado, até `ITEM_SEARCH_MAX_LENGTH`; vazio vira `None`), `category_id`, `status` (`active`), `stock_level`, `sort` (`name`) |
| `ItemListOut` | `id`, `name`, `sku`, `category` (`CategoryRefOut`), `unit`, `valuation_method`, `stock`, `min_stock`, `stock_level`, `current_cost`, `stock_value`, `is_active` |
| `ItemsSummaryOut` | `total_stock_value` (nulo), `active_items`, `below_minimum`, `active_categories` |

`ItemListOut` é mais enxuto que o `ItemOut`: sem descrição, máximo e fardos, que a lista não mostra (decisão 21).

---

## 6. Especificação técnica

### 6.1. Constantes e gravidade

`ITEM_SEARCH_MAX_LENGTH = 120` (`constants.py`). `valuation.py`: `STOCK_LEVEL_SEVERITY` = `out_of_stock` 0, `critical` 1, `low` 2, `ideal` 3, `excess` 4; `BELOW_MINIMUM_LEVELS = {out_of_stock, critical, low}`.

### 6.2. `database/repository.py`

**Saldo por insumo** (subconsulta reaproveitada pelas duas funções): `select(item_id, sum(quantity) as balance)` de `StockMovement` da empresa, `group_by(item_id)`; `balance = coalesce(balances.balance, 0)`. **Nível em SQL**, na mesma ordem da função `stock_level` (Inventory 02 §6.6): `CASE` com `balance <= 0` → 0; `balance <= min_stock × CRITICAL_RATIO` → 1; `balance < min_stock` → 2; `balance > max_stock` → 4; senão 3.

| Função | O que faz |
|--------|-----------|
| `list_items(session, *, company_id, query) -> (list[ItemRow], total)` | `inventory_items` da empresa com `JOIN` na categoria e `LEFT JOIN` no saldo. Aplica busca, `category_id`, `status` e `stock_level` (pela `severity`; `below_minimum` = `severity <= 2`) e a ordem do §4.1. Para `stock_level`, a ordem é `severity`, depois `balance / NULLIF(min_stock, 0)` com `NULLS LAST`, depois `normalized_name` e `id`. Devolve a página e o total (`count` da mesma consulta filtrada) |
| `list_item_states(session, *, company_id) -> list[ItemState]` | Todos os insumos da empresa (ativos e inativos) com `is_active`, `valuation_method`, `min_stock` e `max_stock`, para o resumo |
| `count_active_categories(session, *, company_id) -> int` | Categorias ativas |

- **Busca.** Nome: `normalized_name ILIKE '%' || normalize_name(search) || '%'`; SKU: `normalized_sku ILIKE '%' || casefold(search) || '%'`; os dois com escape de `%`, `_` e `\`, como na Inventory 01.
- **`ItemState`** (`dataclass(frozen=True)`): `id`, `is_active`, `valuation_method`, `min_stock`, `max_stock` (base). **`ItemRow`** (`dataclass(frozen=True)`): o insumo, a categoria e o `balance`; o nível em Python é recalculado pela `stock_level` no service, e os dois têm de concordar (caso 22).

### 6.3. `services/items.py`

`list_items(session, ctx, query)`: `repository.list_items(...)`, depois `get_stock_snapshots` dos ids da página e `_to_list_out(row, snapshot, show_costs)` com `show_costs = _can_view_costs(ctx)`. `get_summary(session, ctx)`: `list_item_states` + `get_stock_snapshots` de todos; o valor soma todos os insumos com saldo (ativos e inativos, decisão de 2026-10-07) e as contagens, só os ativos.

- O custo da página vem do `get_stock_snapshots` da Inventory 02, numa consulta para a página inteira, nunca uma por linha; o saldo do snapshot e o do `list_items` são o mesmo `SUM`.
- O resumo calcula valor e nível em Python, insumo a insumo, com as mesmas funções da lista e do detalhe: um restaurante tem centenas de insumos, não milhões, e duas consultas e um laço bastam; se o volume crescer, a soma vai para o SQL junto com o saldo consolidado (plano §6). Para o cozinheiro, `total_stock_value` é `None` e o valor nem é calculado. Leituras sem `commit`.

### 6.4. `routers/items.py`

`GET /items` (`CurrentContext`, `Query()` de `ListItemsQuery`, `PaginatedResponse.build(items, total, query)`) e `GET /items/summary` (`SuccessResponse[ItemsSummaryOut]`). Ordem no arquivo: `/items`, `/items/summary`, `/items/similar`, `POST /items`, `/items/{item_id}`.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `status` com padrão `active` e valor `all` | Plano §3 e decisão 21: ativos por padrão; a tela precisa de "Todos" sem ambiguidade com "sem filtro" |
| D2 | Filtro e ordem por nível no SQL, com a expressão equivalente à de Python e teste de concordância | Paginação correta com filtro de nível; uma só regra (decisão 11) |
| D3 | `category_id` de outra empresa gera lista vazia, não `404` | É filtro de busca, como `search`; não revela nada |
| D4 | **Valor total** soma ativos e inativos com saldo; **contagens** só com ativos (escolha do usuário, 2026-10-07) | Inativar preserva o saldo: o valor real do estoque, base do CMV, não pode sumir com a inativação |
| D5 | Resumo calculado em Python sobre os insumos da empresa | Volume pequeno; reaproveita as funções testadas da Inventory 02 |
| D6 | Mínimo zero vai para o fim do seu nível na ordem por gravidade | A razão saldo ÷ mínimo não existe |
| D7 | Sem `sort=-campo` por enquanto | A tela usa só nome e gravidade (YAGNI); a regra já prevê o formato |

---

## 8. Ajustes em outras specs

Nenhum.

---
## 9. Critérios de aceite

- [x] `GET /items` e `GET /items/summary` respondem aos três papéis; sem token, `401`.
- [x] Nenhum dado de outra empresa aparece na lista, no resumo nem na contagem.
- [x] Busca, filtros, ordem e paginação seguem o §4.1; `below_minimum` com `sort=stock_level` traz do mais crítico para o menos.
- [x] O nível calculado no SQL é igual ao da função `stock_level` em todos os casos de borda.
- [x] Custo e valor seguem a Inventory 02 e são `null` para o cozinheiro (lista e resumo).
- [x] O valor do resumo inclui inativos com saldo; as contagens, só ativos; nada muda com filtros.
- [x] Suíte completa verde.

## 10. Casos de teste

**Fixtures.** `make_item` e `add_movement` da Inventory 02. Empresa A com insumos em cada nível (mínimo 5.000 g, máximo 30.000 g):

| Insumo | Saldo | Nível |
|--------|-------|-------|
| Açúcar | 0 | `out_of_stock` |
| Batata | 1.500 | `critical` (30%) |
| Cebola | 2.500 | `critical` (50%) |
| Damasco | 4.000 | `low` |
| Ervilha | 10.000 | `ideal` |
| Farinha | 40.000 | `excess` |
| Gengibre (inativo) | 1.000 | `critical` |

Empresa B com insumos próprios.

### 10.1. `test_items_list.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | Sem token | `401` |
| 02 | Admin, estoquista e cozinheiro | `200`; `current_cost` e `stock_value` nulos só para o cozinheiro |
| 03 | Lista padrão | Os 6 ativos de A, por nome; nenhum de B; sem Gengibre |
| 04 | Campos de um item | Exatamente os do §4.1, com casas fixas |
| 05 | `status=inactive`; `status=all` | Só Gengibre; os 7 |
| 06 | `stock_level=critical` | Batata e Cebola |
| 07 | `stock_level=below_minimum&sort=stock_level` | Açúcar, Batata, Cebola, Damasco, nesta ordem |
| 08 | `sort=stock_level` sem filtro | Açúcar, Batata, Cebola, Damasco, Ervilha, Farinha |
| 09 | Dois insumos `low` com razões 0,9 e 0,6 | O de 0,6 antes |
| 10 | Insumo com mínimo 0 e saldo 10, e outro `ideal` com razão 2 | O de mínimo 0 depois, no mesmo nível |
| 11 | `search=acucar` | Açúcar |
| 12 | `search=prod-01` com SKU "PROD-0112" | Encontra pelo SKU |
| 13 | `search=%` e `search=_` | Só nomes ou SKUs com o caractere literal |
| 14 | `search="   "` | Igual a sem busca |
| 15 | `category_id` de uma categoria de A | Só os insumos dela |
| 16 | `category_id` de B; UUID inexistente | `200`, lista vazia |
| 17 | Filtros combinados (`search`, `category_id`, `stock_level`, `status=all`) | Interseção |
| 18 | `page_size=2&sort=stock_level&stock_level=below_minimum` | Página 1: Açúcar, Batata; página 2: Cebola, Damasco; `total_items = 4` |
| 19 | `page=10` | `200`, `data = []` |
| 20 | `status=deleted`, `stock_level=zero`, `sort=-name`, `search` com 121 caracteres, parâmetro desconhecido | `422` |
| 21 | Insumo `last_purchase` com compra estornada (lançamentos diretos) | `current_cost` da compra válida anterior, como no detalhe |
| 22 | Concordância: para cada combinação de saldo, mínimo e máximo do caso 12 da Inventory 02 (e mínimo 0) | O nível da lista é igual ao de `valuation.stock_level` |

### 10.2. `test_items_summary.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 23 | Empresa sem insumos nem categorias | `"0.00"`, `0`, `0`, `0` |
| 24 | Empresa A do cenário, com custos conhecidos | `total_stock_value` = soma dos `stock_value` dos 7 insumos (Gengibre inativo incluído); `active_items = 6`; `below_minimum = 4`; `active_categories` correto |
| 25 | Gengibre inativo com saldo e custo | Entra no valor; fica fora de `active_items` e `below_minimum` (mesmo com nível `critical`) |
| 26 | Cozinheiro | `total_stock_value = null`; contagens iguais às do admin |
| 27 | Dados de B | Não entram nos números de A |
| 28 | Chamado com filtros na query (`?status=all`) | `200` com os mesmos números (a rota não declara parâmetros, e o FastAPI ignora os que não conhece) |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão 5 (2026-12-04) — verificação ponta a ponta, F12:** o insumo com mínimo 0 nunca está "abaixo do mínimo", nem sem estoque: o card `below_minimum` do resumo e o filtro `stock_level=below_minimum` da lista deixam esse insumo de fora (`valuation.is_below_minimum` e `min_stock > 0` no SQL). O nível dele segue "Sem estoque".

> **Revisão 6 (2026-12-30) — inativos no fim da lista, a pedido do usuário:** nas duas ordens do §4.1 (`name` e `stock_level`), os insumos ativos vêm primeiro e os inativos por último, cada grupo na ordem de sempre. Vale para a lista inteira, não para cada página. Casos 29 a 31 em `test_items_list.py`: inativo que viria primeiro pelo nome, inativo sem estoque na ordem de gravidade e paginação.
