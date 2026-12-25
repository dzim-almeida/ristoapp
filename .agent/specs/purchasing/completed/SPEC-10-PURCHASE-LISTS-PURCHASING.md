# Purchasing 10 — Listas de compra: cadastro, calendário indicativo, situação e exclusão (e a migração da Onda 3)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Purchasing 01](./SPEC-01-FOUNDATION-PURCHASING.md), [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`pricing`, `PurchaseItemOptionOut`, `SuggestionSource`), [Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) **Revisão 3** (`LastPurchase.quantity_base`) |
| Bloqueia     | [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (origem da compra, nesta migração), [Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) (índices da Visão Geral nesta migração); frontend da Onda 3 |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 10, 11 e 14; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) R-01, R-06, T-01, T-03; calendário da Contagem ([Stock-Count 03](../../stock-count/completed/SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md), `stock_count/services/recurrence.py`); design aprovado (2026-12-19): "Listas de compra 01 a 04" em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md) e [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Revisão 5 (2026-12-23) — Troca de unidade ([Purchasing 20](./SPEC-20-ITEM-REPLACEMENT-PURCHASING.md)):** a primeira instrução das escritas é a trava de vínculos (`hold_item_references`, [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2), antes de qualquer outra trava.

> **Aprovada pelo usuário em 2026-12-19** (recomendações A de Q1 a Q4 e decisões leves da Onda 3).
>
> **Revisão 1 (2026-12-19) — a recorrência virou "Lista de compra":** a recorrência **não gera rascunho**: é uma **lista** salva com insumos e calendário **só indicativo**; "Fazer compra" abre a Nova compra montada ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)). (1) Vocabulário: `purchase_lists`, `purchase_list_items`, `/purchase-lists`, `PURCHASE_LIST_*`; `paused` → `inactive`. (2) **Só os insumos:** sem quantidade, unidade, fardo nem fornecedor na lista; a leitura devolve fornecedor sugerido, última compra e preço de referência. (3) Calendário indicativo: sem `next_occurrence_on`/`last_occurrence_on`/geração; a leitura calcula `next_dates` (até 2) e `due_today` ("Para hoje"). (4) Situação Ativa/Inativa no `PATCH` (sai `PATCH .../status`). (5) Migração enxuta: sem `expired`, `occurrence_on`, `expired_at`; a compra ganha só a **origem** (`source_list_id`, `source_list_name`); a Purchasing 01 não muda. (6) `problem` da linha: `item_inactive` e `supplier_unavailable`. (7) Quantidade zerada só na tela (`REVISOES-ONDA-3.md` §4 item 1).
>
> **Revisão 2 (2026-12-19) — última compra da lista e fornecedores na linha ([Purchasing 15](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md), Q-F1 = B):** sem mudar campo existente nem a migração: (1) `PurchaseListLastOrderOut` (`id`, `code`, `status`, `receiving`, `date`) como `last_purchase` em `PurchaseListRowOut` e `PurchaseListDetailOut`: a compra mais recente com `source_list_id` = a lista, **fora rascunhos**, por `placed_at`; `null` sem nenhuma (só a **última**, sem histórico). (2) `supplier_names` (até 3, distintos, por nome) e `suppliers_count` em `PurchaseListRowOut`: o fornecedor mostrado (D6) dos insumos **sem `problem`**. (3) A leitura da lista lê insumos de todas as listas da página e as leituras em lote do `inventory`, com número **fixo** de consultas (§6.7); `ix_purchases_company_source_list` serve a última compra. (4) Casos 56 a 63.
>
> **Revisão 3 (2026-12-19) — implementação (sem mudar contrato nem migração):** (1) Caso 45 vive em `test_purchase_lists_concurrency.py` (sessões reais) e ganhou `PATCH` × `DELETE` (um vencedor, nunca `500`); apoio novo: `purchase_list_helpers.py` e a fixture `make_purchase_list`. (2) `purchase_list_items` ganhou `ck_purchase_list_items_position_not_negative` (`position >= 0`). (3) Casos 14 e 15 comparam o primeiro segmento do caminho do campo (`weekdays.0` → `weekdays`). (4) Caso 53: `expired` é recusada por `ck_purchases_status_columns` ou `ck_purchases_status_valid`. (5) Insumo de outra empresa no `POST`: `404 ITEM_NOT_FOUND` com `item_ids.{i}` (caso 19). (6) A criação **não trava** a contagem de listas: duas criações simultâneas na 50ª posição podem passar de 50 (limite de conveniência).
>
> **Revisão 4 (2026-12-19):** `PurchaseListItemOut` ganha `projected_balance`, `daily_consumption` e `coverage_days` (nulos sem base de consumo), calculados como na linha do rascunho (`services/line_stock.py`).

## 1. Objetivo

