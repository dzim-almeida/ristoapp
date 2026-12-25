# Stock-Count 25 — Rotina com "Todos os insumos"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Stock-Count 15 |
| Bloqueia     | Stock-Count 16, Stock-Count 26 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 115 e 136 |

> **Revisão 2 (2026-12-13) — grupos que contam no CMV ([Stock-Count 35](./SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md)):** a rotina "Todos os insumos" compõe pelos insumos dos grupos que contam no CMV; a prévia mostra 0 sem grupo marcado e o início da ocorrência recusa com `COUNT_NO_CMV_GROUPS`.

> **Revisão 3 (2026-12-14) — divisão por grupo ([Stock-Count 38](./SPEC-38-CMV-COMPLETE-COUNT-BY-GROUP-STOCK-COUNT.md)):** a contagem da rotina "Todos os insumos" também é dividida pelos grupos de insumo que contam no CMV (um cartão por grupo), e deixa de ser uma lista única sem grupos.

---

> **Revisão 2 (2026-12-03) — migração:** `downgrade -1` da `c8e4713b5a90` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 1 (2026-12-01) — implementação:** `replace_routine_groups` passa a aceitar lista vazia. Provas por mutação: 9, todas mortas. `downgrade -1` não verificado. P25 (o cliente passa de 1.000 insumos?) continua com o cliente.

> **Revisão (2026-12-21) — Stock-Count 52:** a rotina "Todos os insumos" não inicia mais contagem (a rota de ocorrência saiu); a contagem completa abre pelo `POST /executions` com `scope="all"`, com a mesma composição. A rotina some na Stock-Count 53. Ver [Stock-Count 52](./SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md).

> **Revisão (2026-12-21) — Stock-Count 53:** a rotina "Todos os insumos" deixa de existir na API: todas as rotinas foram arquivadas e as rotas saíram. A contagem completa continua pelo `POST /executions` com `scope="all"`. Ver [Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md).

## 1. Objetivo

Uma rotina pode contar todos os insumos, sem grupos, com a composição calculada ao iniciar: é a contagem completa, o corte exato do CMV.

## 2. Escopo

**Dentro do escopo**
- `all_items` na rotina, no lugar dos grupos.
- Composição "todos": ativos, e inativos com saldo. Vale também para a contagem avulsa de escopo "todos".
- Recusa própria acima de 1.000 itens.

**Fora do escopo**
- Subir o limite (P25, com o cliente). Dizer se a contagem foi completa: Stock-Count 16. Tela: Stock-Count 26.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/repository.py`, `services/count_reads.py`, `public.py` | alterar | `list_countable_item_ids` |
| `backend/src/modules/stock_count/database/model.py` | alterar | `StockCountRoutine.all_items` |
| `backend/alembic/versions/<rev>_stock_count_add_all_items_routines.py` | criar | A partir de `b5d82a6f3e17` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Busca por insumo acha a rotina de todos |
| `backend/src/modules/stock_count/schemas/routines.py` | alterar | §5 |
| `backend/src/modules/stock_count/services/{routines,composition,executions}.py`, `errors.py` | alterar | §6 |
| `backend/tests/modules/stock_count/test_all_items_routines_api.py` | criar | §10 |
| `backend/tests/modules/stock_count/conftest.py`, `backend/tests/test_architecture.py` | alterar | Apoio |

Conferido no código (2026-12-01): `group_ids` exige de 1 a 20; a avulsa "todos" usa `list_active_item_ids`, só ativos; `compose_routine` recusa rotina sem grupo ativo; `check_size` responde `SELECTION_TOO_LARGE`.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `POST /stock-count/routines` | `all_items: bool = false`. Com ele, `group_ids` vazio ou ausente; sem ele, de 1 a 20 grupos. Senão, `422 VALIDATION_ERROR` |
| `PATCH /stock-count/routines/{id}` | `all_items: true` apaga os grupos da rotina; `all_items: false` pede `group_ids`; mandar grupos numa rotina de todos sem `all_items: false` é `422 VALIDATION_ERROR` em `group_ids` |
| `POST /stock-count/routines/preview` | `all_items`; resposta ganha `too_large: bool` |
| `GET /stock-count/routines`, `GET .../{id}` | `all_items`; `unique_item_count` é o total de agora, para a rotina de todos |
| `POST .../occurrences` | `422 COUNT_TOO_MANY_ITEMS` "A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina." |

Compatível: quem não manda `all_items` continua igual. A ocorrência e a contagem não têm grupos.

## 5. Schemas

`RoutineBody` e `UpdateRoutineRequest`: `all_items` e `group_ids` opcional. `RoutinePreviewRequest.all_items`. `RoutineListOut.all_items: bool`. `RoutinePreviewOut.too_large: bool`.

## 6. Especificação técnica

- **`list_countable_item_ids(session, ctx, *, limit)`:** ativos, ou inativos cuja última linha do livro tem saldo maior que zero, por categoria e nome. Só da empresa.
- **Composição:** `compose` (escopo `all`) e `compose_routine` (rotina de todos) usam a mesma função, que mantém os inativos. Calculada dentro do início, depois das travas de hoje.
- **Trocar:** os grupos são apagados na mesma transação.
- **Busca:** texto que acha um insumo acha também as rotinas de todos. O filtro por grupo não as acha.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A avulsa "todos" ganha os inativos com saldo | "Contagem completa" (115) tem um critério só |
| D2 | `unique_item_count` é calculado na leitura, uma consulta por página | A composição muda sozinha |
| D3 | A avulsa continua com `SELECTION_TOO_LARGE` | A 136 fala do início da rotina |

## 8. Ajustes em outras specs

- Stock-Count 03 e 04 (concluídas): notas de revisão.

## 9. Critérios de aceite

- [x] Insumo criado depois da rotina entra sozinho na ocorrência seguinte.
- [x] Insumo inativo com saldo entra; sem saldo, não.
- [x] Suíte completa, migração e `check_harness.py` verdes.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Criar com `all_items`; com grupos junto; sem nada | 201 sem grupos; `VALIDATION_ERROR` nos dois |
| 02 | Iniciar: ativos, inativo com saldo, inativo sem saldo, insumo novo | Os três primeiros certos, na ordem por categoria e nome |
| 03 | Acima de 1.000 | `COUNT_TOO_MANY_ITEMS`, nada criado |
| 04 | Trocar grupos por todos e de volta; PATCH incoerentes | Grupos apagados e recriados; `VALIDATION_ERROR` |
| 05 | Lista e detalhe | `all_items`, total de agora, consultas fixas |
| 06 | Prévia | Total e `too_large` |
| 07 | Busca por insumo e filtro por grupo | Acha; não acha |
| 08 | Avulsa "todos" com inativo com saldo | Entra |
| 09 | Estoquista cria; empresa B não vê; itens da empresa B não entram | 403; 404; só da empresa |
| 10 | Nenhum insumo | `SELECTION_EMPTY` |
