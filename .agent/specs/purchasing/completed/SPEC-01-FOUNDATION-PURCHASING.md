# Purchasing 01 — Fundação do módulo: compra, itens, entregas, recebimentos e código `CP-NNNN`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`uq_suppliers_company_id`), [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`uq_inventory_items_company_id`), [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (origem `purchasing` no livro) |
| Bloqueia     | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md), [03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md), [04](./SPEC-04-RECEIPTS-PURCHASING.md) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 4, 5, 10, 12, 13, 15, 16, 17 e 18; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) §10, T-01, T-02, §12. Sem tela |

> **Q3′ A (2026-12-18):** rascunho sem prazo. Saem `expires_at` (coluna, `CHECK`, índice) e `DRAFT_TTL`; rascunho descartado é apagado (linhas em cascata). Decisão 13 do acordo marcada **(corrigido)**.
>
> **Revisão 1 (2026-12-18) — Compra e Pedido; entrega por fornecedor:** "Pedido" (`PD-NNNN`, `purchase_orders*`) vira **compra** (`CP-NNNN`; `purchases`, `purchase_items`, `purchase_receipts`, `purchase_counters`); **Pedido** passa a ser o grupo de um fornecedor dentro da compra, **derivado** das linhas, sem tabela nem código. Nova tabela `purchase_deliveries` (entrega de fornecedor: várias linhas numa ação, com data, hora e quem recebeu; o que "não veio" fica pendente para a próxima): cada recebimento aponta para a entrega (`delivery_id`) e cada linha pendente guarda a entrega em que "não veio" (`missed_delivery_id`). Ficam como estavam: status, contador e constraints de unidade/fardo, cópia, preço de referência e a unicidade de um recebimento ativo por item.

## 1. Objetivo

Criar o módulo `purchasing` no backend: estrutura do monolito modular, papéis, erros, as cinco tabelas (compra, item, entrega, recebimento, contador) com as constraints dos status (decisão 12), o código `CP-NNNN` por empresa (decisão 10) e a migração. Sem rotas (vêm nas Purchasing 02 a 04).

## 2. Escopo

**Dentro:** pastas e arquivos de `backend/src/modules/purchasing/` (`README.md`, `public.py` vazio, `constants.py`, `dependencies.py`, `errors.py`, `database/model.py`, `database/repository.py` com o contador); tabelas `purchases`, `purchase_items`, `purchase_deliveries`, `purchase_receipts`, `purchase_counters` (FKs compostas para `inventory_items` e `suppliers`, simples para `stock_movements`); registro no `alembic/env.py` e migração; teste de arquitetura; `CODEMAP.md` e linha do `AGENT.md` §1.

**Fora:** rotas e regras de compra, rascunho e descarte ([Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md)); insumos importantes ([03](./SPEC-03-RECOMMENDATIONS-PURCHASING.md)); recebimento, cancelamento e correção ([04](./SPEC-04-RECEIPTS-PURCHASING.md)); status `expired` e colunas de recorrência (Onda 3; na Onda 2 não existe "Expirado").

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/__init__.py`, `database/__init__.py` | criar | Marcam o pacote |
| `backend/src/modules/purchasing/README.md` | criar | Contrato da pasta (`@/tools/README.md`) |
| `backend/src/modules/purchasing/public.py` | criar | `__all__: list[str] = []` |
| `backend/src/modules/purchasing/constants.py` | criar | §6.1 |
| `backend/src/modules/purchasing/dependencies.py` | criar | `PurchasingContext` (admin e estoquista), §6.2 |
| `backend/src/modules/purchasing/errors.py` | criar | `forbidden_role` (403 dentro do service); as outras fábricas entram com as specs que as usam |
| `backend/src/modules/purchasing/database/model.py` | criar | Enums e as cinco tabelas (§6.3) |
| `backend/src/modules/purchasing/database/repository.py` | criar | `next_code_number` (§6.4) |
| `backend/alembic/env.py` | alterar | `import src.modules.purchasing.database.model  # noqa: F401` |
| `backend/alembic/versions/<rev>_purchasing_create_purchases.py` | criar | §6.5 |
| `backend/tests/test_architecture.py` | alterar | `PURCHASING_PUBLIC_API = set()`; teste "sem model do ORM" |
| `backend/tests/modules/purchasing/conftest.py` | criar | Fixtures e `purge_purchasing(session, company_id)` (apaga recebimentos, entregas, itens, compras e contador antes do `purge_company` do `inventory`, por causa das FKs `RESTRICT`) |
| `backend/tests/modules/purchasing/test_purchasing_models.py` | criar | Casos 01 a 14 e 17 a 22 |
| `backend/tests/modules/purchasing/test_purchasing_migration.py` | criar | Casos 15 e 16 (Postgres local) |
| `.agent/CODEMAP.md` | alterar | Linha do `purchasing`; "Depende de: `auth`, `inventory`, `stock-count`" |
| `.agent/AGENT.md` | alterar | §1, linha do `purchasing`: "Em implementação (Onda 2)" |

