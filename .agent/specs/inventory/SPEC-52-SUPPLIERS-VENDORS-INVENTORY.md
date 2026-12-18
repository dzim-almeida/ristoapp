# Inventory 52 — Fornecedores e vendedores

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (aprovada em 2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | Nenhuma spec nova. Usa `core/validators` (`BRPhone`) e a estrutura do `inventory` (Inventory 01 a 51) |
| Bloqueia     | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (vínculo e preço), [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (fornecedor na Entrada); spec de frontend das telas de Fornecedores (fase 4 da série, depois do design) |
| Referência   | [Acordo de Compras](../../docs/purchasing/ACORDO.md) decisões 3, 7 e 8; [V2](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01, F-02, F-05 e Q-05; [índice da série](../purchasing/README.md). Sem frame: o design vem depois das specs de backend (skill `series`, fase 3) |

> **Aprovada (2026-12-18):** o usuário aprovou a spec com as recomendações A das perguntas Q1 (FK composta), Q2 (preço volta no estorno), Q3 (fachada interna `supplier_bridge`) e Q4 (admin e estoquista mudam a situação) e as decisões leves.

---

## 1. Objetivo

O restaurante cadastra seus **fornecedores** (nome, descrição, Ativo/Inativo, nunca excluídos) e os **vendedores** de cada um (nome e telefone brasileiro), com **um vendedor principal**. A lista de fornecedores tem busca por fornecedor ou vendedor, filtro de situação, vendedor principal e número de insumos vinculados. Admin e estoquista operam; o cozinheiro não acessa.

O fornecedor mora no `inventory` (decisão 7), em tabelas sem prefixo `inventory_` e em arquivos próprios, para que uma extração futura para um módulo próprio seja barata.

## 2. Escopo

**Dentro do escopo**
- Tabelas `suppliers` e `supplier_vendors`, com a migração.
- Rotas de fornecedor: lista, cadastro (com vendedores), detalhe, edição, situação.
- Rotas de vendedor: incluir, editar, tornar principal, remover.
- `item_count` na lista e no detalhe, contado de `supplier_items` (tabela da [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md)). Nesta spec o contador é sempre `0`; a 53 liga a contagem (§6.4).
- A fachada interna `services/supplier_bridge.py` nasce aqui, vazia de regra, com o teste de arquitetura que a protege (§6.7; Q3).

**Fora do escopo**
- Vínculo insumo × fornecedor e preço: [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md).
- Fornecedor na Entrada: [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md).
- Telas: spec de frontend da série, depois do design.
- Auditoria das edições de fornecedor e vendedor (o documento original pedia; a V2 não traz, e "tudo que o escopo não cita saiu do MVP"). Registrado em §7 (D9).
- Aviso de nome parecido (o documento original §9): fica para o design; o backend recusa só o nome igual (D4).
- Busca por telefone: telefone é dado pessoal e não vai em query string (`api-contract.md` §1.5). Registrado em §7 (D6).
- Exclusão de fornecedor: nunca (decisão 8). Inativar é o caminho.
- Compra avulsa a partir do fornecedor, WhatsApp, "insumos abaixo dos limites" na lista: fora do MVP (V2 §11).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/supplier_model.py` | criar | `Supplier`, `SupplierVendor` (§6.1) |
| `backend/src/modules/inventory/database/supplier_repository.py` | criar | Consultas e escritas de fornecedor e vendedor, todas por `company_id` (§6.3) |
| `backend/src/modules/inventory/schemas/suppliers.py` | criar | Requests, query e `Out` (§5) |
| `backend/src/modules/inventory/services/suppliers.py` | criar | Casos de uso (§6.4) |
| `backend/src/modules/inventory/services/supplier_bridge.py` | criar | Fachada interna, vazia nesta spec (§6.7) |
| `backend/src/modules/inventory/routers/suppliers.py` | criar | Rotas do §4 |
| `backend/src/modules/inventory/errors.py` | alterar | Bloco `# --- suppliers (Inventory 52)` (§6.5) |
| `backend/src/modules/inventory/constants.py` | alterar | Bloco de limites de fornecedor (§6.6) |
| `backend/src/main.py` | alterar | `include_router` do `routers/suppliers.py` (composição) |
| `backend/alembic/env.py` | alterar | `import src.modules.inventory.database.supplier_model  # noqa: F401` (composição; sem isso o autogenerate tenta apagar as tabelas) |
| `backend/alembic/versions/<rev>_inventory_create_suppliers.py` | criar | §6.8 |
| `backend/src/modules/inventory/README.md` | alterar | Linhas de `routers/`, `schemas/`, `services/` e `database/` citam fornecedores e a fachada |
| `backend/tests/test_architecture.py` | alterar | Teste novo da fachada (§6.7, caso 30) |
| `backend/tests/modules/inventory/conftest.py` | alterar | Fixtures `make_supplier` e `make_vendor` (empresa A por padrão) |
| `backend/tests/modules/inventory/test_suppliers.py` | criar | Casos 01 a 17 |
| `backend/tests/modules/inventory/test_supplier_vendors.py` | criar | Casos 18 a 27 |
| `backend/tests/modules/inventory/test_suppliers_concurrency.py` | criar | Casos 28 e 29 (`committed_company`) |
| `backend/tests/modules/inventory/test_suppliers_migration.py` | criar | Casos 31 e 32 (Postgres local, padrão de `test_item_groups_cmv_migration.py`) |

Conferido no código (2026-12-18):
- `src/main.py` já aplica `Cache-Control: no-store` a todo `/api/v1/inventory` (`NO_STORE_PREFIXES`): as rotas novas herdam, e o telefone do vendedor não fica em cache.
- `BRPhone` (`core/validators/types.py`) normaliza para só dígitos (DDD + 8 ou 9 dígitos, aceita `+55`) e recusa com "Telefone inválido. Informe DDD e número."; o `users.phone` usa o `CHECK phone ~ '^[0-9]{10,11}$'`, repetido aqui.
- `clean_name`/`normalize_name` (`normalization.py`) e `escape_like` (repositório) são os da busca de categorias e grupos; a busca sem acento usa `normalized_name ILIKE`.
- `InventoryWriterContext` (`dependencies.py`) é admin e estoquista; `require_roles` recusa com `403 FORBIDDEN_ROLE`.
- Head do Alembic: `da9b1aaa41cd` (`uv run alembic heads`). Se outra migração entrar antes, encadear no head do momento.
- Nenhum teste de hoje quebra: as tabelas e rotas são novas, e o `test_inventory_public` não muda (nada entra no `public.py` nesta spec).

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas as rotas: `InventoryWriterContext` (admin e estoquista; **cozinheiro `403 FORBIDDEN_ROLE`**, decisão 3). Rotas estáticas antes das com `{supplier_id}`.

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /suppliers` | `200` | `PaginatedResponse[SupplierListOut]`; query `ListSuppliersQuery` |
| `POST /suppliers` | `201` | `SuccessResponse[SupplierOut]` |
| `GET /suppliers/{supplier_id}` | `200` | `SuccessResponse[SupplierOut]` |
| `PATCH /suppliers/{supplier_id}` | `200` | `SuccessResponse[SupplierOut]` |
| `PATCH /suppliers/{supplier_id}/status` | `200` | `SuccessResponse[SupplierOut]` |
| `POST /suppliers/{supplier_id}/vendors` | `201` | `SuccessResponse[SupplierOut]` (o fornecedor inteiro, como as embalagens devolvem o `ItemOut`) |
| `PATCH /suppliers/{supplier_id}/vendors/{vendor_id}` | `200` | `SuccessResponse[SupplierOut]` |
| `POST /suppliers/{supplier_id}/vendors/{vendor_id}/primary` | `200` | `SuccessResponse[SupplierOut]` |
| `DELETE /suppliers/{supplier_id}/vendors/{vendor_id}` | `204` | Sem corpo |

Ordem fixa da lista: `normalized_name`, depois `id`. Sem `sort` (D5).

Erros:

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | — | Fornecedor inexistente ou de outra empresa |
| `SUPPLIER_ALREADY_EXISTS` | `409` | `name` | Mesmo nome normalizado na empresa (ativo ou inativo; a mensagem diz qual) |
| `VENDOR_NOT_FOUND` | `404` | — | Vendedor inexistente, de outro fornecedor ou de outra empresa |
| `VENDOR_LIMIT_REACHED` | `409` | — | Já há 10 vendedores no fornecedor |
| `VENDOR_IS_PRIMARY` | `409` | — | Remover o principal enquanto há outros vendedores |
| `VALIDATION_ERROR` | `422` | por campo | Corpo inválido: nome curto ou longo, telefone inválido, mais de um principal no cadastro, mais de 10 vendedores no cadastro, campo extra, `status` fora do enum |
| `FORBIDDEN_ROLE` | `403` | — | Cozinheiro, em qualquer rota |

Mensagens (texto de tela, PT-BR):

| Código | Mensagem |
|--------|----------|
| `SUPPLIER_NOT_FOUND` | "Fornecedor não encontrado." |
| `SUPPLIER_ALREADY_EXISTS` | "Já existe um fornecedor com este nome." · inativo: "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro." |
| `VENDOR_NOT_FOUND` | "Vendedor não encontrado." |
| `VENDOR_LIMIT_REACHED` | "Limite de 10 vendedores por fornecedor atingido." |
| `VENDOR_IS_PRIMARY` | "Escolha outro vendedor principal antes de remover este." |

## 5. Schemas (`schemas/suppliers.py`)

Mensagens de validação vão ao usuário final (`422 error.details`): PT-BR. Identificadores e comentários em inglês.

```python
SupplierName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=SUPPLIER_NAME_MAX_LENGTH)
]
SupplierDescription = Annotated[
    Annotated[str, StringConstraints(max_length=SUPPLIER_DESCRIPTION_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),  # from schemas/items.py: an empty text means "not informed"
]
VendorName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=VENDOR_NAME_MAX_LENGTH)
]


