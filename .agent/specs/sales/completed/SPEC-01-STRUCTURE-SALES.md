# Sales 01 — Fundação do módulo: tabelas, migração, contador `VD` e rotas do admin

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 23 |
| Bloqueia     | Sales 02, Sales 04 (e, por elas, toda a série) |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 1 a 3, 5, 7, 9, 10, 12, 17, 19, 20, 23, 25 e 32; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.6; modelo: [Production 01](../../production/completed/SPEC-01-MODULE-ORDER-OPENING-PRODUCTION.md) |

> **Revisão 1 (2026-11-18) — registro manual (Sales 04):** `sale_posting_products.product_code` e `product_key` passam a ser **nulos** no registro manual (não há código do caixa), com o `CHECK product_key_with_code` (`(product_code IS NULL) = (product_key IS NULL)`); o §5, o §6.1 e o caso 07 valem com essa mudança.

> **Revisão 2 (2026-11-18) — saldo depois da baixa (Sales 14):** `sale_posting_lines` ganha `balance_after Numeric(20,4)` (saldo do insumo, em base, logo depois da baixa do lançamento; `CHECK balance_after >= 0`), para a coluna "Saldo após" do resultado (frame `654:2`). O §5, o §6.1 e o caso 08 valem com a coluna.

> **Revisão 3 (2026-11-19) — implementação:** (1) `total_revenue` e `covered_revenue` são **nulos** juntos quando não há valor de venda (registro manual, arquivo sem preço nem total: Sales 08 caso 02 mostra receita `null`); o `coverage_valid` exige os dois nulos ou os dois preenchidos dentro da faixa. O caso 06 pegou a primeira versão, que deixava passar `covered_revenue` nulo (o `CHECK` com NULL não recusa). (2) `CHECK`s a mais, coerentes com o §6.1: `target_kind_valid` (produtos e vínculos) e `file_hash_format` (64 caracteres hexadecimais minúsculos, D4). (3) Tamanhos não fixados no §5: `file_name` 200 (o `IMPORT_FILE_NAME_MAX_LENGTH` da Sales 02), `item_name` 120, `recipe_code` 20 e `recipe_name` 120 (como no `production`). (4) Os casos de `CHECK` foram escritos junto com o model (declarativo); os demais falharam antes. (5) Fora da lista: nenhum arquivo de produção; o `conftest.py` reaproveita `audit_rows` do estoque.

---

## 1. Objetivo

Criar o módulo `backend/src/modules/sales/` vazio de regras, mas com tudo o que as specs seguintes assumem:

1. as **tabelas** do módulo e a migração (lançamento, produtos, linhas por insumo, divergências e resoluções, vínculos, perfil de colunas e contador `VD`);
2. o **código do lançamento** `VD-AAAA-NNN` (contador por empresa e ano, nunca reaproveitado);
3. o esqueleto: `router` só do admin (`/api/v1/sales`, sem cache), `public.py` vazio, `errors.py`, `constants.py`, README de código, registro no `alembic/env.py` e no `main.py`;
4. as fixtures de teste do módulo.

## 2. Escopo

**Dentro do escopo**
- Models e migração; `constants.format_code`; `repository.next_code_number`; `router` sem rotas; registro em `main.py` e `alembic/env.py`; `NO_STORE_PREFIXES`; README do módulo; linha no `CODEMAP`; `tests/modules/sales/conftest.py`.