## 4. Contrato da API

Nenhuma rota. Prefixo reservado: `/api/v1/purchasing`.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. `constants.py`

`CODE_PREFIX = "CP-"`; `CODE_MIN_DIGITS = 4` (CP-0001 … CP-9999, CP-10000; por empresa, nunca reutilizado); `PURCHASE_NAME_MAX_LENGTH = 120`; `PURCHASE_NAME_MIN_LENGTH = 2`; `PURCHASE_DESCRIPTION_MAX_LENGTH = 500`; `PURCHASE_ITEMS_MAX = 100` (linhas por compra, mesmo teto do `page_size`); `REASON_MIN_LENGTH = 10` e `REASON_MAX_LENGTH = 500` (cancelar, cancelar recebimento, correção); `ACTOR_NAME_MAX_LENGTH = 150`; `ITEM_NAME_MAX_LENGTH = 120`; `ITEM_SKU_MAX_LENGTH = 40`; `PACKAGE_NAME_MAX_LENGTH = 60`; `SUPPLIER_NAME_MAX_LENGTH = 120`; `MOVEMENT_CODE_MAX_LENGTH = 20`; `format_code(number) -> f"CP-{number:04d}"`. Os tamanhos copiados do `inventory` são conferidos contra `inventory/constants.py` (a cópia não pode ser menor).

### 6.2. Papéis

`PurchasingContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]` (decisão 3; cozinheiro `403 FORBIDDEN_ROLE`). Rotas só do admin usam `AdminContext` do `auth.public`. `errors.forbidden_role()`: `403 FORBIDDEN_ROLE` com o texto do `auth`, para regra de papel que depende do estado (Purchasing 04).

### 6.3. Models (`database/model.py`)

Enums: `PurchaseStatus` (`draft`, `placed`, `completed`, `cancelled`; sem `expired` na Onda 2); `PurchaseItemStatus` (`pending`, `received`, `cancelled`); `ReferenceSource` (`supplier`, `last_purchase`); `ReceiptStatus` (`active`, `reversed`). Enums com `_values(...)` no `CHECK`. FKs para tabelas de outro módulo pelo nome em string; nenhum import do `inventory` no model.

**`purchases`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): `code_number Integer` (`UNIQUE (company_id, code_number)`); `name String(120)` obrigatório; `normalized_name String(120)` (`inventory.public.normalize_name`, busca sem acento); `description String(500)` opcional; `status String(12)`; `created_by_name String(150)`; `placed_at`, `placed_by`, `placed_by_name`; `estimated_total Numeric(14,2)` (congelado ao confirmar, P-05; `NULL` no rascunho); `completed_at`; `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason` (decisão 18).
- `UNIQUE (company_id, id)` (`uq_purchases_company_id`, alvo das FKs internas); `ck_purchases_status_valid`; `ck_purchases_name_not_blank`.
- `ck_purchases_status_columns`: `draft` → `placed_*`, `completed_at`, `cancelled_*` nulos; `placed` → `placed_*` e `estimated_total` preenchidos, `completed_at` e `cancelled_*` nulos; `completed` → `placed_*` e `completed_at` preenchidos, `cancelled_*` nulos; `cancelled` → os quatro `cancelled_*` preenchidos (de Feito ou Concluído; rascunho não se cancela, é descartado).
- Índices `ix_purchases_company_status_created (company_id, status, created_at)` e `ix_purchases_company_created (company_id, created_at)`; busca por nome com `normalized_name ILIKE` na empresa, sem índice de texto.