class SupplierStatusFilter(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListSuppliersQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    # Supplier name or vendor name, without accents (D6); never the phone (api-contract §1.5)
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SUPPLIER_NAME_MAX_LENGTH)] = None
    status: SupplierStatusFilter | None = None  # None: every supplier

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class VendorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: VendorName
    phone: BRPhone  # digits only after validation (DDD + number)
    is_primary: bool = False


class CreateSupplierRequest(BaseModel):
    # No company_id, created_by nor is_active: a new supplier is always active (original doc §3)
    model_config = ConfigDict(extra="forbid")

    name: SupplierName
    description: SupplierDescription = None
    vendors: Annotated[list[VendorRequest], Field(max_length=VENDORS_PER_SUPPLIER_MAX)] = []

    @model_validator(mode="after")
    def at_most_one_primary(self) -> Self:
        if sum(vendor.is_primary for vendor in self.vendors) > 1:
            raise field_error(type(self).__name__, ("vendors",), "Escolha um só vendedor principal.", None)
        return self


class UpdateSupplierRequest(BaseModel):
    """Only the fields sent change; description null clears it."""

    model_config = ConfigDict(extra="forbid")

    name: SupplierName | None = None
    description: SupplierDescription = None


class SupplierStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class UpdateVendorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: VendorName | None = None
    phone: BRPhone | None = None


