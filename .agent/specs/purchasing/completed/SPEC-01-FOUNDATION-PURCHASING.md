# Purchasing 01 — Fundação do módulo: compra, itens, entregas, recebimentos e código `CP-NNNN`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`uq_suppliers_company_id`), [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`uq_inventory_items_company_id`), [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (origem `purchasing` no livro) |
| Bloqueia     | [Purchasing 02](../SPEC-02-PURCHASES-DRAFTS-PURCHASING.md), [03](../SPEC-03-RECOMMENDATIONS-PURCHASING.md), [04](../SPEC-04-RECEIPTS-PURCHASING.md) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 4, 5, 10, 12, 13, 15, 16, 17 e 18; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) §10 (status), T-01, T-02 e §12 (desempenho). Sem tela |

> **Q3′ A (usuário, 2026-12-18): rascunho sem prazo.** Sai `expires_at` (coluna, `CHECK` e índice) e o `DRAFT_TTL`; rascunho descartado é apagado (as linhas vão em cascata). Decisão 13 do acordo marcada **(corrigido)**.

> **Revisão 1 (2026-12-18) — Compra e Pedido; entrega por fornecedor (design da Onda 2, usuário):**
> 1. **Vocabulário.** "Pedido" (`PD-NNNN`, tabelas `purchase_orders*`) vira **compra** (`CP-NNNN`, tabelas `purchases`, `purchase_items`, `purchase_receipts`, `purchase_counters`). **Pedido** passa a ser o grupo de um fornecedor dentro da compra, **derivado** das linhas (Purchasing 02 Revisão 1), sem tabela nem código próprio (decisão do usuário). Nada do `purchasing` da Onda 2 foi implementado, então a troca é só de spec.
> 2. **Nova tabela `purchase_deliveries`.** O design recebe por **entrega de fornecedor** (várias linhas numa ação, com data, hora e quem recebeu), e uma compra pode ter várias entregas por fornecedor (o que "não veio" fica pendente para a próxima). Agrupar a exibição pela entrega pede um id. Cada recebimento aponta para a entrega (`delivery_id`) e cada linha pendente lembra em qual entrega "não veio" (`missed_delivery_id`).
> 3. **Fica como está:** status da compra e do item, contador, constraints de unidade ou embalagem, de cópia e de preço de referência, e a unicidade de um recebimento ativo por item.

---

## 1. Objetivo

Criar o módulo `purchasing` no backend, que hoje não existe (acordo §1.2): pastas e arquivos do monolito modular, papéis, erros, as cinco tabelas da compra (compra, item, entrega, recebimento e contador) com as constraints que guardam os status da decisão 12, o código `CP-NNNN` por empresa (decisão 10) e a migração. Sem rotas: as rotas vêm nas Purchasing 02 a 04.

## 2. Escopo

**Dentro do escopo**
- Estrutura `backend/src/modules/purchasing/` (`README.md`, `public.py` vazio, `constants.py`, `dependencies.py`, `errors.py`, `database/model.py`, `database/repository.py` com o contador).
- Tabelas `purchases`, `purchase_items`, `purchase_deliveries`, `purchase_receipts`, `purchase_counters`, com FKs compostas para `inventory_items` e `suppliers` e FK simples para `stock_movements`.
- Registro do model no `alembic/env.py` e migração.
- Teste de arquitetura do `public.py` (vazio) e da direção das dependências.
- `CODEMAP.md` e linha do `AGENT.md` §1 (o módulo ganha backend).