**`purchase_items`** (`UUIDPrimaryKeyMixin`, `TenantMixin`; sem `TimestampMixin`): `purchase_id` (FK composta `(company_id, purchase_id)` → `purchases` `ON DELETE CASCADE`); `position Integer` (`UNIQUE (purchase_id, position)`); `item_id` (FK composta → `inventory_items (company_id, id)` `RESTRICT`; `UNIQUE (purchase_id, item_id)`); `item_name String(120)`, `item_sku String(40)`, `unit String(2)`, `base_unit String(2)` (cópias, T-02); `quantity Numeric(12,3)`; `input_unit String(2)` **ou** `package_id UUID`, `package_name String(60)`, `package_factor Numeric(20,4)` (fardo copiado; `package_id` opaco, sem FK); `quantity_base Numeric(20,4)`; `supplier_id` opcional (FK composta → `suppliers` `RESTRICT`) e `supplier_name String(120)` (cópia); `reference_price Numeric(20,8)` (R$ por unidade-base, decisão 11), `reference_source String(20)` (`ReferenceSource`), `estimated_total Numeric(14,2)` (`quantity_base × reference_price`); `status String(10)` (`PurchaseItemStatus`, padrão `pending`); `missed_delivery_id` opcional (entrega em que "não veio"; FK composta → `purchase_deliveries` `RESTRICT`; só em `pending`; limpo ao receber); `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason` (recebimento estornado, decisão 16, ou compra concluída com o item pendente, Purchasing 04).
- Constraints: `UNIQUE (company_id, id)`; `ck_..._unit_or_package` (`(input_unit IS NULL) <> (package_id IS NULL)`; `package_name`/`package_factor` juntos com `package_id`); `ck_..._quantity_positive`; `ck_..._supplier_name` (`(supplier_id IS NULL) = (supplier_name IS NULL)`); `ck_..._reference` (os três campos de referência todos nulos ou todos preenchidos); `ck_..._status_valid`; `ck_..._cancel_columns` (`cancelled` ⇔ os quatro `cancelled_*` preenchidos); `ck_..._missed_pending` (`missed_delivery_id IS NULL OR status = 'pending'`); índice `(company_id, item_id)`.

**`purchase_deliveries`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): `purchase_id` (FK composta → `purchases` `RESTRICT`: compra com entrega não se descarta); `supplier_id` opcional (`NULL` = "Sem fornecedor"; FK composta → `suppliers` `RESTRICT`) e `supplier_name String(120)` (`ck_..._supplier_name`: `(supplier_id IS NULL) = (supplier_name IS NULL)`); `received_at` (data do fato das Entradas); `received_by_name String(150)`. `UNIQUE (company_id, id)` (`uq_purchase_deliveries_company_id`, alvo das FKs de item e recebimento); índice `(company_id, purchase_id)`. Sem status: só existe com pelo menos uma Entrada gravada (Purchasing 04).

