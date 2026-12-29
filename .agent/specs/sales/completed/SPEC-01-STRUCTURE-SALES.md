# Sales 01 — Fundação do módulo: tabelas, migração, contador `VD` e rotas do admin

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 23 |
| Bloqueia     | Sales 02, Sales 04 (e, por elas, toda a série) |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 1 a 3, 5, 7, 9, 10, 12, 17, 19, 20, 23, 25 e 32; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.6; modelo: [Production 01](../../production/completed/SPEC-01-MODULE-ORDER-OPENING-PRODUCTION.md) |

> **Revisão 1 (2026-11-18) — registro manual (Sales 04):** `sale_posting_products.product_code` e `product_key` são **nulos** no registro manual, com o `CHECK product_key_with_code` (`(product_code IS NULL) = (product_key IS NULL)`).
>
> **Revisão 2 (2026-11-18) — saldo depois da baixa (Sales 14):** `sale_posting_lines.balance_after Numeric(20,4)` (saldo em base logo depois da baixa; `CHECK balance_after >= 0`).
>
> **Revisão 3 (2026-11-19) — implementação:** (1) `total_revenue` e `covered_revenue` são **nulos** juntos quando não há valor de venda (manual, arquivo sem preço nem total); `coverage_valid` exige os dois nulos ou os dois preenchidos na faixa (o caso 06 pegou a primeira versão). (2) `CHECK`s a mais: `target_kind_valid` (produtos e vínculos) e `file_hash_format` (64 hexadecimais minúsculos, D4). (3) Tamanhos: `file_name` 200 (`IMPORT_FILE_NAME_MAX_LENGTH`, Sales 02), `item_name` 120, `recipe_code` 20, `recipe_name` 120. (4) Nenhum arquivo de produção fora da lista; o `conftest.py` reaproveita `audit_rows` do estoque.

## 1. Objetivo

Criar `backend/src/modules/sales/` sem regras, com o que as specs seguintes assumem: as **tabelas** e a migração; o **código** `VD-AAAA-NNN` (contador por empresa e ano, nunca reaproveitado); o esqueleto (`router` só do admin em `/api/v1/sales`, sem cache; `public.py` vazio; `errors.py`; `constants.py`; README de código; registro no `alembic/env.py` e no `main.py`); as fixtures de teste.

## 2. Escopo

**Dentro:** models e migração; `constants.format_code`; `repository.next_code_number`; `router` sem rotas; registro em `main.py` e `alembic/env.py`; `NO_STORE_PREFIXES`; README do módulo; linha no `CODEMAP`; `tests/modules/sales/conftest.py`.