class VendorOut(BaseModel):
    id: uuid.UUID
    name: str
    phone: str  # digits only; the screen formats it
    is_primary: bool


class SupplierListOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    primary_vendor: VendorOut | None  # None without vendors
    vendor_count: int
    item_count: int  # linked items, active and inactive (Inventory 53)
    updated_at: datetime


class SupplierOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_active: bool
    vendors: list[VendorOut]  # primary first, then by name
    item_count: int
    created_at: datetime
    updated_at: datetime
```

- `UpdateSupplierRequest.name: null` explícito → `422` ("Informe o nome."): o nome nunca é apagado. Mesmo padrão para `UpdateVendorRequest.name` e `.phone`. Use o aprendizado `_shared/2026-10-08-pydantic-optional-string-constraints.md` (restrições só no ramo `str`).
- `field_error` e `blank_to_none` vêm de `schemas/items.py` (já usados por `schemas/movements.py`).

## 6. Especificação técnica

### 6.1. Models (`database/supplier_model.py`)

```python
"""Suppliers of the inventory module (Inventory 52, purchasing decision 7). Kept apart from model.py so
that a future extraction to a module of their own moves files, not lines."""


class Supplier(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Never deleted: inactivated (purchasing decision 8)."""

    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=SUPPLIER_UNIQUE_NAME_CONSTRAINT),
        # Target of the composite foreign keys that keep a vendor, a link and a price in one company (Q1)
        UniqueConstraint("company_id", "id", name="uq_suppliers_company_id"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(String(SUPPLIER_DESCRIPTION_MAX_LENGTH))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    vendors: Mapped[list[SupplierVendor]] = relationship(lazy="raise", passive_deletes=True)


class SupplierVendor(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "supplier_vendors"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_vendors_supplier_suppliers", ondelete="RESTRICT",
        ),  # fmt: skip
        # One primary per supplier, even under concurrency (purchasing decision 8)
        Index(VENDOR_PRIMARY_INDEX, "supplier_id", unique=True, postgresql_where=text("is_primary")),
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(VENDOR_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(VENDOR_NAME_MAX_LENGTH), nullable=False)  # search (D6)
    phone: Mapped[str] = mapped_column(String(11), nullable=False)  # digits only, Brazilian
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
```

- Constantes de nome de constraint (`SUPPLIER_UNIQUE_NAME_CONSTRAINT = "uq_suppliers_company_normalized_name"`, `VENDOR_PRIMARY_INDEX = "uq_supplier_vendors_primary"`) ficam no `supplier_model.py`, como as do `model.py`, para o service reconhecer a corrida pelo nome (`categories.constraint_name`).
- A FK composta tem nome explícito: o `NAMING_CONVENTION` usa só a primeira coluna (`company_id`) e daria um nome enganoso.
- Sem índice extra de lista: `uq_suppliers_company_normalized_name` já serve a ordem e o filtro por empresa.

### 6.2. Regras de negócio

1. **Cadastro** (`POST /suppliers`): nasce ativo. Com vendedores e nenhum marcado como principal, o **primeiro** da lista vira o principal (documento original §4: "o primeiro contato pode vir marcado"). Com um marcado, ele é o principal. Fornecedor sem vendedor é válido (D3).
2. **Nome único** por empresa, pela forma normalizada (sem acento, sem caixa, espaços colapsados), ativo ou inativo (D4).
3. **Situação**: `PATCH /status` muda `is_active`. O mesmo valor não muda nada (`updated_at` igual). Inativo continua editável (dados e vendedores); só deixa de aparecer em novas escolhas, regra que a Inventory 53 e a 54 aplicam (vínculo novo e Entrada).
4. **Vendedor novo** (`POST /vendors`): até 10 por fornecedor. O primeiro vendedor de um fornecedor vira principal mesmo com `is_primary=false`. Com `is_primary=true`, o principal anterior deixa de ser, na mesma transação.
5. **Tornar principal** (`POST .../primary`): o anterior perde a marca e o escolhido ganha, na mesma transação. Já principal: nada muda.
6. **Remover vendedor**: exclusão física (nada referencia vendedor na Onda 1). O principal só sai se for o único (`409 VENDOR_IS_PRIMARY` com outros). O fornecedor pode ficar sem vendedores.
7. **Toda escrita de vendedor trava o fornecedor** com `FOR NO KEY UPDATE` (`with_for_update(key_share=True)`, aprendizado `_shared/2026-12-12-for-update-parent-deadlocks-fk-insert.md`) e `populate_existing=True` (aprendizado `_shared/2026-11-05-for-update-returns-stale-identity-map.md`) antes de contar vendedores ou mexer no principal. A trava serializa o limite e o principal; o índice parcial é a última defesa. A edição e a situação do fornecedor usam a mesma trava.
8. `created_by` vem do contexto; `company_id` só do `SecurityContext`. Toda leitura por id filtra `company_id`; fornecedor ou vendedor de outra empresa → `404`.

### 6.3. `database/supplier_repository.py`

```python
async def get_supplier(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, lock: bool = False
) -> Supplier | None:
    """With the vendors (selectinload). lock: FOR NO KEY UPDATE of the supplier row only (§6.2.7)."""


async def find_supplier_by_name(session, *, company_id, normalized_name) -> Supplier | None: ...


async def list_suppliers(
    session, *, company_id, search: str | None, status: SupplierStatusFilter | None, offset: int, limit: int
) -> tuple[list[SupplierListRow], int]:
    """One page plus the total. SupplierListRow: supplier, primary vendor (or None), vendor count and
    item count, in a fixed number of queries (never one per row). search: supplier normalized_name
    ILIKE, or EXISTS a vendor of the supplier whose normalized_name ILIKE (escape_like)."""


async def count_vendors(session, *, company_id, supplier_id) -> int: ...
async def get_vendor(session, *, company_id, supplier_id, vendor_id) -> SupplierVendor | None: ...
async def clear_primary(session, *, company_id, supplier_id) -> None:
    """UPDATE ... SET is_primary = false WHERE company_id AND supplier_id AND is_primary."""
async def add_supplier(session, supplier) -> Supplier: ...
async def add_vendor(session, vendor) -> SupplierVendor: ...
async def delete_vendor(session, vendor) -> None: ...
```

- `item_count` desta spec vem de uma função `count_items_by_supplier(session, *, company_id, supplier_ids) -> dict[uuid.UUID, int]` que devolve `{}` até a Inventory 53 criar `supplier_items` e trocar o corpo (§6.4).
- `escape_like` é o do `database/repository.py`; o repositório de fornecedor o importa de lá (mesmo módulo, camada igual).

### 6.4. `services/suppliers.py`

```python
async def list_suppliers(session, ctx, query: ListSuppliersQuery) -> tuple[list[SupplierListOut], int]: ...
async def create_supplier(session, ctx, payload: CreateSupplierRequest) -> SupplierOut: ...
async def get_supplier_out(session, ctx, supplier_id) -> SupplierOut: ...
async def update_supplier(session, ctx, supplier_id, payload: UpdateSupplierRequest) -> SupplierOut: ...
async def set_supplier_status(session, ctx, supplier_id, payload: SupplierStatusRequest) -> SupplierOut: ...
async def add_vendor(session, ctx, supplier_id, payload: VendorRequest) -> SupplierOut: ...
async def update_vendor(session, ctx, supplier_id, vendor_id, payload: UpdateVendorRequest) -> SupplierOut: ...
async def make_primary(session, ctx, supplier_id, vendor_id) -> SupplierOut: ...
async def remove_vendor(session, ctx, supplier_id, vendor_id) -> None: ...
```

- Cada caso de uso faz um `commit` e devolve o `Out` relido (`get_supplier_out`).
- Nome duplicado: confere antes (`find_supplier_by_name`, para dizer ativo ou inativo) e trata a corrida pelo `IntegrityError` com o nome da constraint (`categories.constraint_name`), com a mesma resposta (`409 SUPPLIER_ALREADY_EXISTS`).
- Troca do principal: `clear_primary` e depois marca o escolhido, com `session.flush()` entre os dois para o índice parcial nunca ver dois principais.
- Logs só com ids (`company_id`, `supplier_id`, `vendor_id`, `actor_id`): nunca nome nem telefone (`backend-architecture.md` §6, "Logs").

### 6.5. `errors.py`

Bloco novo `# --- suppliers (Inventory 52)` com `supplier_not_found()`, `supplier_already_exists(*, inactive: bool)`, `vendor_not_found()`, `vendor_limit_reached()`, `vendor_is_primary()`, nos códigos e mensagens do §4. A Inventory 53 e a 54 acrescentam no mesmo bloco.

### 6.6. `constants.py`

```python
# --- suppliers (Inventory 52) ---
SUPPLIER_NAME_MAX_LENGTH = 120  # 2 to 120 characters (original doc §3)
SUPPLIER_DESCRIPTION_MAX_LENGTH = 500
VENDOR_NAME_MAX_LENGTH = 150  # as PersonName
VENDORS_PER_SUPPLIER_MAX = 10
```

### 6.7. Fachada interna (`services/supplier_bridge.py`) e teste de arquitetura (Q3, recomendação A)

A decisão 7 pede que "o resto do `inventory` use fornecedor só por funções de um bloco dedicado". Importar o `public.py` de dentro do próprio módulo cria import circular (`public.py` importa `services/movements.py`). Por isso:

- `services/supplier_bridge.py` é a **única porta** pela qual o resto do `inventory` (insumos, movimentações, livro-razão) usa fornecedor. Nesta spec ela nasce só com a docstring e `__all__ = []`; a 53 e a 54 acrescentam as funções.
- Os **arquivos de fornecedor** são: `database/supplier_model.py`, `database/supplier_repository.py`, `schemas/suppliers.py`, `services/suppliers.py`, `services/supplier_items.py` (Inventory 53), `services/supplier_bridge.py` e `routers/suppliers.py`.
- Teste novo em `tests/test_architecture.py` (caso 30): nenhum arquivo de `src/modules/inventory/` **fora** desse conjunto importa um arquivo de fornecedor que não seja `services/supplier_bridge.py`. Exceção: `public.py`, que pode reexportar da fachada.
- Os arquivos de fornecedor podem importar o resto do `inventory` (insumos, unidades, erros, `lock_item`): a direção é fornecedor → estoque, como será depois da extração (`purchasing → inventory`).
- O `public.py` só ganha o que outro módulo usa (YAGNI, `backend-architecture.md` §4.2): na Onda 1, as duas funções da decisão 5 ([Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md)). Leituras de fornecedor para o `purchasing` entram nas specs da Onda 2.

### 6.8. Migração (`inventory: create suppliers`)

- `upgrade()`: cria `suppliers` (com `uq_suppliers_company_normalized_name`, `uq_suppliers_company_id`, `ck_suppliers_name_not_blank`, FKs de `TenantMixin`/`AuditMixin`) e `supplier_vendors` (FK composta, índice parcial `uq_supplier_vendors_primary`, `ck_supplier_vendors_phone_digits`, `ck_supplier_vendors_name_not_blank`, índice em `supplier_id` e em `company_id`).
- `downgrade()`: apaga `supplier_vendors` e `suppliers`, nessa ordem. **Apaga os dados das duas tabelas**: a validação do `downgrade` pede confirmação do usuário (`AGENT.md` §6.2).
- Revisar o autogenerate à mão (skill `migration`): nomes das constraints, a FK composta e o índice parcial com `postgresql_where`.
- Depois: `uv run alembic check` sem operações pendentes.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rotas em `/api/v1/inventory/suppliers` e arquivos próprios (`*_model`, `*_repository`, `schemas/suppliers.py`, `services/suppliers.py`, `routers/suppliers.py`) | Decisão 7 e §3 do acordo: fornecedor no `inventory`, pronto para extração |
| D2 | Todas as rotas para admin e estoquista, inclusive a situação; cozinheiro `403` | Decisão 3 (admin e estoquista operam Compras; o cozinheiro não acessa). O documento original reservava a inativação ao gerente "até validação final": pergunta **Q4**, recomendação A (aprovada) |
| D3 | Fornecedor pode existir sem vendedor e sem insumo | Decisão 8 e Q-05 da V2 (sem insumo); sem vendedor pela mesma lógica: o contato não é necessário para receber |
| D4 | Nome único por empresa pela forma normalizada, ativo ou inativo; nome parecido fica para a tela | Evita dois cadastros do mesmo fornecedor; o aviso de "possível duplicado" do documento original é de interface |
| D5 | Lista em ordem fixa (nome, depois id), sem `sort` | A V2 (F-05) não pede ordenação; o documento original pedia, mas saiu do MVP |
| D6 | Busca pelo nome do fornecedor ou do vendedor, sem acento, com `normalized_name` também no vendedor; nunca pelo telefone | F-05; telefone em query string é proibido (`api-contract.md` §1.5) |
| D7 | Primeiro vendedor vira principal; principal único por índice parcial e trava do fornecedor | Decisão 8 ("um principal") e documento original §4 |
| D8 | Vendedor sai por exclusão física; o principal só sai sozinho | Nada referencia vendedor na Onda 1; o pedido (Onda 2) guarda o fornecedor, não o vendedor (decisão 10) |
| D9 | Sem trilha de auditoria de fornecedor e vendedor no MVP; `created_by` e `updated_at` ficam nas linhas | A V2 não traz auditoria de fornecedor ("tudo que o escopo não cita saiu do MVP"); o `inventory_audit_logs` é do insumo (índice por `item_id`, `CHECK` de `entity_type`) e misturá-lo encareceria a extração. O preço tem histórico próprio (Inventory 53) |
| D10 | FK composta `(company_id, supplier_id)` → `suppliers(company_id, id)` | Pergunta **Q1**, recomendação A (aprovada): o banco garante que vendedor, vínculo e preço nunca cruzam empresas; a checagem no service continua |
| D11 | Fachada interna `services/supplier_bridge.py` com teste de arquitetura | Pergunta **Q3**, recomendação A (aprovada) (§6.7) |

## 8. Ajustes em outras specs e docs (ao concluir)

- `docs/inventory/SUMMARY.md` e `CHANGELOG.md` (fornecedores e vendedores).
- `rules/backend-architecture.md` §4: parágrafo "Fornecedores (Inventory 52 a 54)" com a fachada e o conjunto de arquivos (a regra cita os contratos de cada módulo).
- `CODEMAP.md`: linha do `purchasing` passa a citar o backend de fornecedores no `inventory`.
- `specs/purchasing/README.md`: situação da spec.

## 9. Critérios de aceite

- [ ] Admin e estoquista cadastram, leem, editam, inativam e reativam fornecedores; o cozinheiro recebe `403` em toda rota (casos 01 a 12).
- [ ] Nome único por empresa, também sob corrida (casos 04, 05 e 28).
- [ ] Lista com busca por fornecedor ou vendedor, filtro de situação, vendedor principal, `vendor_count` e `item_count`, paginada (casos 13 a 16).
- [ ] Vendedores com telefone brasileiro, até 10, um principal, remoção com a regra do principal, também sob corrida (casos 18 a 27 e 29).
- [ ] Isolamento: nada de outra empresa é lido ou alterado (casos 17 e 27).
- [ ] Fachada protegida pelo teste de arquitetura (caso 30).
- [ ] Migração sobe e desce (casos 31 e 32); `uv run alembic check` sem pendências.
- [ ] Suíte completa do backend verde (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

### `test_suppliers.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin `POST /suppliers` só com nome | `201`, `is_active=true`, `vendors=[]`, `item_count=0`, `description=null` |
| 02 | Estoquista `POST /suppliers` com dois vendedores, nenhum principal | `201`; o primeiro da lista é o principal; `vendors` com o principal primeiro |
| 03 | Cadastro com o segundo vendedor marcado como principal | Só ele é principal |
| 04 | Nome igual a um existente com acento e caixa diferentes ("Açougue  Bom" × "acougue bom") | `409 SUPPLIER_ALREADY_EXISTS`, `field=name`, mensagem do ativo |
| 05 | Nome igual a um inativo | `409`, mensagem do inativo |
| 06 | Corpo inválido: nome com 1 caractere ou 121; telefone "123"; dois principais; 11 vendedores; `is_active` no corpo; `company_id` no corpo | `422 VALIDATION_ERROR` com o campo |
| 07 | `GET /suppliers/{id}` | `200` com vendedores (principal primeiro, depois por nome) e telefone só dígitos (`"+55 (11) 98765-4321"` entra como `"11987654321"`) |
| 08 | `PATCH /suppliers/{id}` com `description: null` | Descrição apagada; nome igual |
| 09 | `PATCH` com `name: null` | `422` |
| 10 | `PATCH /status` `false`, depois `true` | `200` em cada; o mesmo valor de novo não muda `updated_at` |
| 11 | Fornecedor inativo: editar nome e incluir vendedor | `200`/`201` (inativo continua editável) |
| 12 | Cozinheiro em cada rota do §4 | `403 FORBIDDEN_ROLE` |
| 13 | `GET /suppliers` sem filtro | Todos, em ordem de nome; `meta` certo; `primary_vendor`, `vendor_count`, `item_count=0` |
| 14 | `search` pelo nome do fornecedor sem acento e pelo nome de um vendedor | Acha nos dois casos; `search` em branco é ignorado |
| 15 | `status=active` e `status=inactive`; `status=outro` | Só os pedidos; `422` no valor fora do enum |
| 16 | Página 2 com `page_size=1` | Um fornecedor, `total_items` certo |
| 17 | Isolamento: fornecedor da empresa B em `GET`, `PATCH`, `/status` e na lista da empresa A | `404 SUPPLIER_NOT_FOUND`; fora da lista |

### `test_supplier_vendors.py`

| # | Caso | Esperado |
|---|------|----------|
| 18 | Primeiro vendedor de um fornecedor sem vendedores, `is_primary=false` | `201`, vira principal |
| 19 | Segundo vendedor com `is_primary=true` | Ele é o principal; o anterior não |
| 20 | 11º vendedor | `409 VENDOR_LIMIT_REACHED` |
| 21 | `PATCH` de nome e telefone; telefone inválido | `200`; `422` com `field=phone` |
| 22 | `POST .../primary` num não principal; no já principal | Troca; nada muda |
| 23 | Remover vendedor não principal | `204`; some do detalhe |
| 24 | Remover o principal com outros vendedores | `409 VENDOR_IS_PRIMARY` |
| 25 | Remover o principal único | `204`; fornecedor sem vendedores, `primary_vendor=null` na lista |
| 26 | Vendedor de outro fornecedor da mesma empresa na rota deste | `404 VENDOR_NOT_FOUND` |
| 27 | Isolamento: vendedor e fornecedor da empresa B | `404` |

### `test_suppliers_concurrency.py` (`committed_company`, provado com as travas desligadas por um plugin no scratchpad)

| # | Caso | Esperado |
|---|------|----------|
| 28 | Dois `POST /suppliers` com o mesmo nome ao mesmo tempo | Um `201` e um `409 SUPPLIER_ALREADY_EXISTS`, nunca `500` |
| 29 | Dois `POST .../primary` de vendedores diferentes ao mesmo tempo; e dois `POST /vendors` com 9 já cadastrados | Sempre um só principal; no limite, um `201` e um `409 VENDOR_LIMIT_REACHED` |

### `tests/test_architecture.py`

| # | Caso | Esperado |
|---|------|----------|
| 30 | Arquivos do `inventory` fora do conjunto de fornecedor (§6.7) | Nenhum importa arquivo de fornecedor além de `services/supplier_bridge.py`; `public.py` é a exceção |

### `test_suppliers_migration.py` (Postgres local, `skipif TEST_DB != "local"`)

| # | Caso | Esperado |
|---|------|----------|
| 31 | `upgrade` a partir de `da9b1aaa41cd` | Tabelas, constraints com os nomes do §6.1, índice parcial do principal |
| 32 | `downgrade` | Tabelas removidas; o resto do schema igual ao de antes (diff do schema, aprendizado `_shared/2026-12-04-downgrade-checked-by-schema-diff.md`) |
