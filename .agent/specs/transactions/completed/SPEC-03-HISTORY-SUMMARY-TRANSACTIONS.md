# Transactions 03 — Histórico de movimentações e cards (`GET /movements`, `GET /movements/summary`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 02 |
| Bloqueia     | Transactions 05 |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 1, 26, 27, 29 e 32; [documento do módulo](../../../docs/transactions/README.md) §8 e §9.1 |

> **Revisão 1 (2026-10-13):** a Transactions 01 não cria mais o índice de prefixo do código (a consulta nunca o usaria, por causa do `OR`). Sai o critério do `EXPLAIN`; D7 nova com `pg_trgm` como melhoria futura (acordo, decisão 29 revisada).
> **Revisão 2 (2026-10-13):** o critério "número fixo de consultas" ganhou o teste `test_a_page_costs_a_fixed_number_of_queries` (2 e 20 linhas, com um par estornado nas duas páginas, mesmo número de comandos SQL), fora da tabela de casos. O builder em lote e as consultas de vínculo já vieram da Transactions 02; esta spec acrescenta `list_ledger` e `summary_totals`. `MOVEMENT_HISTORY_SEARCH_MAX_LENGTH = 120` em `constants.py`. Card com soma zero sai `"0.00"`, nunca `"-0.00"`.
> **Revisão 3 (2026-10-29) — Transactions 11:** `MovementOut` ganha `origin` e `reference`; filtro `origin` e busca pelo código da OP no histórico; Entrada de produção (`production_output`) fora dos cards.
> **Revisão 4 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** `reversals_count` conta **estornos, não linhas**: o estorno feito à mão conta 1 por linha; o estorno de um documento (contagem, lançamento de vendas), que grava uma linha por linha desfeita, conta 1 por documento (`origin` + `reference_id`). A troca de unidade base segue fora (D4).

---

## 1. Objetivo

Ler o livro-razão: histórico paginado e filtrável de todos os lançamentos da empresa e os números dos quatro cards da página de Movimentações, só para admin e estoquista.

## 2. Escopo

**Dentro:** `GET /api/v1/inventory/movements` (filtros, busca por código, paginação, mais recente primeiro); `GET /api/v1/inventory/movements/summary` (cards do período, líquidos de estorno); `build_movement_out` em lote (Transactions 02 §6.3) sem uma consulta por linha.