**`purchase_receipts`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): o aceite de um item numa entrega (decisão 15) e a Entrada dele. `purchase_id` (FK composta → `purchases` `RESTRICT`); `purchase_item_id` (FK composta → `purchase_items` `RESTRICT`); `delivery_id` obrigatório (FK composta → `purchase_deliveries` `RESTRICT`; a correção grava o recebimento novo na **mesma** entrega do antigo); `movement_id UUID` (FK `stock_movements.id` `RESTRICT`, `UNIQUE`) e `movement_code String(20)`; `quantity`, `input_unit`, `package_id`, `package_name`, `package_factor` (como digitado no recebimento, pode diferir da compra); `quantity_base Numeric(20,4)`; `total_value Numeric(14,2)` e `unit_cost Numeric(20,8)` (preço pago); `supplier_id` (FK composta → `suppliers` `RESTRICT`; o do item); `received_at`; `received_by_name String(150)`; `status String(10)` (`ReceiptStatus`); `reversed_at`, `reversed_by`, `reversed_by_name`, `reversal_reason`; `reversal_movement_id` (FK `stock_movements.id` `RESTRICT`) e `reversal_movement_code String(20)`; `replaces_receipt_id` (correção: o novo aponta para o estornado, decisão 17; FK própria, `UNIQUE`).
- Constraints: `ck_..._status_valid`; `ck_..._reversal_columns` (`reversed` ⇔ os seis `reversed_*`/`reversal_*` preenchidos); `ck_..._unit_or_package`; `ck_..._not_self` (`replaces_receipt_id <> id`); **índice único parcial** `uq_purchase_receipts_active_item (purchase_item_id) WHERE status = 'active'` (um recebimento ativo por item; idempotência sob corrida, Purchasing 04 §6.4); índices `(company_id, purchase_id)` e `(company_id, delivery_id)`.

**`purchase_counters`**: `company_id` (PK, FK `companies.id` `RESTRICT`), `last_number Integer`.

### 6.4. `repository.next_code_number(session, *, company_id) -> int`

Upsert com `RETURNING`, como o contador da produção: criação desfeita devolve o número.

### 6.5. Migração (`purchasing: create purchases`)

`upgrade()` cria `purchase_counters`, `purchases`, `purchase_deliveries`, `purchase_items`, `purchase_receipts` (nessa ordem), com os nomes da `NAMING_CONVENTION`. `downgrade()` apaga as cinco na ordem inversa e **apaga todas as compras** (pedir confirmação antes, `AGENT.md` §6.2). Encadeada na migração da Inventory 54; gerada por `autogenerate` e revista à mão (skill `migration`); validada no Postgres local.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `CP-NNNN` por empresa, sem ano, 4 dígitos mínimos, contador por upsert (decisão 10; número volta no rollback) |
| D2 | Sem "Expirado" e sem prazo na Onda 2; rascunho descartado é apagado (Q3′ A; "Expirado" só volta com a recorrência, Onda 3) |
| D3 | Item guarda cópia do insumo, fardo, fornecedor e preço de referência (decisão 10, T-02); a cópia congela ao confirmar (Purchasing 02 §6.4) |
| D4 | Recebimento em tabela própria, com a Entrada e o estorno (decisão 17); vários por item ao longo das correções, só um ativo |
| D5 | FKs compostas para `inventory_items` e `suppliers`; simples para `stock_movements` (o livro não tem `UNIQUE (company_id, id)`; Entrada criada na mesma transação) |
| D6 | `package_id` sem FK, com nome e fator copiados (a fardo pode mudar; a compra mostra a de então) |
| D7 | Cancelar vale de Feito e Concluído (sem Entrada ativa); rascunho é descartado (decisão 18) |
| D8 | Até 100 itens por compra |
| D9 | Entrega em tabela própria; o Pedido do fornecedor não tem tabela (agrupamento derivado das linhas na leitura) |

> **Revisão 2 (2026-12-18) — implementação:** (1) `tests/modules/purchasing/__init__.py` não foi criado (pastas de teste são pacotes de namespace). (2) **Divergência registrada, esquema inalterado:** o caso 18 pede que uma entrega da compra A apontada por item ou recebimento da compra B seja barrada, mas a FK composta `(company_id, delivery_id)` só barra a **outra empresa**; "a entrega é da mesma compra" fica para o recebimento (Purchasing 04) e o teste cobre o que o esquema garante. Garantia no banco exigiria FK `(company_id, purchase_id, delivery_id)` com `UNIQUE` correspondente, em revisão nova da migração. (3) Caso 06: para `status = 'expired'` vale `status_valid` ou `status_columns` (o Postgres cita a primeira que falha). (4) `downgrade` provado por diff de schema em banco de teste isolado (caso 16); o `downgrade -1` manual no banco de desenvolvimento não foi rodado.