**Fora do escopo**
- Rotas e regras de compra, rascunho e descarte: [Purchasing 02](../SPEC-02-PURCHASES-DRAFTS-PURCHASING.md).
- Insumos importantes: [Purchasing 03](../SPEC-03-RECOMMENDATIONS-PURCHASING.md).
- Recebimento, cancelamento e correção: [Purchasing 04](../SPEC-04-RECEIPTS-PURCHASING.md).
- Status gravado `expired` e as colunas de recorrência (decisão 14): Onda 3, com a migração dela. Na Onda 2 não existe "Expirado": o rascunho não tem prazo (decisão 13, corrigida; Q3′ A).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/README.md` | criar | Contrato da pasta (`@/tools/README.md`) |
| `backend/src/modules/purchasing/public.py` | criar | `__all__: list[str] = []` (ninguém consome o `purchasing`) |
| `backend/src/modules/purchasing/constants.py` | criar | §6.1 |
| `backend/src/modules/purchasing/dependencies.py` | criar | `PurchasingContext` (admin e estoquista) §6.2 |
| `backend/src/modules/purchasing/errors.py` | criar | `forbidden_role` (403 dentro do service, §6.2); as outras fábricas entram com as specs que as usam |
| `backend/src/modules/purchasing/database/__init__.py` | criar | Marca o pacote |
| `backend/src/modules/purchasing/database/model.py` | criar | Enums e as cinco tabelas (§6.3) |
| `backend/src/modules/purchasing/database/repository.py` | criar | `next_code_number` (§6.4) |
| `backend/alembic/env.py` | alterar | `import src.modules.purchasing.database.model  # noqa: F401` |
| `backend/alembic/versions/<rev>_purchasing_create_purchases.py` | criar | §6.5 |
| `backend/tests/test_architecture.py` | alterar | `PURCHASING_PUBLIC_API = set()`; teste "sem model do ORM" |
| `backend/tests/modules/purchasing/__init__.py` | criar | Pacote de testes |
| `backend/tests/modules/purchasing/conftest.py` | criar | Fixtures do módulo e `purge_purchasing(session, company_id)` (apaga recebimentos, entregas, itens, compras e contador antes do `purge_company` do `inventory`, por causa das FKs `RESTRICT`) |
| `backend/tests/modules/purchasing/test_purchasing_models.py` | criar | Casos 01 a 14 e 17 a 22 |
| `backend/tests/modules/purchasing/test_purchasing_migration.py` | criar | Casos 15 e 16 (Postgres local) |
| `.agent/CODEMAP.md` | alterar | Linha do `purchasing` (backend `backend/src/modules/purchasing/`) e "Depende de: `auth`, `inventory`, `stock-count`" |
| `.agent/AGENT.md` | alterar | §1, linha do `purchasing`: "Em implementação (Onda 2)" quando a série começar |

Conferido no código (2026-12-18):
- Não há `backend/src/modules/purchasing/`; o `tests/test_architecture.py` descobre os módulos pela pasta (`MODULES`), então o teste "só por `public.py`" passa a cobrir o módulo sem mudança.
- Contador por upsert com `RETURNING`: `production/database/repository.py:24` (`next_code_number`); o número volta se a transação for desfeita.
- `uq_inventory_items_company_id` (Inventory 53 D1) e `uq_suppliers_company_id` (Inventory 52 §6) são os alvos das FKs compostas, como as do `inventory`.
- O `purge_company` do `inventory` (`tests/modules/inventory/conftest.py:424`) apaga insumos com cascata para o livro; as FKs `RESTRICT` deste módulo exigem apagar o `purchasing` antes (fixture nova).
- Nenhum teste existente quebra: tabelas novas, sem rota.

## 4. Contrato da API

Nenhuma rota nesta spec. Prefixo reservado: `/api/v1/purchasing` (`api-contract.md` §1).

## 5. Schemas

Nenhum (as rotas trazem os seus).

## 6. Especificação técnica

### 6.1. `constants.py`