**Fora do escopo**
- Qualquer rota (Sales 02 em diante), a tabela `sales_settings` (Sales 09), o índice único parcial do arquivo (Sales 06: ele depende de a confirmação existir) e `sales/SUMMARY.md` e `CHANGELOG.md` (criados no fim da série, roteiro §3.6).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/sales/constants.py` | criar | Prefixo, limites, `format_code` (§6.2) |
| `backend/src/modules/sales/database/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/sales/database/model.py` | criar | Models e enums (§5, §6.1) |
| `backend/src/modules/sales/database/repository.py` | criar | `next_code_number` (§6.3) |
| `backend/src/modules/sales/errors.py` | criar | Fábricas de erro do módulo (vazio de erros por ora, §6.4) |
| `backend/src/modules/sales/public.py` | criar | Contrato público, `__all__` vazio (§6.5) |
| `backend/src/modules/sales/router.py` | criar | Router do admin sem rotas (§6.6) |
| `backend/src/modules/sales/schemas/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/sales/services/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/sales/README.md` | criar | README de código (`AGENT.md` §5, §6.7) |
| `backend/alembic/versions/<rev>_sales_create_tables.py` | criar | Tabelas, `CHECK`s e índices (§6.8) |
| `backend/alembic/env.py` | alterar | `import src.modules.sales.database.model` |
| `backend/src/main.py` | alterar | `include_router` e `NO_STORE_PREFIXES` (§6.6) |
| `.agent/CODEMAP.md` | alterar | Linha do `sales` com os caminhos reais e `sales` → `auth`, `inventory`, `recipes` (§8) |
| `backend/tests/modules/sales/conftest.py` | criar | Fixtures (§6.9) |
| `backend/tests/modules/sales/test_sales_models.py` | criar | Casos 01 a 12 |
| `backend/tests/modules/sales/test_sales_foundation.py` | criar | Casos 13 a 16 |

Conferido no código (2026-11-18):
- O modelo é o `production`: pastas `routers/`, `schemas/`, `services/`, `database/{model,repository}.py`, `errors.py`, `constants.py`, `public.py`, `README.md` (`find src/modules/production`). O `sales` usa **`router.py` único** (a spec define um só router, como `inventory` tem `routers/`: aqui só há um recurso por prefixo e a decisão 2 pede `AdminContext` em todas as rotas, menos o estado, que ganha o próprio router na Sales 09).
- Contador de código: `ProductionOrderCounter` (`production/database/model.py:167-174`: PK `(company_id, year)`, `last_number`) e `next_code_number` (`production/database/repository.py:22-33`: upsert com `RETURNING`; transação revertida devolve o número). `format_code` está em `production/constants.py:24-26`.
- Registro: `alembic/env.py:12-16` importa os models de cada módulo; `main.py:36-43` tem `NO_STORE_PREFIXES` e `:91-103` os `include_router`.
- `AdminContext` está em `auth/dependencies.py:75` e é exportado por `auth.public` (como `CurrentContext`, `production/routers/orders.py:12`).
- `test_architecture.py` percorre `src/modules/*` sozinho (`MODULES`, linha 12): o módulo novo é conferido sem alteração do teste. O contrato público do `sales` **não** tem teste de nomes (nenhum módulo o consome).
- Fixtures: os testes de `production` importam as do `inventory` e `recipes` por nome (`tests/modules/production/conftest.py:17-60`) e limpam o que criam antes de `purge_company` (`:130-143`); o `sales` repete o padrão.
- Cabeça atual do Alembic na hora de escrever: `20954fe6c0e1`; depois das Transactions 16 e Inventory 24 será a do `inventory_add_item_is_resale`. Gerar com `alembic revision --autogenerate` já com o banco nessa cabeça.
- `FK` para `companies`, `users`, `recipes` e `inventory_items` seguem `ondelete="RESTRICT"` (histórico não some, `core/database/base.py:45`).

## 4. Contrato da API

Nenhuma rota. O router existe, tem o prefixo `/api/v1/sales` e a dependência de admin, e responde `404` para tudo (nenhuma rota registrada).

## 5. Schemas (tabelas)

Tudo com `TenantMixin` (`company_id`), `UUIDPrimaryKeyMixin` e, onde há mutação, `TimestampMixin` e `AuditMixin`.

| Tabela | Para quê | Colunas principais |
|--------|----------|--------------------|
| `sale_postings` | O lançamento confirmado (decisões 7, 9, 10, 23, 32) | `code_year`, `code_number`; `status` (`confirmed`·`reversed`); `source` (`file`·`manual`); `period_start`, `period_end` (`Date`); `file_name`, `file_size`, `file_hash`, `uploaded_at` (nulos no manual); `confirmed_at`; `created_by_name`; cobertura: `total_revenue`, `covered_revenue`, `total_units`, `covered_units`; `consumption_value`; `reversed_at`, `reversed_by`, `reversed_by_name`, `reversal_reason` |
| `sale_posting_products` | Cada produto do relatório e o destino que tinha | `posting_id`, `position`, `product_code` (original; nulo no manual), `product_key` (normalizado; nulo no manual), `product_name`, `quantity` `Numeric(14,3)`, `unit_price` e `revenue` `Numeric(14,2)` (nulos), `target_kind` (`recipe`·`resale_item`·`ignore`), `recipe_id`, `item_id`, `recipe_code`, `recipe_name` (cópia) |
| `sale_posting_lines` | O consumo por insumo no lançamento (decisões 7 e 17) | `posting_id`, `item_id`, `item_name` (cópia), `requested`, `posted`, `shortfall`, `resolved_quantity`, `balance_after` `Numeric(20,4)`; `shortfall_reason` (`NO_STOCK`·`ONLY_EXPIRED`); `total_value` `Numeric(14,2)`; `cancelled_at` |
| `sale_shortfall_resolutions` | Cada resolução de divergência (decisão 17) | `posting_line_id`, `quantity`, `total_value`, `resolved_by_name` |
| `sale_product_links` | Vínculo por empresa do código do caixa (decisão 25) | `product_key`, `product_code`, `product_name`, `target_kind`, `recipe_id`, `item_id` |
| `sale_column_profiles` | Colunas escolhidas no arquivo, por empresa (decisão 19) | `company_id` único, `code_column`, `name_column`, `quantity_column`, `price_column`, `total_column` (nomes de cabeçalho; os dois últimos nulos) |
| `sale_posting_counters` | Contador do `VD` | PK `(company_id, year)`, `last_number` |

## 6. Especificação técnica

### 6.1. `database/model.py`

Enums (`StrEnum`, com `_values(enum)` como no `production`): `PostingStatus` (`CONFIRMED = "confirmed"`, `REVERSED = "reversed"`), `PostingSource` (`FILE`, `MANUAL`), `LinkTarget` (`RECIPE = "recipe"`, `RESALE_ITEM = "resale_item"`, `IGNORE = "ignore"`), `ShortfallReason` (`NO_STOCK`, `ONLY_EXPIRED`).

`SalePosting` (`__tablename__ = "sale_postings"`):
- `UniqueConstraint("company_id", "code_year", "code_number", name="uq_sale_postings_company_code")`.
- `CHECK status_valid`, `source_valid`, `period_ordered` (`period_start <= period_end`).
- `CHECK source_columns_consistent`: `(source = 'file' AND file_hash IS NOT NULL AND file_name IS NOT NULL AND file_size > 0 AND uploaded_at IS NOT NULL) OR (source = 'manual' AND file_hash IS NULL AND file_name IS NULL AND file_size IS NULL AND uploaded_at IS NULL)`.
- `CHECK status_columns_consistent`: `(status = 'confirmed' AND reversed_at IS NULL AND reversed_by IS NULL AND reversal_reason IS NULL) OR (status = 'reversed' AND reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversal_reason IS NOT NULL)`.
- `CHECK coverage_valid`: `covered_revenue <= total_revenue AND covered_units <= total_units` e `>= 0`.
- `file_hash String(64)` (SHA-256 hexadecimal em minúsculas); `reversed_by` `FK users.id RESTRICT`.
- Índices: `ix_sale_postings_company_confirmed` em `(company_id, confirmed_at DESC)`; `ix_sale_postings_company_hash` em `(company_id, file_hash)` onde `file_hash IS NOT NULL` (consulta do aviso de arquivo repetido; o **único** parcial é da Sales 06).

`SalePostingProduct`: `FK posting_id → sale_postings.id ON DELETE CASCADE`; `UniqueConstraint("posting_id", "position")`; `CHECK quantity > 0`; `CHECK product_key_with_code` (`(product_code IS NULL) = (product_key IS NULL)`); `CHECK target_consistent`: `(target_kind = 'recipe' AND recipe_id IS NOT NULL AND item_id IS NULL) OR (target_kind = 'resale_item' AND item_id IS NOT NULL AND recipe_id IS NULL) OR (target_kind = 'ignore' AND recipe_id IS NULL AND item_id IS NULL)`; `FK recipe_id → recipes.id RESTRICT`, `item_id → inventory_items.id RESTRICT`.

`SalePostingLine`: `FK posting_id CASCADE`; `UniqueConstraint("posting_id", "item_id")`; `FK item_id → inventory_items.id RESTRICT`; `CHECK requested > 0`, `posted >= 0`, `balance_after >= 0`, `shortfall = requested - posted`, `resolved_quantity >= 0 AND resolved_quantity <= shortfall`, `(shortfall = 0) = (shortfall_reason IS NULL)`; `CHECK shortfall_reason_valid`.

`SaleShortfallResolution`: `FK posting_line_id → sale_posting_lines.id CASCADE`; `CHECK quantity > 0`; `TenantMixin`, `AuditMixin`, `created_at`.

`SaleProductLink`: `UniqueConstraint("company_id", "product_key", name="uq_sale_product_links_company_key")`; mesmo `CHECK target_consistent`; `FK` como acima; `TimestampMixin` e `AuditMixin`.

`SaleColumnProfile`: `UniqueConstraint("company_id")`; colunas `String(80)`.

`SalePostingCounter`: como `ProductionOrderCounter`.

### 6.2. `constants.py`

```python
CODE_PREFIX = "VD-"
CODE_MIN_DIGITS = 3  # VD-2026-001 ... VD-2026-999, VD-2026-1000 (acordo, decisão 5)
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
PRODUCT_CODE_MAX_LENGTH = 40
PRODUCT_NAME_MAX_LENGTH = 200
COLUMN_NAME_MAX_LENGTH = 80
REVERSAL_REASON_MIN_LENGTH = 10  # decision 8, as the ledger reversal (inventory constants)
REVERSAL_REASON_MAX_LENGTH = 400  # the ledger reason holds up to 500 with the prefix (Sales 08)


def format_code(year: int, number: int) -> str:
    """VD-2026-001: per company, restarting every year, never reused (decision 5)."""
    return f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"
```

### 6.3. `database/repository.py`

`next_code_number(session, *, company_id, year) -> int`: o upsert com `RETURNING` do `production` (mesmo texto, com `SalePostingCounter`). Nenhuma função do repositório faz `commit`.

### 6.4. `errors.py`

Cria o arquivo com as importações de `src.core.errors` e o comentário do padrão; as fábricas entram na spec que usa cada uma (`IMPORT_*`, Sales 02; `LINK_TARGET_INVALID`, Sales 03; `PERIOD_*`, Sales 04...). Sem fábrica agora.

### 6.5. `public.py`

Docstring "Public contract of the sales module: nothing yet (no module consumes it)" e `__all__: list[str] = []`.

### 6.6. `router.py` e `main.py`

```python
router = APIRouter(
    prefix="/api/v1/sales", tags=["sales"], dependencies=[Depends(require_roles(CompanyRole.ADMIN))]
)
```

(`require_roles` e `CompanyRole` vêm de `auth.public`; a dependência fica no router para que **toda** rota nova seja só do admin: decisão 2. A leitura do estado, para admin e estoquista, ganha um router próprio na Sales 09.) Em `main.py`: `from src.modules.sales.router import router as sales_router`, `app.include_router(sales_router)` e `"/api/v1/sales"` em `NO_STORE_PREFIXES`.

### 6.7. README de código

Cinco seções como o do `production` (Propósito, Arquivos, Dependências: `auth`, `inventory` e `recipes` só por `public.py`; Testes; Docs e specs). Tabela de arquivos só do primeiro nível, e `python3 .agent/tools/check_harness.py` limpo (`code-readmes`).

### 6.8. Migração

Skill `migration`. `down_revision` = a cabeça no momento (§3). `upgrade` cria as sete tabelas, os `CHECK` e os índices do §6.1 (`op.create_check_constraint` com o nome curto; a convenção dá o prefixo). `downgrade` apaga as tabelas na ordem inversa das chaves e **recusa** quando existe lançamento (`DO $$ ... RAISE EXCEPTION 'sale_postings has rows: the downgrade would erase sales history' ... $$`), mesmo padrão da `b5841d7828da`. Validar `upgrade` → `downgrade -1` (confirmação do usuário) → `upgrade` no banco local e `uv run alembic check` limpo.

### 6.9. `tests/modules/sales/conftest.py`

Importa por nome as fixtures de `tests/modules/inventory/conftest.py` e de `tests/modules/recipes/conftest.py` (lista do `production/conftest.py`, §3) e define:
- `purge_sales(session, company_id)`: apaga resoluções, linhas, produtos, lançamentos, vínculos, perfis e contadores da empresa, nessa ordem, **antes** do `purge_company` do estoque (um fixture `committed_sales_company` o chama no `finally`, como `production/conftest.py:142`);
- `make_posting(...)`: insere um `SalePosting` mínimo (`confirmed`, manual, período do dia, empresa A, `created_by` o admin A) e o devolve;
- `make_link(...)`: insere um `SaleProductLink`;
- `SALES_URL = "/api/v1/sales"`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `sale_posting_lines` guarda `requested`, `posted`, `shortfall` e `resolved_quantity` na mesma linha; a pendência é `shortfall − resolved_quantity` enquanto `cancelled_at` é nulo | Uma divergência é por insumo e por lançamento (decisão 17): uma tabela a menos, e o `CHECK` garante a conta |
| D2 | Resoluções em tabela própria | Cada resolução tem custo do dia e autor (decisão 17); a linha única não guardaria o histórico |
| D3 | Cópia do nome e do código da ficha e do insumo nos produtos e nas linhas | O histórico não pode mudar se a ficha for renomeada; as `FK` são `RESTRICT` |
| D4 | `file_hash` em minúsculas, 64 caracteres, índice comum aqui | O único parcial depende da situação do lançamento e entra com a confirmação (Sales 06), junto da regra que o usa |
| D5 | `period_*` como `Date`, sem fuso | Decisão 22: só datas; a empresa não tem fuso (F10) |
| D6 | `router.py` único com o admin no próprio router | Decisão 2; o estado (admin e estoquista) é a única exceção e ganha o próprio router |
| D7 | `public.py` vazio | Nenhum módulo consome o `sales` (decisão 3); existe para o padrão e o teste de arquitetura |

## 8. Ajustes em outras specs e regras

- **Testes existentes:** nenhum quebra. `test_architecture.py` passa a incluir `sales` por `MODULES` sem mudança.
- `.agent/CODEMAP.md`: linha `sales` com `backend/src/modules/sales/` e `frontend/src/features/sales/` (este só quando a Sales 10 existir; até lá, "a criar"), e `sales` na tabela de dependências (`auth`, `inventory`, `recipes`).
- `AGENT.md` §1: a situação do módulo muda no fim da série, não aqui.
- `rules/backend-architecture.md` §4: a linha do `sales` no mapa de dependências entre módulos.
- Os `SUMMARY.md` e `CHANGELOG.md` do `sales` nascem ao concluir a série (roteiro §3.6).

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