## 8. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/README.md` (o módulo ganha backend); `rules/backend-architecture.md` §4 (`purchasing` com `public.py` vazio; depende de `auth`, `inventory`, `stock_count`); `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [x] Estrutura do módulo com README no formato do `@/tools/README.md`; `python3 .agent/tools/check_harness.py` sem achados.
- [x] Constraints barram os estados inválidos dos casos 03 a 12 e 17 a 22 (entrega e "Não veio").
- [x] Contador dá números seguidos por empresa e devolve o número no rollback (casos 01, 02, 13).
- [x] FKs compostas barram insumo e fornecedor de outra empresa (caso 14).
- [x] Migração sobe e desce; `alembic check` limpo (casos 15 e 16).
- [x] `tests/test_architecture.py` verde (`PURCHASING_PUBLIC_API` vazio; só `public.py` de outros módulos); suíte completa do backend verde.

## 10. Casos de teste

### `test_purchasing_models.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `next_code_number` três vezes na empresa A, uma na B | A: 1, 2, 3; B: 1; `format_code(42) == "CP-0042"`, `format_code(10000) == "CP-10000"` |
| 02 | `next_code_number` numa transação desfeita | O próximo reaproveita o número |
| 03 | Rascunho com `placed_at` | `IntegrityError` (`ck_purchases_status_columns`) |
| 04 | `placed` sem `placed_at` ou sem `estimated_total` | `IntegrityError` |
| 05 | `cancelled` sem `cancel_reason` | `IntegrityError` |
| 06 | `status = 'expired'` | `IntegrityError` (`status_valid`); apagar uma compra apaga as linhas (cascata) |
| 07 | Item com unidade **e** fardo; sem nenhuma | `IntegrityError` |
| 08 | Item com `reference_price` e sem `reference_source` | `IntegrityError` |
| 09 | Mesmo insumo duas vezes na compra | `IntegrityError` (`UNIQUE (purchase_id, item_id)`) |
| 10 | Item `cancelled` sem motivo | `IntegrityError` |
| 11 | Dois recebimentos `active` no mesmo item | `IntegrityError` (`uq_purchase_receipts_active_item`) |
| 12 | Recebimento `reversed` sem `reversal_movement_id` | `IntegrityError` |
| 13 | Duas criações concorrentes na mesma empresa (`committed_company`) | Números distintos e seguidos, sem `IntegrityError` |
| 14 | Item com `item_id` ou `supplier_id` da empresa B numa compra da A | `IntegrityError` (FK composta) |
| 17 | Entrega com `supplier_id` e sem `supplier_name` (e o inverso) | `IntegrityError` (`ck_purchase_deliveries_supplier_name`) |
| 18 | Entrega da compra A apontada por um recebimento ou item da compra B; entrega da empresa B | `IntegrityError` (FK composta `(company_id, delivery_id)`) |
| 19 | Recebimento sem `delivery_id` | `IntegrityError` |
| 20 | Item `received` ou `cancelled` com `missed_delivery_id` | `IntegrityError` (`ck_purchase_items_missed_pending`) |
| 21 | Apagar a compra com entrega | `IntegrityError` (`RESTRICT`); apagar o rascunho sem entrega apaga as linhas |
| 22 | Dois recebimentos na mesma entrega para itens diferentes; o mesmo item em duas entregas (um `reversed`, um `active`) | Aceitos |

### `test_purchasing_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 15 | `upgrade` | As cinco tabelas, constraints e índices com os nomes do §6.3 |
| 16 | `downgrade` | Tabelas removidas; schema igual ao da Inventory 54 (diff) |