Cadastrar **listas de compra** (R-01): nome, descrição, **calendário indicativo** (diária, semanal, quinzenal, mensal) e os **insumos** que a equipe compra sempre; editar, inativar, reativar e excluir. A lista **não gera nada** ("Para hoje", "Próxima compra"). Por insumo, a leitura mostra o fornecedor que a Nova compra usará, a última compra e o preço de referência. Traz também a **migração única da Onda 3**: tabelas da lista, origem na compra ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md)) e índices da Visão Geral ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md)).

## 2. Escopo

**Dentro:** tabelas `purchase_lists` e `purchase_list_items`; colunas `source_list_id`/`source_list_name` em `purchases` e índices da Onda 3 (§6.3); rotas `GET/POST /purchase-lists`, `GET/PATCH/DELETE /purchase-lists/{list_id}`; calendário puro (`services/purchase_list_calendar.py`); teste de arquitetura sem mudança.

**Fora:** gerar rascunho, expirar, agendador, notificação, horário e responsável (decisão 1 do design; acordo §7); gravar a origem na compra ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md); aqui as colunas existem e nenhuma rota as grava); quantidade, unidade, fardo e fornecedor por insumo na lista (decisão 2 do design); histórico de compras por lista (decisão 4); frequência "personalizada" (D2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/constants.py` | alterar | `DEFAULT_TIMEZONE`, `TIMEZONE_MAX_LENGTH`, `PURCHASE_LISTS_MAX`, `CALENDAR_LOOKAHEAD_DAYS` (§6.1) |
| `backend/src/modules/purchasing/database/model.py` | alterar | Enums `PurchaseListFrequency`, `PurchaseListStatus`; tabelas novas; colunas, `CHECK` e índices de `purchases`, `purchase_items`, `purchase_receipts` (§6.3) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | Leituras e escritas da lista (§6.8) |
| `backend/src/modules/purchasing/routers/purchase_lists.py` | criar | Rotas do §4 |
| `backend/src/modules/purchasing/schemas/purchase_lists.py` | criar | §5 |
| `backend/src/modules/purchasing/services/purchase_list_calendar.py` | criar | Calendário puro (§6.4) |
| `backend/src/modules/purchasing/services/purchase_lists.py` | criar | Criar, editar, excluir (§6.5, §6.6) |
| `backend/src/modules/purchasing/services/purchase_list_reads.py` | criar | Lista e detalhe (§6.7) |
| `backend/src/modules/purchasing/errors.py` | alterar | Fábricas do §4.6 |
| `backend/src/modules/purchasing/README.md` | alterar | Arquivos novos; a lista de compra no propósito |
| `backend/src/main.py` | alterar | `app.include_router(purchasing_purchase_lists_router)` |
| `backend/alembic/versions/<rev>_purchasing_add_purchase_lists.py` | criar | §6.9 (encadeada em `345c6ac08893`) |
| `backend/tests/modules/purchasing/conftest.py` | alterar | `purge_purchasing` apaga `purchase_list_items` e `purchase_lists` **depois** das compras (FK `RESTRICT`) |
| `backend/tests/modules/purchasing/test_purchase_list_calendar.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/purchasing/test_purchase_lists.py` | criar | Casos 13 a 45 |
| `backend/tests/modules/purchasing/test_purchase_list_models.py` | criar | Casos 46 a 53 |
| `backend/tests/modules/purchasing/test_purchase_lists_migration.py` | criar | Casos 54 e 55 (Postgres local) |

Base existente: o `purchasing` **não** importa `stock_count/services/recurrence.py` (só `public.py`): o calendário é copiado (D3; quinzenal a cada 14 dias desde `starts_on`, mensal no último dia quando o mês é mais curto, dias ISO 1 a 7). `LastPurchase` tem `unit_cost`, `received_at`, `supplier_id`; a [Inventory 55 Revisão 3](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) acrescenta `quantity_base` (implementar antes). `pricing.suggest_supplier` e `pricing.reference_price` são reaproveitados. `inventory.delete_item` trata a FK `RESTRICT` como `ITEM_IN_USE`. O teste `test_there_is_no_expired_status_and_deleting_a_purchase_deletes_its_lines` continua valendo. O teste de migração da Purchasing 01 (`d301118bfa41` ↔ `345c6ac08893`) não quebra.

## 4. Contrato da API

Prefixo `/api/v1/purchasing`; `PurchasingContext` (cozinheiro `403 FORBIDDEN_ROLE`, decisão 3). Lista de outra empresa: `404 PURCHASE_LIST_NOT_FOUND`.

- **4.1 `GET /purchase-lists`** — `ListPurchaseListsQuery`: `page`, `page_size`, `status` (`active`, `inactive`), `search` (nome sem acento). Ordem `normalized_name`, `id`. `200 PaginatedResponse[PurchaseListRowOut]`.
- **4.2 `POST /purchase-lists`** — `CreatePurchaseListRequest`; `201 SuccessResponse[PurchaseListDetailOut]`, `status="active"`.
- **4.3 `GET /purchase-lists/{list_id}`** — `200 SuccessResponse[PurchaseListDetailOut]`.
- **4.4 `PATCH /purchase-lists/{list_id}`** — `UpdatePurchaseListRequest`: `expected_updated_at` obrigatório; demais opcionais; `item_ids` é a **lista completa**. `200`. Sem mudança efetiva → `200`, nada gravado. A situação (`status`) muda por aqui, com o mesmo token (inativar e reativar não têm regra própria).
- **4.5 `DELETE /purchase-lists/{list_id}`** — `204`. Apaga a lista e os insumos; as compras feitas a partir dela ficam, com a cópia do nome (§6.6).

### 4.6. Erros

| Código | Status | `field` | Quando | Rotas |
|--------|--------|---------|--------|-------|
| `PURCHASE_LIST_NOT_FOUND` (novo) | `404` | — | Inexistente ou de outra empresa | detalhe, editar, excluir |
| `PURCHASE_LIST_NAME_TAKEN` (novo) | `409` | `name` | Outra lista da empresa com o mesmo nome normalizado | cadastrar, editar |
| `PURCHASE_LIST_CHANGED` (novo) | `409` | — | `expected_updated_at` diferente do atual | editar |
| `PURCHASE_LIST_LIMIT_REACHED` (novo) | `409` | — | A empresa já tem `PURCHASE_LISTS_MAX` listas | cadastrar |
| `PURCHASE_LIST_STARTS_IN_PAST` (novo) | `422` | `starts_on` | `starts_on` antes de hoje (fuso da lista), ao cadastrar ou mudar a data | cadastrar, editar |
| `ITEM_NOT_FOUND` | `404` | `item_ids.{i}` | Insumo inexistente ou de outra empresa | cadastrar, editar (com `item_ids`) |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | `409` | `item_ids.{i}` | Insumo produzido | idem |
| `ITEM_INACTIVE` | `409` | `item_ids.{i}` | Insumo inativo ao cadastrar ou ao **entrar** na lista | idem |
| `VALIDATION_ERROR` | `422` | caminho | Formato (§5): nome, sem insumos, mais de 100, insumo repetido, calendário incoerente (`weekdays`, `month_day`) | cadastrar, editar |

Os erros de insumo têm o texto da Purchasing 02 §4.8. Insumo que **já estava** na lista e ficou inativo **não** recusa o `PATCH` (a leitura avisa, §6.7). Mensagens novas: `PURCHASE_LIST_NOT_FOUND` "Lista de compra não encontrada."; `PURCHASE_LIST_NAME_TAKEN` "Já existe uma lista de compra com este nome."; `PURCHASE_LIST_CHANGED` "Esta lista foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças."; `PURCHASE_LIST_LIMIT_REACHED` "Limite de 50 listas de compra atingido. Exclua uma lista antes de cadastrar outra."; `PURCHASE_LIST_STARTS_IN_PAST` "A data de início não pode ser anterior a hoje."

## 5. Schemas (`schemas/purchase_lists.py`)

`PurchaseListFrequency` e `PurchaseListStatus` moram no `database/model.py` e o schema os reexporta. Requisições com `extra="forbid"`.

- `PurchaseListFrequency`: `daily`; `weekly` (`weekdays` ISO 1 a 7, ao menos um); `biweekly` (a cada 14 dias desde `starts_on`); `monthly` (`month_day` 1 a 31; último dia se o mês é mais curto). `PurchaseListStatus`: `active`, `inactive`. `Weekday` 1..7; `MonthDay` 1..31; `PurchaseListName = PurchaseName` (2 a 120 após strip).
- `CreatePurchaseListRequest`: `name`; `description | None` (vazio → `None`); `frequency`; `weekdays | None` (só semanal, distintos, gravados ascendentes); `month_day | None` (só mensal); `starts_on | None` (padrão hoje no fuso da lista; nunca antes de hoje); `item_ids` (1 a 100, cada um uma vez; a ordem é a posição). Validador de coerência do calendário (como `calendar_problem` da Contagem) → 422 com `field` `weekdays|month_day`.
- `UpdatePurchaseListRequest`: `expected_updated_at`; `name`, `frequency`, `starts_on`, `status`, `item_ids` (null explícito → 422); `description` (null explícito limpa; ausente mantém); `weekdays`, `month_day`; `item_ids` é a lista completa (1 a 100, distintos). Ao vir `frequency`, `weekdays` ou `month_day`, o calendário resultante (corpo sobre o gravado) é conferido no service com a mesma regra → `422 VALIDATION_ERROR` com o campo.
- `ListPurchaseListsQuery(PaginationParams)`: `status | None`, `search | None`.
- `PurchaseListLineProblem`: `item_inactive` ("Insumo inativo: não entra na compra"), `supplier_unavailable` ("Fornecedor inativo: entra sem fornecedor"; desvinculado ou inativo).
- `PurchaseListLastPurchaseOut`: `quantity_display` (da última Entrada, unidade de exibição, 3 casas), `unit_price` (R$/unidade de exibição, 4), `date` (`received_at`).
- `PurchaseListItemOut`: `id`, `position`, `item: ItemRefOut` (lido agora do estoque; a lista é modelo, não cópia congelada), `category`, `balance` (3 casas), `packages` (ativos, por nome), `supplier: OrderSupplierOut | None` (o mostrado: último fornecedor ou o vínculo mais barato, D6), `supplier_source | None` (`last_purchase` | `lowest_price` | `only_link`), `reference_price | None` (agora, 4 casas), `reference_source | None`, `last_purchase | None` (`None` se nunca comprado), `problem | None`; e, pela Revisão 4, `projected_balance`, `daily_consumption`, `coverage_days`.
- `PurchaseListLastOrderOut` (Revisão 2): `id`, `code` ("CP-0041"), `status` (`placed` | `completed` | `cancelled`), `receiving`, `date` (`placed_at`).
- `PurchaseListDetailOut`: `id`, `name`, `description | None`, `frequency`, `weekdays | None`, `month_day | None`, `starts_on`, `timezone` ("America/Sao_Paulo", D4), `status`, `next_dates` (até 2 datas, hoje incluso quando for uma; `[]` se inativa, D5), `due_today` (ativa e hoje é data da lista), `items_count`, `items_with_problem`, `last_purchase: PurchaseListLastOrderOut | None`, `created_at`, `created_by_name`, `updated_at` (token do PATCH), `updated_by_name`, `items` (por posição).
- `PurchaseListRowOut`: `id`, `name`, `frequency`, `weekdays`, `month_day`, `status`, `next_dates`, `due_today`, `items_count`, `last_purchase`, `supplier_names` (distintos, por nome, ≤ 3; fornecedores dos insumos sem `problem`), `suppliers_count`, `updated_at`.

`ItemRefOut`, `PackageRefOut`, `OrderSupplierOut`, `PurchaseDisplayStatus`, `PurchaseName`, `PurchaseDescription`, `SuggestionSource`, `ReferenceSource` vêm de `schemas/purchases.py`, `services/pricing.py` e do model.

## 6. Especificação técnica

### 6.1. `constants.py`

`DEFAULT_TIMEZONE = "America/Sao_Paulo"` (D4); `TIMEZONE_MAX_LENGTH = 40`; `PURCHASE_LISTS_MAX = 50` por empresa (D7); `PURCHASE_LIST_ITEMS_MAX = 100`; `CALENDAR_LOOKAHEAD_DAYS = 400`.

### 6.2. Enums

`PurchaseListFrequency` e `PurchaseListStatus` (§5). `PurchaseStatus` **não muda** (sem `expired`).

### 6.3. Tabelas, colunas e índices

**`purchase_lists`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): `name`, `normalized_name` `String(120)` (`UNIQUE (company_id, normalized_name)` = `uq_purchase_lists_company_name`); `description String(500)`; `frequency String(10)`; `weekdays ARRAY(SmallInteger)` (só semanal, 1 a 7, sem repetição); `month_day SmallInteger` (só mensal, 1 a 31); `starts_on Date`; `timezone String(40)` (`server_default 'America/Sao_Paulo'`); `status String(10)` (padrão `active`); `created_by_name`, `updated_by_name` `String(150)`. Constraints: `UNIQUE (company_id, id)` (`uq_purchase_lists_company_id`); `ck_..._name_not_blank`, `ck_..._frequency_valid`, `ck_..._status_valid`, `ck_..._weekdays_match`, `ck_..._month_day_match` (os da rotina da Contagem). Índice `ix_purchase_lists_company_status (company_id, status)`. **Sem** `next_occurrence_on`/`last_occurrence_on` (D5).

**`purchase_list_items`** (`UUIDPrimaryKeyMixin`, `TenantMixin`): `list_id` (FK composta → `purchase_lists` `ON DELETE CASCADE`); `position Integer` (`UNIQUE (list_id, position)`; `position >= 0`); `item_id` (FK composta → `inventory_items` `RESTRICT`; `UNIQUE (list_id, item_id)`). Índice `ix_purchase_list_items_company_item (company_id, item_id)`. Sem quantidade, unidade, fardo, fornecedor nem preço.

**`purchases`** — colunas novas opcionais (compras da Onda 2 ficam `NULL`): `source_list_id` (FK composta `(company_id, source_list_id)` → `purchase_lists` `RESTRICT`; excluir a lista limpa a coluna antes, §6.6); `source_list_name String(120)` (cópia do nome na criação). `ck_purchases_source_list_copy`: `source_list_id IS NULL OR source_list_name IS NOT NULL`. Índices: parcial `ix_purchases_company_source_list (company_id, source_list_id) WHERE source_list_id IS NOT NULL`; `ix_purchases_company_placed (company_id, placed_at) WHERE placed_at IS NOT NULL` ([Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) §6.2).

**`purchase_items`** — `ix_purchase_items_company_supplier (company_id, supplier_id) WHERE supplier_id IS NOT NULL` (12 §6.2). **`purchase_receipts`** — `ix_purchase_receipts_company_active_received (company_id, received_at) WHERE status = 'active'` (12 §6.3). FKs para outro módulo pelo nome em string; nenhum import do `inventory` no model.

### 6.4. Calendário (`purchase_list_calendar.py`, funções puras)

Cópia da regra da Contagem, sem banco: `occurrences(*, frequency, starts_on, weekdays, month_day, date_from, date_to)` (datas esperadas em `[date_from, date_to]`, nunca antes de `starts_on`, ascendentes); `next_dates(..., on_or_after, count=2)` (as primeiras `count` datas `>= max(on_or_after, starts_on)`, dentro de `CALENDAR_LOOKAHEAD_DAYS`); `local_today(timezone, now=None)`.

**Leitura:** `today = local_today(list.timezone, now)` (`now` lido uma vez por requisição); `next_dates = [] se status = inactive, senão next_dates(on_or_after=today, count=2)`; `due_today = bool(next_dates) and next_dates[0] == today`. O dia vira à meia-noite do fuso da lista (D4). Nada depende dessas datas (D5).

### 6.5. Cadastrar e editar

- **Cadastrar:** `count_lists >= PURCHASE_LISTS_MAX` → `PURCHASE_LIST_LIMIT_REACHED` → `starts_on` (padrão hoje) antes de hoje → `PURCHASE_LIST_STARTS_IN_PAST` → confere os insumos em lote (`get_stock_items`; para no primeiro erro: `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE`, `item_ids.{i}`) → grava lista (`active`, `created_by_name = updated_by_name = ctx.name`) e insumos (`position` = índice) → `commit`. Nome repetido: `IntegrityError` em `uq_purchase_lists_company_name` → `409 PURCHASE_LIST_NAME_TAKEN` (em `begin_nested`).
- **Editar:** trava (`FOR NO KEY UPDATE` + `populate_existing`) → `404` → `PURCHASE_LIST_CHANGED` → aplica nome, descrição, calendário e situação (incoerente → `422`; `starts_on` para antes de hoje → `PURCHASE_LIST_STARTS_IN_PAST`) → se `item_ids` mudou, confere **só os que entram** e troca as linhas → se algo mudou: `updated_at = now`, `updated_by_name = ctx.name` → `commit`. Nada gera, expira nem avisa.

### 6.6. Excluir

Trava a lista com **`FOR UPDATE`** (conflita com o `FOR KEY SHARE` da criação da compra, Purchasing 11 §6.1) + `populate_existing` → `404` → `UPDATE purchases SET source_list_id = NULL WHERE company_id = ctx.company_id AND source_list_id = :id` (`source_list_name` fica) → apaga a lista (insumos pela cascata) → `commit`. Log `purchase_list_deleted`.

### 6.7. Leituras (`purchase_list_reads`)

- **Detalhe:** lista + insumos (duas consultas) + leituras em lote do `inventory` (`get_stock_items`, `get_item_packages`, `get_item_supplier_links`, `get_last_purchases`, `get_supplier_summaries`): número fixo para 1 ou 100 insumos.
- **Fornecedor mostrado e referência (D6):** (1) o **fornecedor da última compra** (`LastPurchase.supplier_id`), com `supplier_source = last_purchase`, mesmo inativo ou desvinculado; (2) sem última compra com fornecedor, o **vinculado ativo de menor preço** (`lowest_price`, ou `only_link` sem preço); (3) `reference_price`: preço do vínculo do fornecedor mostrado se ativo e vinculado (`reference_source = supplier`); senão o custo da última compra (`last_purchase`); senão `None`; (4) `last_purchase`: `quantity_display = to_display(LastPurchase.quantity_base, unit)`, `unit_price = display_price(unit_cost)`, `date = received_at`; `None` se nunca comprado.
- **`problem`**, na ordem: inativo ou produzido → `item_inactive`; fornecedor mostrado inativo ou sem vínculo ativo → `supplier_unavailable`; senão `None` (o que "Fazer compra" fará com a linha, Purchasing 11 §6.2).
- **Lista:** consultas fixas e iguais para 1 ou 20 listas (caso 44): página + `count` + insumos de todas as listas da página + leituras do `inventory` uma vez + última compra. `next_dates` e `due_today` do calendário puro.
- **Última compra da lista (Revisão 2):** `DISTINCT ON (source_list_id)` em `purchases` com `company_id`, `source_list_id IN (...)`, `status <> 'draft'`, ordem `source_list_id, placed_at DESC, id DESC`, `receiving` por `EXISTS` de linha `received`; usa `ix_purchases_company_source_list`.
- **Fornecedores da linha (Revisão 2):** só insumos sem `problem`; `supplier_names` = até 3 nomes distintos por nome normalizado; `suppliers_count` = total distinto.

### 6.8. Repository, 6.9. Migração, 6.10. Logs

- **6.8 Repository:** `get_purchase_list(..., lock=False)`, `get_purchase_list_items`, `count_purchase_lists`, `add_purchase_list`, `add_purchase_list_items`, `replace_purchase_list_items` (apaga, `flush`, insere), `delete_purchase_list`, `detach_list_purchases`, `list_purchase_lists` (página + `count`), `list_item_counts`; todos com `company_id` no `where`; sem `commit`.
- **6.9 Migração** (`purchasing: add purchase lists`): `upgrade()` cria as duas tabelas; em `purchases` adiciona as colunas, `CHECK`, FK composta e índices; cria os índices de `purchase_items` e `purchase_receipts`; compras da Onda 2 ficam com colunas nulas; **nenhum `CHECK` existente muda**. `downgrade()` inverte na ordem inversa e **apaga todas as listas** e a origem das compras (as compras ficam); pedir confirmação antes (`AGENT.md` §6.2). Encadeada em `345c6ac08893`; gerada por `autogenerate` e revista à mão (`CHECK`s e índices parciais); validada no Postgres local, `downgrade` provado por diff de schema (`_shared/2026-12-04`).
- **6.10 Logs:** `purchase_list_created`, `..._updated`, `..._deleted` (`list_id`, nº de insumos); nunca nome, valores ou descrição.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A lista guarda **só o insumo**; fornecedor, última compra e preço vêm da leitura (decisão 2 do design) |
| D2 | Calendário diário, semanal, quinzenal e mensal, sem horário (o da Contagem; só indicativo); "Personalizada" fora |
| D3 | Calendário copiado em `purchase_list_calendar.py`, sem importar o `stock_count` (`backend-architecture.md` §4.1) |
| D4 | Fuso `America/Sao_Paulo` gravado na lista, sem edição; o dia vira à meia-noite local |
| D5 | Datas **calculadas na leitura**, nada gravado; lista Inativa não tem próximas datas |
| D6 | Fornecedor mostrado = o da última compra, mesmo indisponível; sem histórico, o vinculado de menor preço (difere do `suggest_supplier`, que pula o indisponível: o aviso `supplier_unavailable` precisa dizer qual sumiu) |
| D7 | Até 50 listas por empresa, 100 insumos cada; nome único na empresa |
| D8 | Excluir apaga a lista; as compras feitas a partir dela ficam, com o nome copiado (T-02) |
| D9 | `starts_on` não pode ser antes de hoje |
| D10 | Insumo inativado depois de entrar na lista não recusa o `PATCH`; a leitura avisa |
| D11 | Situação no `PATCH` com `expected_updated_at` (sem rota `/status`) |

## 8. Ajustes em outras specs e docs (ao concluir)

[Inventory 55](../../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) Revisão 3 (`LastPurchase.quantity_base`; implementar **antes**); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (nota: origem em `PurchaseOut`, `PurchaseListOut`, `CreatePurchaseRequest`); `rules/backend-architecture.md` §4 sem mudança; `SUMMARY.md`, `CHANGELOG.md`, `README.md` do módulo; [índice](../README.md).

## 9. Critérios de aceite

- [x] Calendário puro com os mesmos resultados da Contagem para as quatro frequências, perto da meia-noite local e no fim do mês (casos 01 a 12).
- [x] Cadastrar, editar, inativar, reativar e excluir com as regras e recusas do §4 (casos 13 a 40).
- [x] `next_dates` e `due_today` coerentes com o §6.4 em toda leitura (casos 17, 18, 29, 30).
- [x] Leitura com fornecedor, última compra, referência e `problem` como no §6.7 (casos 32 a 38).
- [x] Cozinheiro `403`; outra empresa `404` em toda rota; nenhuma leitura vaza dado de outra empresa (casos 42, 43).
- [x] Número fixo de consultas no detalhe e na lista (caso 44); concorrência sem `500` (caso 45).
- [x] Constraints novas barram os estados inválidos (casos 46 a 53); migração sobe e desce, `alembic check` limpo (casos 54 e 55).
- [x] Revisão 2: `last_purchase` na lista e no detalhe, `supplier_names` e `suppliers_count` na lista, com número fixo de consultas (casos 56 a 63).
- [x] Suíte completa do backend verde, sem mexer no caso 06 da Purchasing 01.

## 10. Casos de teste

### `test_purchase_list_calendar.py` (funções puras)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Diária de 01/12 a 05/12 (`occurrences`) | 5 datas |
| 02 | Semanal seg e qui, `starts_on` quarta | Primeira data quinta |
| 03 | Quinzenal desde 01/12 | 01/12, 15/12, 29/12 |
| 04 | Mensal dia 31 em fevereiro de 2027; em abril | 28/02/2027; 30/04 |
| 05 | Mensal dia 15 com `starts_on` 20/12 | Primeira 15/01 |
| 06 | `next_dates` com `on_or_after` numa data da lista | A própria data primeiro |
| 07 | `next_dates` com `count=2` | Duas datas, ascendentes e distintas |
| 08 | `local_today` às 23:30 de 21/12 em São Paulo (02:30 UTC de 22/12) | 21/12 |
| 09 | `local_today` às 00:10 de 22/12 em São Paulo (03:10 UTC) | 22/12 |
| 10 | Semanal sem dias; mensal sem dia | `ValueError` |
| 11 | Mensal dia 29 em ano bissexto (2028) e não bissexto | 29/02/2028; 28/02/2027 |
| 12 | `next_dates` sempre acha as duas datas em 400 dias para cada frequência | Sem exceção |

### `test_purchase_lists.py`

| # | Caso | Esperado |
|---|------|----------|
| 13 | `POST /purchase-lists` semanal (seg, qui) com 2 insumos | `201`; `status="active"`, `weekdays=[1,4]`, `next_dates` com 2 datas seg ou qui ≥ hoje |
| 14 | Nome com 1 caractere, 121, só espaços; sem insumos; 101; insumo repetido | `422 VALIDATION_ERROR` com o campo |
| 15 | Semanal sem `weekdays`; diária com `weekdays`; mensal sem `month_day`; `month_day=32`; `weekdays=[0]` ou repetido | `422`, `field=weekdays` ou `month_day` |
| 16 | `starts_on` ontem | `422 PURCHASE_LIST_STARTS_IN_PAST`, `field=starts_on` |
| 17 | Diária cadastrada hoje sem `starts_on` | `starts_on` = hoje; `next_dates = [hoje, amanhã]`; `due_today=true` |
| 18 | Mensal dia 10 cadastrada em 15/12 | `next_dates = [10/01, 10/02]`; `due_today=false` |
| 19 | Insumo da empresa B; inativo; semi-preparado | `404 ITEM_NOT_FOUND`; `409 ITEM_INACTIVE`; `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `field=item_ids.{i}`; nada gravado |
| 20 | Insumos em ordem 3, 1, 2 | `position` 0, 1, 2 na ordem enviada |
| 21 | Mesmo nome (com outra caixa e acento) de outra lista | `409 PURCHASE_LIST_NAME_TAKEN`, `field=name`; nada gravado |
| 22 | Mesmo nome numa empresa B | Aceito |
| 23 | 51ª lista | `409 PURCHASE_LIST_LIMIT_REACHED` |
| 24 | `PATCH` só com o nome | `200`; `updated_at` e `updated_by_name` mudam; calendário igual |
| 25 | `PATCH` igual ao gravado | `200`; `updated_at` igual |
| 26 | `PATCH` com `expected_updated_at` velho | `409 PURCHASE_LIST_CHANGED` |
| 27 | `PATCH` trocando semanal por mensal dia 5 | `weekdays=null`, `month_day=5`, `next_dates` recalculadas |
| 28 | `PATCH` com `frequency=weekly` sem `weekdays` numa mensal | `422`, `field=weekdays` |
| 29 | `PATCH` com `status="inactive"` | `status="inactive"`, `next_dates=[]`, `due_today=false`; mesmo status de novo: `200`, nada gravado |
| 30 | `PATCH` com `status="active"` depois de dias inativa | `next_dates` a partir de hoje (nada se recupera) |
| 31 | `PATCH` com `item_ids` (troca, inclui, remove, reordena) | Insumos iguais à lista; `position` 0..n |
| 32 | Detalhe de insumo com última compra do fornecedor F (ativo e vinculado, preço R$ 32,90/kg) | `supplier=F`, `supplier_source="last_purchase"`, `reference_price="32.9000"`, `reference_source="supplier"`; `last_purchase` com `quantity_display`, `unit_price` e `date` |
| 33 | Insumo sem última compra, com dois vínculos de preços diferentes | `supplier` = o de menor preço; `supplier_source="lowest_price"` |
| 34 | Fornecedor da última compra inativado | `supplier.is_active=false` (ainda mostrado), `problem="supplier_unavailable"`, `reference_source="last_purchase"` |
| 35 | Fornecedor da última compra desvinculado do insumo | O mesmo do caso 34 |
| 36 | Detalhe depois de inativar o insumo de uma linha | `problem="item_inactive"`; `items_with_problem=1`; o `PATCH` da lista continua aceito |
| 37 | Insumo nunca comprado, com um vínculo sem preço | `last_purchase=null`; `supplier_source="only_link"`; `reference_price=null` |
| 38 | Insumo com fardos ativas e uma inativa | `packages` só as ativas, por nome |
| 39 | Excluir uma lista sem compra feita a partir dela | `204`; detalhe `404`; insumos apagados |
| 40 | Excluir uma lista com duas compras feitas a partir dela | `204`; as compras ficam com `source_list_id=null` e `source_list_name` |
| 41 | Lista com filtro `status`, busca sem acento e paginação | Ordem por nome; `items_count`; `next_dates` e `due_today` |
| 42 | Cozinheiro em cada rota | `403 FORBIDDEN_ROLE` |
| 43 | Lista da empresa B em detalhe, `PATCH` e `DELETE` | `404 PURCHASE_LIST_NOT_FOUND` |
| 44 | Detalhe com 1 e 100 insumos; lista com 1 e 20 listas | Mesmo número de consultas |
| 45 | Dois `PATCH` com o mesmo token (`committed_company`) | Um `200`, outro `409 PURCHASE_LIST_CHANGED`; nunca `500` |

### `test_purchase_list_models.py`

| # | Caso | Esperado |
|---|------|----------|
| 46 | Semanal sem `weekdays`; mensal com `month_day=0` | `IntegrityError` |
| 47 | `status` ou `frequency` fora dos valores | `IntegrityError` |
| 48 | Insumo da empresa B numa lista da A | `IntegrityError` (FK composta) |
| 49 | Mesmo insumo duas vezes na mesma lista; mesma `position` | `IntegrityError` |
| 50 | Compra com `source_list_id` e sem `source_list_name` | `IntegrityError` (`ck_purchases_source_list_copy`) |
| 51 | Compra da empresa A com `source_list_id` de uma lista da B | `IntegrityError` (FK composta) |
| 52 | Apagar a lista com compra apontando para ela | `IntegrityError` (`RESTRICT`); depois de limpar `source_list_id`, apaga |
| 53 | Compra com `status='expired'` | `IntegrityError` (o `CHECK` da Purchasing 01 continua; o caso 06 dela não muda) |

### `test_purchase_lists_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 54 | `upgrade` a partir de `345c6ac08893` com compras da Onda 2 gravadas | Tabelas, colunas, constraints e índices do §6.3; as compras antigas intactas |
| 55 | `downgrade` com uma lista e uma compra com origem | Tabelas removidas, compra mantida sem origem, schema igual ao de `345c6ac08893` (diff) |

### `test_purchase_lists.py` — Revisão 2 (última compra da lista e fornecedores)

| # | Caso | Esperado |
|---|------|----------|
| 56 | Lista sem compra feita a partir dela | `last_purchase=null` na lista e no detalhe |
| 57 | Duas compras feitas com a lista (Concluída em 12/12, Feita em 18/12) e um rascunho mais novo | `last_purchase` = a Feita de 18/12 (o rascunho não conta) |
| 58 | A última é Feita com um insumo recebido | `status="placed"`, `receiving=true` |
| 59 | A última é Cancelada | Aparece, `status="cancelled"` |
| 60 | Compra mais nova feita com outra lista da mesma empresa; compra da empresa B com uma lista dela | Nenhuma das duas vira a `last_purchase` da lista |
| 61 | Lista com 3 insumos: dois do fornecedor A (última compra), um com fornecedor inativo | `supplier_names=["A"]`, `suppliers_count=1` (o inativo não entra) |
| 62 | Lista com insumos de 5 fornecedores | 3 nomes por ordem alfabética, `suppliers_count=5` |
| 63 | Lista com 1 e 20 listas, cada uma com até 100 insumos | Mesmo número de consultas (com a última compra e as leituras do `inventory`) |

> **Verificação do `downgrade` (2026-12-19, com autorização do usuário, só bancos locais):** casos 54 e 55 passam no banco de rascunho; `downgrade -1` no `ristoapp_dev` deixa o `pg_dump --schema-only` idêntico ao de um banco levado até `345c6ac08893`; `upgrade head` e `alembic check` limpos depois.