```python
CODE_PREFIX = "CP-"
CODE_MIN_DIGITS = 4  # CP-0001 ... CP-9999, CP-10000 (decision 10): per company, never reused
PURCHASE_NAME_MAX_LENGTH = 120
PURCHASE_NAME_MIN_LENGTH = 2
PURCHASE_DESCRIPTION_MAX_LENGTH = 500
PURCHASE_ITEMS_MAX = 100  # lines per purchase; the same ceiling as page_size and the supplier save
REASON_MIN_LENGTH = 10  # cancel, cancel receipt and correction (as the ledger reversal, decision 14)
REASON_MAX_LENGTH = 500  # as MOVEMENT_REASON_MAX_LENGTH of the inventory
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
ITEM_NAME_MAX_LENGTH = 120  # copies of the inventory, sized as there
ITEM_SKU_MAX_LENGTH = 40
PACKAGE_NAME_MAX_LENGTH = 60
SUPPLIER_NAME_MAX_LENGTH = 120
MOVEMENT_CODE_MAX_LENGTH = 20  # "MV-..." of the ledger


def format_code(number: int) -> str:
    return f"{CODE_PREFIX}{number:0{CODE_MIN_DIGITS}d}"
```

Os tamanhos copiados do `inventory` são conferidos na implementação contra `inventory/constants.py` (a cópia não pode ser menor que a origem).

### 6.2. Papéis (`dependencies.py` e `errors.py`)

```python
# Who uses Compras (decision 3): admin and stockist; the cook gets 403 FORBIDDEN_ROLE
PurchasingContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]
```

- Rotas só do admin usam `AdminContext` do `auth.public`.
- `errors.forbidden_role()`: `403 FORBIDDEN_ROLE` com o texto do `auth` ("Operação não autorizada para o seu perfil de acesso."), para a regra de papel que depende do estado (Purchasing 04: cancelar recebimento de item já recebido). Mesmo significado, mesmo código (`api-contract.md` §5.2).

### 6.3. Models (`database/model.py`)

```python
class PurchaseStatus(StrEnum):  # decision 12; no "expired" in Onda 2 (decision 13 corrected: drafts have no deadline)
    DRAFT = "draft"  # Rascunho
    PLACED = "placed"  # Feito
    COMPLETED = "completed"  # Concluído
    CANCELLED = "cancelled"  # Cancelado


class PurchaseItemStatus(StrEnum):
    PENDING = "pending"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class ReferenceSource(StrEnum):  # where the reference price came from (decision 11)
    SUPPLIER = "supplier"
    LAST_PURCHASE = "last_purchase"


class ReceiptStatus(StrEnum):
    ACTIVE = "active"  # its Entrada stands
    REVERSED = "reversed"  # its Entrada was reversed (cancel receipt or correction)
```