**Fora:** qualquer rota (Sales 02 em diante); `sales_settings` (Sales 09); índice único parcial do arquivo (Sales 06); `SUMMARY.md` e `CHANGELOG.md` (fim da série, roteiro §3.6).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/__init__.py`, `database/__init__.py`, `schemas/__init__.py`, `services/__init__.py` | criar | Marcam os pacotes |
| `backend/src/modules/sales/constants.py` | criar | Prefixo, limites, `format_code` (§6.2) |
| `backend/src/modules/sales/database/model.py` | criar | Models e enums (§5, §6.1) |
| `backend/src/modules/sales/database/repository.py` | criar | `next_code_number` (§6.3) |
| `backend/src/modules/sales/errors.py` | criar | Sem fábrica por ora (§6.4) |
| `backend/src/modules/sales/public.py` | criar | `__all__` vazio (§6.5) |
| `backend/src/modules/sales/router.py` | criar | Router do admin sem rotas (§6.6) |
| `backend/src/modules/sales/README.md` | criar | README de código (`AGENT.md` §5) |
| `backend/alembic/versions/<rev>_sales_create_tables.py` | criar | Tabelas, `CHECK`s e índices (§6.8) |
| `backend/alembic/env.py` | alterar | `import src.modules.sales.database.model` |
| `backend/src/main.py` | alterar | `include_router` e `NO_STORE_PREFIXES` (§6.6) |
| `.agent/CODEMAP.md` | alterar | Linha do `sales`; dependências `auth`, `inventory`, `recipes` (§8) |
| `backend/tests/modules/sales/conftest.py` | criar | Fixtures (§6.9) |
| `backend/tests/modules/sales/test_sales_models.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/sales/test_sales_foundation.py` | criar | Casos 13 a 16 |

Padrões reaproveitados do `production`: `ProductionOrderCounter` e `next_code_number` (upsert com `RETURNING`), `format_code`; registro em `alembic/env.py` e `main.py`; `AdminContext` via `auth.public`; `test_architecture.py` percorre `src/modules/*` sozinho; as `FK` seguem `ondelete="RESTRICT"`. A cabeça do Alembic na escrita era `20954fe6c0e1` (depois, a do `inventory_add_item_is_resale`): gerar com `alembic revision --autogenerate` já nessa cabeça.

## 4. Contrato da API

Nenhuma rota. O router existe com prefixo `/api/v1/sales` e a dependência de admin; responde `404` para tudo.

## 5. Schemas (tabelas)

Tudo com `TenantMixin` (`company_id`), `UUIDPrimaryKeyMixin` e, onde há mutação, `TimestampMixin` e `AuditMixin`.

| Tabela | Colunas principais |
|--------|--------------------|
| `sale_postings` | `code_year`, `code_number`; `status` (`confirmed`·`reversed`); `source` (`file`·`manual`); `period_start`, `period_end` (`Date`); `file_name`, `file_size`, `file_hash`, `uploaded_at` (nulos no manual); `confirmed_at`; `created_by_name`; cobertura: `total_revenue`, `covered_revenue`, `total_units`, `covered_units`; `consumption_value`; `reversed_at`, `reversed_by`, `reversed_by_name`, `reversal_reason` |
| `sale_posting_products` | `posting_id`, `position`, `product_code` e `product_key` (nulos no manual), `product_name`, `quantity` `Numeric(14,3)`, `unit_price` e `revenue` `Numeric(14,2)` (nulos), `target_kind` (`recipe`·`resale_item`·`ignore`), `recipe_id`, `item_id`, `recipe_code`, `recipe_name` (cópia) |
| `sale_posting_lines` | `posting_id`, `item_id`, `item_name` (cópia), `requested`, `posted`, `shortfall`, `resolved_quantity`, `balance_after` `Numeric(20,4)`; `shortfall_reason` (`NO_STOCK`·`ONLY_EXPIRED`); `total_value` `Numeric(14,2)`; `cancelled_at` |
| `sale_shortfall_resolutions` | `posting_line_id`, `quantity`, `total_value`, `resolved_by_name` |
| `sale_product_links` | `product_key`, `product_code`, `product_name`, `target_kind`, `recipe_id`, `item_id` (vínculo por empresa, decisão 25) |
| `sale_column_profiles` | `company_id` único, `code_column`, `name_column`, `quantity_column`, `price_column`, `total_column` (cabeçalhos; os dois últimos nulos) |
| `sale_posting_counters` | PK `(company_id, year)`, `last_number` |

## 6. Especificação técnica

### 6.1. `database/model.py`

Enums `StrEnum` (com `_values(enum)` como no `production`): `PostingStatus` (`confirmed`, `reversed`), `PostingSource` (`file`, `manual`), `LinkTarget` (`recipe`, `resale_item`, `ignore`), `ShortfallReason` (`NO_STOCK`, `ONLY_EXPIRED`).

`SalePosting` (`sale_postings`):
- `UniqueConstraint("company_id", "code_year", "code_number", name="uq_sale_postings_company_code")`.
- `CHECK status_valid`, `source_valid`, `period_ordered` (`period_start <= period_end`).
- `CHECK source_columns_consistent`: `(source = 'file' AND file_hash IS NOT NULL AND file_name IS NOT NULL AND file_size > 0 AND uploaded_at IS NOT NULL) OR (source = 'manual' AND file_hash IS NULL AND file_name IS NULL AND file_size IS NULL AND uploaded_at IS NULL)`.
- `CHECK status_columns_consistent`: `(status = 'confirmed' AND reversed_at IS NULL AND reversed_by IS NULL AND reversal_reason IS NULL) OR (status = 'reversed' AND reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversal_reason IS NOT NULL)`.
- `CHECK coverage_valid`: `covered_revenue <= total_revenue AND covered_units <= total_units`, ambos `>= 0` (revisão 3: receitas nulas juntas).
- `file_hash String(64)` (SHA-256 em minúsculas, `file_hash_format`); `reversed_by` `FK users.id RESTRICT`.
- Índices: `ix_sale_postings_company_confirmed` `(company_id, confirmed_at DESC)`; `ix_sale_postings_company_hash` `(company_id, file_hash)` onde `file_hash IS NOT NULL` (o **único** parcial é da Sales 06).

`SalePostingProduct`: `FK posting_id → sale_postings.id ON DELETE CASCADE`; `UniqueConstraint("posting_id", "position")`; `CHECK quantity > 0`; `CHECK product_key_with_code`; `CHECK target_consistent`: `(target_kind = 'recipe' AND recipe_id IS NOT NULL AND item_id IS NULL) OR (target_kind = 'resale_item' AND item_id IS NOT NULL AND recipe_id IS NULL) OR (target_kind = 'ignore' AND recipe_id IS NULL AND item_id IS NULL)`; `target_kind_valid`; `FK recipe_id → recipes.id RESTRICT`, `item_id → inventory_items.id RESTRICT`.

`SalePostingLine`: `FK posting_id CASCADE`; `UniqueConstraint("posting_id", "item_id")`; `FK item_id → inventory_items.id RESTRICT`; `CHECK requested > 0`, `posted >= 0`, `balance_after >= 0`, `shortfall = requested - posted`, `resolved_quantity >= 0 AND resolved_quantity <= shortfall`, `(shortfall = 0) = (shortfall_reason IS NULL)`; `shortfall_reason_valid`.

`SaleShortfallResolution`: `FK posting_line_id → sale_posting_lines.id CASCADE`; `CHECK quantity > 0`; `TenantMixin`, `AuditMixin`, `created_at`.

`SaleProductLink`: `UniqueConstraint("company_id", "product_key", name="uq_sale_product_links_company_key")`; mesmo `target_consistent` e `target_kind_valid`; `FK` como acima; `TimestampMixin` e `AuditMixin`.

`SaleColumnProfile`: `UniqueConstraint("company_id")`; colunas `String(80)`. `SalePostingCounter`: como `ProductionOrderCounter`.

### 6.2. `constants.py`

`CODE_PREFIX = "VD-"`; `CODE_MIN_DIGITS = 3` (VD-2026-001 … VD-2026-1000); `ACTOR_NAME_MAX_LENGTH = 150`; `PRODUCT_CODE_MAX_LENGTH = 40`; `PRODUCT_NAME_MAX_LENGTH = 200`; `COLUMN_NAME_MAX_LENGTH = 80`; `REVERSAL_REASON_MIN_LENGTH = 10` (decisão 8); `REVERSAL_REASON_MAX_LENGTH = 400` (o motivo do livro cabe 500 com o prefixo, Sales 08). `format_code(year, number)` devolve `f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"`.

### 6.3. Repositório, erros, `public.py` e router

- `next_code_number(session, *, company_id, year) -> int`: o upsert com `RETURNING` do `production`, com `SalePostingCounter`. Nenhuma função do repositório faz `commit`.
- `errors.py`: só as importações de `src.core.errors`; as fábricas entram na spec que usa cada uma.
- `public.py`: `__all__: list[str] = []` (nenhum módulo consome o `sales`).
- `router.py`: `APIRouter(prefix="/api/v1/sales", tags=["sales"], dependencies=[Depends(require_roles(CompanyRole.ADMIN))])`, com `require_roles` e `CompanyRole` de `auth.public` (decisão 2; a leitura do estado, para admin e estoquista, ganha router próprio na Sales 09). Em `main.py`: `include_router(sales_router)` e `"/api/v1/sales"` em `NO_STORE_PREFIXES`.

### 6.4. README, migração e fixtures

- **README de código:** cinco seções como o do `production` (Dependências: `auth`, `inventory`, `recipes` só por `public.py`); `check_harness.py` limpo.
- **Migração** (skill `migration`): `down_revision` = a cabeça do momento; `upgrade` cria as sete tabelas, `CHECK`s e índices do §6.1; `downgrade` apaga na ordem inversa das chaves e **recusa** quando existe lançamento (`RAISE EXCEPTION 'sale_postings has rows: the downgrade would erase sales history'`, padrão da `b5841d7828da`). Validar `upgrade` → `downgrade -1` (com confirmação do usuário) → `upgrade` no banco local e `alembic check` limpo.
- **`conftest.py`:** importa por nome as fixtures do `inventory` e do `recipes` (lista do `production/conftest.py`) e define `purge_sales(session, company_id)` (resoluções, linhas, produtos, lançamentos, vínculos, perfis e contadores, **antes** do `purge_company`, chamado no `finally` de `committed_sales_company`), `make_posting(...)` (mínimo: `confirmed`, manual, período do dia, empresa A), `make_link(...)` e `SALES_URL = "/api/v1/sales"`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `sale_posting_lines` guarda `requested`, `posted`, `shortfall` e `resolved_quantity` na mesma linha; a pendência é `shortfall − resolved_quantity` enquanto `cancelled_at` é nulo (decisão 17) |
| D2 | Resoluções em tabela própria (custo do dia e autor por resolução) |
| D3 | Cópia do nome e do código da ficha e do insumo nos produtos e nas linhas: o histórico não muda se a ficha for renomeada |
| D4 | `file_hash` em minúsculas, 64 caracteres, índice comum aqui; o único parcial entra com a confirmação (Sales 06) |
| D5 | `period_*` como `Date`, sem fuso (decisão 22, F10) |
| D6 | `router.py` único com o admin no próprio router; o estado é a exceção (Sales 09) |
| D7 | `public.py` vazio (decisão 3); existe para o padrão e o teste de arquitetura |

## 8. Ajustes em outras specs e regras

Nenhum teste existente quebra (`test_architecture.py` inclui `sales` por `MODULES`). `.agent/CODEMAP.md`: linha `sales` (frontend "a criar" até a Sales 10) e dependências `auth`, `inventory`, `recipes`. `rules/backend-architecture.md` §4: linha do `sales` no mapa de dependências. `AGENT.md` §1, `SUMMARY.md` e `CHANGELOG.md`: no fim da série.

## 9. Critérios de aceite

- [x] Sete tabelas criadas com os `CHECK` e índices do §6.1; `alembic check` limpo; `upgrade`/`downgrade -1`/`upgrade` validados no banco local.
- [x] `format_code(2026, 1)` = "VD-2026-001"; o contador é por empresa e ano e só avança se a transação confirma (uma transação revertida devolve o número, como na OP).
- [x] O router existe com prefixo `/api/v1/sales`, dependência de admin e `Cache-Control: no-store`.
- [x] `test_architecture` verde com o módulo novo; README de código valida (`check_harness.py`).
- [x] Casos da §10 e suíte completa do backend (`TEST_DB=local uv run pytest`) verdes.

## 10. Casos de teste

**`test_sales_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `format_code(2026, 1)`, `(2026, 84)`, `(2026, 1000)` | "VD-2026-001", "VD-2026-084", "VD-2026-1000" |
| 02 | `next_code_number` três vezes na empresa A em 2026, uma na B, uma em 2027 | 1, 2, 3; 1; 1 |
| 03 | `next_code_number` numa transação revertida (`begin_nested` + rollback) | O número volta: a próxima chamada devolve o mesmo |
| 04 | Dois lançamentos com o mesmo `(company_id, code_year, code_number)` | `IntegrityError` `uq_sale_postings_company_code`; o mesmo código em outra empresa passa |
| 05 | `SalePosting` de origem arquivo sem hash; manual com hash; período invertido; estornado sem motivo; confirmado com `reversed_at` | `IntegrityError` em cada um (`source_columns_consistent`, `period_ordered`, `status_columns_consistent`) |
| 06 | Cobertura acima do total | `IntegrityError` `coverage_valid` |
| 07 | Produto com destino `recipe` sem `recipe_id`; `ignore` com `item_id`; quantidade 0; código sem chave | `IntegrityError` (`target_consistent`, `quantity_positive`, `product_key_with_code`) |
| 08 | Linha com `shortfall` diferente de `requested − posted`; `resolved_quantity` maior que a falta; falta sem motivo | `IntegrityError` |
| 09 | Duas linhas do mesmo insumo no mesmo lançamento | `IntegrityError` `uq_sale_posting_lines_posting_item` |
| 10 | Dois vínculos com a mesma `product_key` na empresa A; igual na B | `IntegrityError`; a B passa |
| 11 | Dois perfis de colunas da mesma empresa | `IntegrityError` |
| 12 | Apagar o lançamento remove produtos, linhas e resoluções (cascata); apagar um insumo ou uma ficha usados é recusado (`RESTRICT`) | Cascata ok; `IntegrityError` |

**`test_sales_foundation.py`**

| # | Caso | Esperado |
|---|------|----------|
| 13 | `src.main.NO_STORE_PREFIXES` | Contém `/api/v1/sales`; uma resposta de `/api/v1/sales/qualquer` (admin) é `404` com `Cache-Control: no-store` |
| 14 | `sales_router.prefix` e `dependencies` | Prefixo `/api/v1/sales` e uma dependência de papel `ADMIN` |
| 15 | `src.modules.sales.public.__all__` | `[]` e nenhum model exportado |
| 16 | `Base.metadata` | Contém as sete tabelas do §5 |