**Fora:** índices (os da série estão na Transactions 01, D4; a busca não tem índice próprio, D7); comparação "vs. ontem", ajustes nos cards, quantidade somada (decisões 1 e 27; acordo §7).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `ListMovementsQuery`, `MovementsSummaryQuery`, `MovementsSummaryOut` (§5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | `list_movements`, `get_summary`, `build_movement_outs` (lote) |
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_ledger`, `reversal_links`, `summary_totals` (§6) |
| `backend/src/modules/inventory/routers/movements.py` | alterar | As duas rotas `GET` (rota fixa `/movements/summary` antes de qualquer rota com `{movement_id}`) |
| `backend/tests/modules/inventory/test_movements_list.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/inventory/test_movements_summary.py` | criar | Casos 17 a 23 |

Conferido: `escape_like`, `normalize_name`, `PaginationParams`/`PaginatedResponse.build` já existem; um só query model por rota (`api-contract` §4). Nenhum teste existente quebra.

## 4. Contrato da API

Admin e estoquista (`InventoryWriterContext`); cozinheiro: `403 FORBIDDEN_ROLE` nas duas rotas (decisão 32).

### 4.1. `GET /movements`

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `page`, `page_size` | int | `PaginationParams` (padrão 1 e 20; até 100) |
| `search` | string até 120 | Sem espaços nas pontas; vazio = sem filtro. Procura (por `OR`) no nome do insumo (sem acento e sem maiúsculas), no SKU, no nome de quem lançou (`actor_name`, sem diferenciar maiúsculas) e no **código**: se o termo, sem um `MV-` inicial opcional, tiver de 4 a 8 caracteres hexadecimais, também casa com o começo do id (decisão 29) |
| `movement_type` | um dos 6 tipos | `purchase`, `production_use`, `waste`, `stock_adjustment`, `reversal`, `initial_balance` |
| `category_id` | UUID | Categoria do insumo |
| `item_id` | UUID | Um insumo |
| `created_from` | data e hora **com fuso** | Inclusive |
| `created_to` | data e hora **com fuso** | **Exclusive** (a tela manda 00:00 do dia seguinte) |

- Data sem fuso, `created_from >= created_to` ou parâmetro desconhecido: `422 VALIDATION_ERROR`.
- `category_id` ou `item_id` de outra empresa: lista vazia (nada é revelado).
- Ordem fixa: `entry_number` decrescente. Resposta: `PaginatedResponse[MovementOut]` (Transactions 02 §5.2).

### 4.2. `GET /movements/summary`

Parâmetros: `created_from` e `created_to`, **obrigatórios**, mesmas regras da §4.1; nenhum outro filtro (decisão 27). Resposta `data`: `purchases_value` (`"2450.80"`), `production_use_value` (`"4821.30"`), `waste_value` (`"342.15"`), `reversals_count` (`12`).

| Campo | Cálculo, no período |
|-------|---------------------|
| `purchases_value` | Soma de `total_value` das Entradas **mais** os estornos de Entradas lançados no período (valor negativo) |
| `production_use_value` | Mesma conta para Saídas, com o sinal invertido (resultado positivo) |
| `waste_value` | Mesma conta para Perdas, com o sinal invertido |
| `reversals_count` | Quantidade de estornos lançados no período cujo original **não** é saldo inicial (os da troca de unidade base não contam) |

- Um estorno conta **na data do estorno** e **no tipo do original** (decisão 27). Um card pode ficar negativo (estorno hoje de uma Entrada de ontem, sem Entradas hoje); o valor sai como está.
- Ajustes e saldos iniciais não entram nos cards. Período sem lançamentos: `"0.00"` e `0`.

## 5. Schemas

- `MovementPeriod` (`extra="forbid"`): `created_from` e `created_to` (`AwareDatetime | None`); validador `ordered`: `created_from >= created_to` → `field_error` em `created_to`: "O fim do período deve ser depois do início.".
- `ListMovementsQuery(PaginationParams, MovementPeriod)`: `search` (strip, `max_length=120`; vazio vira `None`, como `ListItemsQuery`), `movement_type: MovementType | None`, `category_id`, `item_id` (UUID | None). `MovementType` vem do `model.py`.
- `MovementsSummaryQuery(MovementPeriod)`: `created_from` e `created_to` obrigatórios.
- `MovementsSummaryOut`: `purchases_value`, `production_use_value`, `waste_value` (`Decimal`), `reversals_count` (`int`).

## 6. Especificação técnica

### 6.1. `repository.list_ledger`

`list_ledger(session, *, company_id, query) -> (list[LedgerRow], int)`: `select(StockMovement, InventoryItem, InventoryCategory)` com join no insumo (filtrado por `company_id`) e na categoria, `StockMovement.company_id == company_id`; `LedgerRow` = linha, insumo e categoria.

- `search` (OR): `normalized_name ILIKE %escape_like(normalize_name(termo))%`; `normalized_sku ILIKE %escape_like(termo.casefold())%`; `actor_name ILIKE %escape_like(termo)%`; e, se o termo casar `^(?:mv-)?([0-9a-f]{4,8})$` (`CODE_TERM`, sem diferenciar maiúsculas), `substr(cast(id as text), 1, 8) LIKE '<prefixo em minúsculas>%'`.
- `movement_type`, `category_id`, `item_id`: igualdade; `created_from <= created_at < created_to`.
- Total por `count` da subconsulta; página: `order_by(entry_number.desc())`, `limit(page_size)`, `offset`.
- A busca lê as linhas da empresa e aplica o `OR` a cada uma; nenhum índice ajudaria esse `OR` (D7).

### 6.2. `build_movement_outs` (lote)

Para a página inteira, duas consultas extras, nunca uma por linha: (1) `reversal_links(ids)`: `id` e `reversal_of_id` das linhas cujo `reversal_of_id` está na página → `reversed_by`; (2) tipos dos originais das linhas de estorno da página → regra do `balance_after` nulo para pares de saldo inicial (Transactions 02 §6.3). `reversal_of.code` sai do próprio `reversal_of_id`. A Transactions 02 chama o mesmo builder com uma linha.

### 6.3. `repository.summary_totals`

Agrupa por `effective_type = coalesce(original.movement_type, StockMovement.movement_type)` (`original` = alias de `StockMovement` por `outerjoin` em `reversal_of_id`), somando `coalesce(sum(total_value), 0)`, com `company_id`, `created_at >= created_from`, `created_at < created_to` e `effective_type in (purchase, production_use, waste)`.

- `purchases_value` = soma do grupo `purchase`; `production_use_value` e `waste_value` = soma do grupo com o sinal trocado. Grupo ausente = `0.00`.
- `reversals_count`: `count` das linhas `reversal` no período com `original.movement_type != 'initial_balance'`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `created_to` exclusivo | Intervalo semiaberto não perde o último segundo do dia nem conta a meia-noite duas vezes |
| D2 | `movement_type` aceita os seis tipos | O histórico mostra saldos iniciais e estornos; o filtro precisa alcançá-los |
| D3 | Filtro de categoria ou insumo de outra empresa devolve lista vazia, não `404` | É um filtro, não um recurso; nada é revelado |
| D4 | `reversals_count` exclui os estornos da troca de unidade base | O card conta correções de erro; a troca de unidade é outra operação |
| D5 | Card pode ficar negativo | Consequência de "líquido na data do estorno" (decisão 27); esconder o sinal falsearia a conta |
| D6 | Busca no `actor_name` sem tirar acento | Não há coluna normalizada nem `unaccent`. Registrado no `SUMMARY` como limitação |
| D7 | Busca sem índice próprio (revisão 1) | O Postgres só usa índice num `OR` se todos os ramos usarem; três ramos são `ILIKE '%…%'`, dois em `inventory_items`. Separar a busca por código não serve (`cafe`, `beef`, `bead` são hexadecimais; "cafe" deixaria de achar "Café"). Melhoria futura: índice de trigramas (`pg_trgm`, GIN) no nome, SKU, `actor_name` e código (acordo §7) |

## 8. Ajustes em outras specs

- Transactions 02: `get_movement_out` usa `build_movement_outs` com uma linha (nota de revisão ao concluir esta spec, se a 02 já estiver concluída).

## 9. Critérios de aceite

- [x] Filtros, busca e paginação conforme a §4.1; ordem por `entry_number` decrescente.
- [x] Busca por 4 caracteres do código encontra o lançamento.
- [x] Cards conforme a §4.2, líquidos de estorno e sem ajustes.
- [x] Cozinheiro recebe `403` nas duas rotas; empresa B não vê nada da A.
- [x] A lista de 20 linhas faz um número fixo de consultas (não cresce com a página).
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Cenário: empresa A com "Filé mignon" (Carnes) e "Arroz" (Secos), lançamentos pela rota da Transactions 02 em ordem conhecida; para datas, linhas inseridas com `created_at` explícito pelo `add_movement` ou `committed_company` (o `now()` empata dentro do `db_session`).

**`test_movements_list.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Sem filtros | Todas as linhas da empresa, mais recente primeiro, `meta` correto |
| 02 | `page_size=2`, `page=2` | Segunda página com as linhas certas |
| 03 | `movement_type=waste` | Só Perdas |
| 04 | `movement_type=reversal` | Só estornos (inclusive os da troca de unidade base) |
| 05 | `category_id` de Carnes | Só linhas do Filé mignon |
| 06 | `item_id` do Arroz | Só linhas do Arroz |
| 07 | `created_from`/`created_to` de um dia com linhas às 23:59:59 e às 00:00:00 do dia seguinte | A das 23:59:59 entra; a das 00:00:00 do dia seguinte fica fora |
| 08 | `created_to` sem fuso; `created_from` igual a `created_to` | `422 VALIDATION_ERROR` |
| 09 | `search=file` | Linhas do "Filé mignon" (sem acento e sem maiúsculas) |
| 10 | `search` com o SKU em minúsculas | Linhas do insumo do SKU |
| 11 | `search` com parte do nome do estoquista | Linhas lançadas por ele |
| 12 | `search` com os 4 primeiros caracteres do código, com e sem `MV-`, em minúsculas e maiúsculas | A linha do código está no resultado |
| 13 | `search=%` e `search=_` | Tratados como texto (sem curinga) |
| 14 | Linha estornada e o estorno dela | Original com `reversed_by` (id e código do estorno) e `is_reversible` `false`; estorno com `reversal_of` e `is_reversible` `false` |
| 15 | Saldo inicial estornado pela troca de unidade base e o estorno | Os dois com `balance_after` `null`; o novo saldo inicial com `balance_after` preenchido |
| 16 | Cozinheiro; admin da empresa B; `item_id` de um insumo da B com o admin da A | `403`; lista sem linhas da A; lista vazia |

**`test_movements_summary.py`**

| # | Caso | Esperado |
|---|------|----------|
| 17 | Período com Entrada de R$ 1.500,00, Saída de R$ 899,00 e Perda de R$ 50,00 | `purchases_value` `1500.00`, `production_use_value` `899.00`, `waste_value` `50.00`, `reversals_count` `0` |
| 18 | Mais um estorno da Saída no mesmo período | `production_use_value` `0.00`, `reversals_count` `1` |
| 19 | Estorno hoje de uma Entrada de ontem, sem Entradas hoje (período = hoje) | `purchases_value` negativo (`-1500.00`) |
| 20 | Ajustes `increase` e `decrease` no período | Nenhum card muda |
| 21 | Troca de unidade base no período | `reversals_count` não conta o estorno do saldo inicial |
| 22 | Sem `created_from` ou `created_to` | `422 VALIDATION_ERROR` |
| 23 | Cozinheiro; empresa B | `403`; números só da própria empresa |