**`purchases`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`)

| Coluna | Tipo | Nota |
|--------|------|------|
| `code_number` | `Integer` | `CP-0042`; `UNIQUE (company_id, code_number)` |
| `name` | `String(120)` | obrigatório |
| `normalized_name` | `String(120)` | `inventory.public.normalize_name(name)`: busca sem acento da lista (Purchasing 02) |
| `description` | `String(500)` | opcional |
| `status` | `String(12)` | `PurchaseStatus` |
| `created_by_name` | `String(150)` | nome na hora |
| `placed_at`, `placed_by`, `placed_by_name` | | Feito |
| `estimated_total` | `Numeric(14, 2)` | congelado ao confirmar (P-05); `NULL` no rascunho (calculado na leitura) |
| `completed_at` | `DateTime(tz)` | Concluído |
| `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason` | | Cancelado (decisão 18) |

Constraints e índices:
- `UNIQUE (company_id, id)` (`uq_purchases_company_id`): alvo das FKs compostas internas.
- `ck_purchases_status_valid`; `ck_purchases_status_columns`:
  - `draft`: `placed_*`, `completed_at`, `cancelled_*` nulos;
  - `placed`: `placed_*` e `estimated_total` preenchidos; `completed_at` e `cancelled_*` nulos;
  - `completed`: `placed_*` e `completed_at` preenchidos; `cancelled_*` nulos;
  - `cancelled`: os quatro `cancelled_*` preenchidos (de Feito ou Concluído, decisão 18; rascunho não se cancela, é descartado).
- `ck_purchases_name_not_blank`.
- `ix_purchases_company_status_created (company_id, status, created_at)` (lista por status, sem varrer a empresa) e `ix_purchases_company_created (company_id, created_at)` (lista). A busca por nome usa `normalized_name ILIKE` dentro da empresa, como a de insumos; sem índice de texto (o volume de compras por empresa não pede).

**`purchase_items`** (`UUIDPrimaryKeyMixin`, `TenantMixin`; sem `TimestampMixin`: o item muda com a compra)

| Coluna | Tipo | Nota |
|--------|------|------|
| `purchase_id` | `UUID` | FK composta `(company_id, purchase_id)` → `purchases (company_id, id)` `ON DELETE CASCADE` |
| `position` | `Integer` | ordem na tela; `UNIQUE (purchase_id, position)` |
| `item_id` | `UUID` | FK composta `(company_id, item_id)` → `inventory_items (company_id, id)` `RESTRICT`; `UNIQUE (purchase_id, item_id)` |
| `item_name`, `item_sku` | `String(120)`, `String(40)` | cópia (T-02) |
| `unit`, `base_unit` | `String(2)` | unidade de exibição e base do insumo, cópia |
| `quantity` | `Numeric(12, 3)` | como digitada |
| `input_unit` | `String(2)` | unidade digitada; ou |
| `package_id`, `package_name`, `package_factor` | `UUID`, `String(60)`, `Numeric(20, 4)` | embalagem (cópia; `package_id` opaco, sem FK) |
| `quantity_base` | `Numeric(20, 4)` | na unidade-base |
| `supplier_id` | `UUID` | opcional; FK composta `(company_id, supplier_id)` → `suppliers (company_id, id)` `RESTRICT` |
| `supplier_name` | `String(120)` | cópia |
| `reference_price` | `Numeric(20, 8)` | R$ por unidade-base (decisão 11) |
| `reference_source` | `String(20)` | `ReferenceSource` |
| `estimated_total` | `Numeric(14, 2)` | `quantity_base × reference_price` |
| `status` | `String(10)` | `PurchaseItemStatus`, padrão `pending` |
| `missed_delivery_id` | `UUID` | opcional; a entrega em que o item "não veio" (Revisão 1); FK composta `(company_id, missed_delivery_id)` → `purchase_deliveries (company_id, id)` `RESTRICT`; só em item `pending`; limpo quando o item é recebido |
| `cancelled_at`, `cancelled_by`, `cancelled_by_name`, `cancel_reason` | | item cancelado: recebimento estornado (decisão 16) ou compra concluída com o item pendente (Purchasing 04) |

Constraints: `UNIQUE (company_id, id)`; `ck_..._unit_or_package` (`(input_unit IS NULL) <> (package_id IS NULL)`, e `package_name`/`package_factor` juntos com `package_id`); `ck_..._quantity_positive`; `ck_..._supplier_name` (`(supplier_id IS NULL) = (supplier_name IS NULL)`); `ck_..._reference` (`reference_price`, `reference_source` e `estimated_total` todos nulos ou todos preenchidos); `ck_..._status_valid`; `ck_..._cancel_columns` (`status = 'cancelled'` ⇔ os quatro `cancelled_*` preenchidos); `ck_..._missed_pending` (`missed_delivery_id IS NULL OR status = 'pending'`); índice `(company_id, item_id)`.

**`purchase_deliveries`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): uma entrega de um fornecedor (Revisão 1). Um recebimento sempre pertence a uma entrega.

| Coluna | Tipo | Nota |
|--------|------|------|
| `purchase_id` | `UUID` | FK composta `(company_id, purchase_id)` → `purchases (company_id, id)` `RESTRICT` (compra com entrega não se descarta; só rascunho se descarta) |
| `supplier_id` | `UUID` | opcional: o fornecedor do Pedido que recebeu; `NULL` = "Sem fornecedor"; FK composta → `suppliers` `RESTRICT` |
| `supplier_name` | `String(120)` | cópia; `ck_..._supplier_name` (`(supplier_id IS NULL) = (supplier_name IS NULL)`) |
| `received_at` | `DateTime(tz)` | quando chegou (a data do fato das Entradas) |
| `received_by_name` | `String(150)` | quem registrou a entrega |

`UNIQUE (company_id, id)` (`uq_purchase_deliveries_company_id`, alvo das FKs de `purchase_items` e `purchase_receipts`); índice `(company_id, purchase_id)`. A entrega não tem status: ela só existe quando gravou pelo menos uma Entrada (Purchasing 04).

**`purchase_receipts`** (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `TenantMixin`, `AuditMixin`): o aceite de um item numa entrega (decisão 15) e a Entrada dele.

| Coluna | Tipo | Nota |
|--------|------|------|
| `purchase_id` | `UUID` | FK composta → `purchases` `RESTRICT` |
| `purchase_item_id` | `UUID` | FK composta `(company_id, purchase_item_id)` → `purchase_items (company_id, id)` `RESTRICT` |
| `delivery_id` | `UUID` | a entrega (Revisão 1); FK composta `(company_id, delivery_id)` → `purchase_deliveries (company_id, id)` `RESTRICT`; obrigatório. A correção grava o recebimento novo na **mesma** entrega do antigo |
| `movement_id`, `movement_code` | `UUID`, `String(20)` | a Entrada; FK `stock_movements.id` `RESTRICT`; `UNIQUE` |
| `quantity`, `input_unit`, `package_id`, `package_name`, `package_factor` | | como digitado no recebimento (pode diferir da compra) |
| `quantity_base` | `Numeric(20, 4)` | da Entrada |
| `total_value`, `unit_cost` | `Numeric(14, 2)`, `Numeric(20, 8)` | da Entrada (preço pago) |
| `supplier_id` | `UUID` | fornecedor da Entrada (o do item); FK composta → `suppliers` `RESTRICT` |
| `received_at` | `DateTime(tz)` | data do fato da Entrada |
| `received_by_name` | `String(150)` | quem aceitou |
| `status` | `String(10)` | `ReceiptStatus` |
| `reversed_at`, `reversed_by`, `reversed_by_name`, `reversal_reason` | | estorno (decisões 16 e 17) |
| `reversal_movement_id`, `reversal_movement_code` | `UUID`, `String(20)` | a linha de estorno; FK `stock_movements.id` `RESTRICT` |
| `replaces_receipt_id` | `UUID` | correção: o recebimento novo aponta para o estornado (decisão 17); FK para a própria tabela; `UNIQUE` |

Constraints: `ck_..._status_valid`; `ck_..._reversal_columns` (`status = 'reversed'` ⇔ os seis `reversed_*`/`reversal_*` preenchidos); `ck_..._unit_or_package`; `ck_..._not_self` (`replaces_receipt_id <> id`); **índice único parcial** `uq_purchase_receipts_active_item (purchase_item_id) WHERE status = 'active'` (um recebimento ativo por item: idempotência sob corrida, Purchasing 04 §6.4); índices `(company_id, purchase_id)` e `(company_id, delivery_id)`.

**`purchase_counters`**: `company_id` (PK, FK `companies.id` `RESTRICT`), `last_number Integer`.

- FKs para tabelas de outro módulo pelo nome em string (`backend-architecture.md` §4.4); nenhum import do `inventory` no model.
- Enums com `_values(...)` no `CHECK`, como no `stock_count`.

### 6.4. `repository.next_code_number`

```python
async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back creation gives the number back."""
```

### 6.5. Migração (`purchasing: create purchases`)

- `upgrade()`: cria `purchase_counters`, `purchases`, `purchase_deliveries`, `purchase_items` e `purchase_receipts`, nessa ordem (a entrega vem antes do item, que aponta para ela), com os nomes da `NAMING_CONVENTION`.
- `downgrade()`: apaga as cinco na ordem inversa. **Apaga todas as compras** (confirmação do usuário antes de validar o `downgrade`, `AGENT.md` §6.2).
- Encadeada na migração da Inventory 54 (a última da Onda 1). Gerada por `autogenerate` e revista à mão (skill `migration`); validada no Postgres local (`_shared/2026-10-08-host-alembic-uses-neon.md`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CP-NNNN` por empresa, sem ano, 4 dígitos mínimos, contador por upsert | Decisão 10; precedente do contador da produção (número volta no rollback) |
| D2 | Sem "Expirado" e sem prazo na Onda 2; rascunho descartado é apagado | Q3′ A (decisão 13 corrigida): o rascunho fica até "Feito" ou descarte; não tem Entrada nem histórico a guardar. "Expirado" volta só com a recorrência (Onda 3, R-04), com a migração dela |
| D3 | Item guarda cópia do insumo, embalagem, fornecedor e preço de referência | Decisão 10 e T-02 (histórico imutável); a cópia congela ao confirmar (Purchasing 02 §6.4) |
| D4 | Recebimento em tabela própria, com a Entrada e o estorno dela | Decisão 17 (vínculo estorno ↔ Entrada nova sem mexer no livro); um item pode ter vários recebimentos ao longo das correções, só um ativo |
| D5 | FKs compostas para `inventory_items` e `suppliers`; simples para `stock_movements` | Mesmo padrão das tabelas de fornecedor (Inventory 53 D1); o livro não tem `UNIQUE (company_id, id)` e a Entrada é criada na mesma transação pelo contrato |
| D9 | Entrega em tabela própria; o Pedido do fornecedor não tem tabela | **Revisão 1.** A entrega é o único fato novo a guardar (quem, quando, de qual fornecedor, quais recebimentos); o Pedido é só o agrupamento das linhas por fornecedor, derivado na leitura (usuário) |
| D6 | `package_id` sem FK, com nome e fator copiados | A embalagem pode ser editada depois; a compra mostra a de então (T-02) |
| D7 | Cancelar vale de Feito e Concluído (sem Entrada ativa); rascunho é descartado | Decisão 18; uma compra concluída registrado por engano é desfeito estornando e cancelando. Rascunho não deixa rastro (Q3′ A) |
| D8 | Até 100 itens por compra | Mesmo teto do `page_size` e da gravação única de fornecedor; a transação de gravar o rascunho tem limite |

> **Revisão 2 (2026-12-18) — implementação:** (1) `tests/modules/purchasing/__init__.py` não foi criado: as pastas de teste do projeto são pacotes de namespace (aprendizado `_shared/2026-10-07`, nomes únicos). (2) **Divergência registrada, sem alterar o esquema:** o caso 18 pede que uma entrega da compra A apontada por item ou recebimento da compra B seja barrada, mas a FK composta do §6.3 é `(company_id, delivery_id)` e só barra a **outra empresa**. A mesma empresa, outra compra, passa. A regra "a entrega é da mesma compra" fica para o recebimento (Purchasing 04); o teste cobre o que o esquema garante. Se o usuário quiser a garantia no banco, é uma FK `(company_id, purchase_id, delivery_id)` com `UNIQUE` correspondente, numa revisão nova da migração. (3) Caso 06: o Postgres cita a primeira constraint que falha; para `status = 'expired'` vale `status_valid` ou `status_columns`. (4) `downgrade` provado por diff de schema num banco de teste isolado (caso 16); o `downgrade -1` manual no banco de desenvolvimento não foi rodado (pede confirmação, AGENT.md §6.2).

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/README.md`: o módulo ganha backend.
- `rules/backend-architecture.md` §4: `purchasing` com `public.py` vazio e dependências `auth`, `inventory`, `stock_count`.
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md` (criados ao concluir a primeira spec do módulo).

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
| 07 | Item com unidade **e** embalagem; sem nenhuma | `IntegrityError` |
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
