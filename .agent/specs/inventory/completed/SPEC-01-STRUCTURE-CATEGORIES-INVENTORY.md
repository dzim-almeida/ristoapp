# Inventory 01 — Estrutura do módulo, categorias e log de auditoria

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`SecurityContext`, mixins de tenant), CORE-01 |
| Bloqueia     | Inventory 02, Inventory 06 |
| Referência   | [acordo do `inventory`](../../../docs/inventory/ACORDO.md) decisões 1, 2, 3, 13, 16, 17, 18, 19; plano do time ([`README.md`](../../../docs/inventory/README.md)) §2 e §8 |

> **Revisão 1 (2026-10-07) — exceção do trigger (verificação ao escrever a Inventory 02):** o `RAISE` do PL/pgSQL (SQLSTATE `P0001`) chega pelo psycopg 3 como `psycopg.errors.RaiseException`, subclasse de `ProgrammingError`, e o SQLAlchemy o entrega como `sqlalchemy.exc.ProgrammingError`, **não** `InternalError`. Onde esta spec diz `InternalError` (§6.3, D10 e casos 10 a 12), leia-se `ProgrammingError`. A conclusão não muda: não é `IntegrityError`, então nunca é confundido com duplicidade e sobe como `500`.

> **Revisão 2 (2026-10-07) — log de auditoria ligado ao insumo (Inventory 04 §8, aprovada pelo usuário):** (1) `InventoryAuditLog` ganha `item_id: Mapped[uuid.UUID | None]` (`UUID`, sem FK, como `entity_id`): o próprio insumo quando `entity_type = item`, o insumo dono quando `package`, `NULL` para categoria; e `entity_name: Mapped[str]` (`String(120)`, `NOT NULL`): o nome da entidade no momento da ação, para o histórico mostrar o nome mesmo depois de exclusão ou renomeação. (2) O índice `ix_inventory_audit_logs_entity` sai; entra `Index("ix_inventory_audit_logs_item", "company_id", "item_id", "created_at")`, o único usado por uma leitura (histórico do insumo, Inventory 04). (3) `audit.record(...)` ganha os parâmetros obrigatórios `item_id: uuid.UUID | None` e `entity_name: str`. As categorias passam `item_id=None` e `entity_name` com o nome depois da ação (no `update`, o nome novo; no `delete`, o nome apagado). (4) Casos 08 e 09 inserem os dois campos; os casos 34, 38, 45 e 48 conferem `entity_name` e `item_id = null` nos registros de categoria.

> **Revisão 3 (2026-10-07) — implementação:** (1) `tests/modules/inventory/test_models.py` passa a ser `test_category_models.py`: o pytest (modo de import padrão, pastas sem `__init__.py`) recusa dois arquivos de teste com o mesmo nome, e já existe `tests/modules/auth/test_models.py` (aprovado pelo usuário). (2) `repository.list_categories` recebe `is_active: bool | None` em vez do `status`: o service traduz o enum, e o repository não depende do schema.

> **Revisão 4 (2026-10-07) — `item_count` e `CATEGORY_IN_USE` entregues pela Inventory 02:** o `CategoryOut` tem `item_count` (insumos ativos e inativos) em todas as rotas, e `DELETE /categories/{category_id}` com insumos responde `409 CATEGORY_IN_USE` (§4.7 deixa de ser futuro). O caso 18 confere a lista exata de campos com `item_count`.

> **Revisão 5 (2026-12-02):** [Inventory 27](./SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md): o nível "crítico" do estoque e o "vence em breve" dos lotes vêm dos parâmetros vigentes da empresa (`settings.public.get_parameters`, lidos uma vez por caso de uso). As constantes `CRITICAL_RATIO` e `EXPIRING_SOON_HOURS` saíram; sem parâmetros confirmados, os valores são os de antes (50% do mínimo e 24 h).

---

## 1. Objetivo

Criar o módulo `inventory` no backend com as duas primeiras tabelas da fase 1:

- **`inventory_categories`:** categorias de insumo de cada restaurante, com cadastro, renomeação, inativação, reativação, exclusão e as categorias sugeridas;
- **`inventory_audit_logs`:** log de auditoria somente-inserção (decisão 2), protegido por trigger no banco (decisão 3), usado já pelas categorias e, nas próximas specs, pelos insumos e embalagens.

Ler categorias é permitido a todos os papéis; escrever, só ao admin (decisão 16).

## 2. Escopo

**Dentro do escopo**
- Estrutura `backend/src/modules/inventory/`, router registrado e `Cache-Control: no-store` em `/api/v1/inventory/*`.
- Normalização de nomes (sem acento, minúsculas, espaços colapsados), reutilizada pelos insumos na Inventory 02.
- Models, migração e triggers das duas tabelas.
- As sete rotas de categorias do acordo §4.1.
- Registro de auditoria de toda escrita em categoria.
- Regra `api-contract`: ordenação e lista sem paginação saem das pendências (§9) e entram no corpo (decisão 18).

**Fora do escopo**
- Bloqueio de exclusão de categoria com insumos (`CATEGORY_IN_USE`) e contagem de insumos por categoria: a tabela de insumos nasce na Inventory 02, que acrescenta os dois (§8).
- Leitura do histórico de auditoria (`GET /items/{item_id}/history`): Inventory 04.
- Decimais como string na regra `api-contract`: Inventory 02, a primeira com valores decimais.
- `inventory/public.py` e `inventory/dependencies.py`: nenhum outro módulo importa o `inventory`, e as dependências de papel desta spec já existem no `auth` (`CurrentContext`, `AdminContext`). Nascem quando houver uso (regra de backend §4.2).
- Tela de categorias: Inventory 06.

---

## 3. Arquivos afetados

```
backend/
├── alembic/
│   ├── env.py                                         # ALTERAR — importa os models do inventory
│   └── versions/<rev>_inventory_create_categories_and_audit_logs.py  # CRIAR — tabelas, função e triggers (§6.3)
├── src/
│   ├── main.py                                        # ALTERAR — include_router e no-store em /api/v1/inventory (§6.9)
│   └── modules/inventory/
│       ├── constants.py                               # CRIAR — sugeridas, limite, tamanhos (§6.1)
│       ├── normalization.py                           # CRIAR — clean_name, normalize_name (§6.2)
│       ├── errors.py                                  # CRIAR — códigos de erro (§4.8)
│       ├── schema.py                                  # CRIAR — DTOs de categoria (§5)
│       ├── router.py                                  # CRIAR — rotas de categorias (§6.8)
│       ├── services/
│       │   ├── audit.py                               # CRIAR — diff e registro de auditoria (§6.6)
│       │   └── categories.py                          # CRIAR — casos de uso das categorias (§6.7)
│       └── database/
│           ├── model.py                               # CRIAR — InventoryCategory, InventoryAuditLog (§6.4)
│           └── repository.py                          # CRIAR — consultas e escritas (§6.5)
└── tests/modules/inventory/
    ├── conftest.py                                    # CRIAR — empresas, papéis, tokens (§9)
    ├── test_normalization.py                          # CRIAR
    ├── test_category_models.py                        # CRIAR — constraints e triggers (Revisão 3)
    └── test_categories.py                             # CRIAR — rotas
.agent/rules/api-contract.md                           # ALTERAR — §4 e §9 (§6.10)
```

- Sem `__init__.py` nos pacotes novos, seguindo o padrão atual do `auth` e do `team` (Team 01, revisão 1).
- `services/` é pasta desde o início porque a camada já tem dois arquivos (regra de backend §1). `router.py` e `schema.py` têm um assunto só nesta spec e viram pasta na Inventory 02, quando chegam os insumos.
- O logger `src.modules.inventory` e o arquivo `logs/inventory.log` **já existem** em `core/logging.py`: nada muda lá.
- Nenhum arquivo do `auth` ou do `team` muda. O `inventory` importa do `auth` só o `public.py`; o `tests/test_architecture.py` já cobre o módulo novo (é parametrizado pelas pastas de `src/modules/`).

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas as rotas exigem `Authorization: Bearer <access_token>`. Sem token: `401 ACCESS_TOKEN_INVALID`. Escrita com papel diferente de admin: `403 FORBIDDEN_ROLE` (Spec 08 §4). Todas as respostas, inclusive erros, têm `Cache-Control: no-store`.

Formato de categoria (`CategoryOut`):

```json
{
  "id": "7c0e…",
  "name": "Laticínios",
  "is_active": true,
  "created_at": "2026-10-07T13:00:00Z",
  "updated_at": "2026-10-07T13:00:00Z"
}
```

### 4.1. `GET /categories` — todos os papéis

| Parâmetro | Tipo | Padrão | Regra |
|-----------|------|--------|-------|
| `page`, `page_size` | `int` | `1`, `20` | `PaginationParams` (1 a 100) |
| `search` | `str` | — | Parte do nome, **sem diferenciar maiúsculas nem acentos** (`laticinios` acha "Laticínios"). Espaços nas pontas saem; vazio vira "sem busca". Até 80 caracteres. `%` e `_` são literais |
| `status` | `active` \| `inactive` | — | Sem filtro: todas |

Resposta `200`: `PaginatedResponse[CategoryOut]`. Ordem fixa: **ativas primeiro**, depois nome normalizado crescente, `id` como desempate.

### 4.2. `GET /categories/options` — todos os papéis

Só as **ativas**, em ordem de nome normalizado, para o select do formulário de insumo. Resposta `200`: `SuccessResponse[list[CategoryOptionOut]]` com `{ "id", "name" }`. Sem paginação: o limite de 200 categorias por empresa (§6.7) garante o tamanho (decisão 18).

### 4.3. `POST /categories` — admin

```json
{ "name": "Congelados" }
```

Resposta `201`: `SuccessResponse[CategoryOut]`.

| Situação | Resposta |
|----------|----------|
| Nome vazio ou só espaços, acima de 80 caracteres, campo extra | `422 VALIDATION_ERROR` |
| Já existe categoria **ativa** com o mesmo nome normalizado | `409 CATEGORY_ALREADY_EXISTS`, `field: "name"`, "Já existe uma categoria com este nome." |
| Já existe categoria **inativa** com o mesmo nome normalizado | `409 CATEGORY_ALREADY_EXISTS`, `field: "name"`, "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias." |
| A empresa já tem 200 categorias (ativas e inativas) | `409 CATEGORY_LIMIT_REACHED` |

### 4.4. `POST /categories/suggested` — admin

Sem corpo. Cria as categorias sugeridas do plano (§2): Laticínios, Carnes, Hortifrúti, Secos, Bebidas, Descartáveis. Ignora as que já existem pelo nome normalizado, ativas ou inativas (decisão 13). Chamar duas vezes não duplica nada.

Resposta `200`: `SuccessResponse[SuggestedCategoriesOut]`:

```json
{
  "success": true,
  "data": {
    "created": [ { "id": "…", "name": "Carnes", "is_active": true, "created_at": "…", "updated_at": "…" } ],
    "skipped": ["Laticínios"]
  }
}
```

- `created`: na ordem da lista sugerida. `skipped`: os nomes sugeridos que já existiam, na mesma ordem.
- `200`, e não `201`, porque a ação pode não criar nada (`api-contract` §2, ação que não é CRUD).
- Se as que faltam não cabem no limite de 200: `409 CATEGORY_LIMIT_REACHED`, sem criar nenhuma.

### 4.5. `PATCH /categories/{category_id}` — admin

```json
{ "name": "Laticínios e Ovos" }
```

Resposta `200`: `SuccessResponse[CategoryOut]` já alterada.

- Mesmas validações de nome do §4.3. Outra categoria com o mesmo nome normalizado: `409 CATEGORY_ALREADY_EXISTS` (com a mensagem de ativa ou inativa).
- Mudar só maiúsculas ou acentos da própria categoria ("laticinios" → "Laticínios") é permitido.
- Nome idêntico ao atual: `200` sem alteração e sem registro de auditoria.
- Categoria inexistente ou de outra empresa: `404 CATEGORY_NOT_FOUND`.

### 4.6. `PATCH /categories/{category_id}/status` — admin

```json
{ "is_active": false }
```

Resposta `200`: `SuccessResponse[CategoryOut]`. Mesmo estado atual: `200` sem alteração e sem auditoria. `404 CATEGORY_NOT_FOUND` como no §4.5. Inativar não mexe nos insumos que a usam (plano §2: continua exibida neles).

### 4.7. `DELETE /categories/{category_id}` — admin

Resposta `204`, sem corpo. Exclusão física, com o snapshot no log de auditoria. `404 CATEGORY_NOT_FOUND` como no §4.5. O bloqueio com insumos vinculados (`409 CATEGORY_IN_USE`) entra na Inventory 02 (§8).

### 4.8. Códigos de erro — `inventory/errors.py`

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `CATEGORY_NOT_FOUND` | `404` | "Categoria não encontrada." | — |
| `CATEGORY_ALREADY_EXISTS` | `409` | Ativa: "Já existe uma categoria com este nome." · Inativa: "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias." | `name` |
| `CATEGORY_LIMIT_REACHED` | `409` | "Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente." | — |

`CATEGORY_LIMIT_REACHED` é código novo em relação ao acordo §4.4: nasce da garantia de tamanho da lista sem paginação (decisão 18). Ver pergunta 1 da entrega.

---

## 5. Schemas — `inventory/schema.py`

```python
CategoryName = Annotated[
    str,
    BeforeValidator(clean_name),
    StringConstraints(min_length=1, max_length=CATEGORY_NAME_MAX_LENGTH),
]


class CategoryStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListCategoriesQuery(PaginationParams):
    """Filters of GET /categories. FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=CATEGORY_NAME_MAX_LENGTH)] = None
    status: CategoryStatus | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class CreateCategoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: CategoryName


class UpdateCategoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: CategoryName


class UpdateCategoryStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CategoryOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class SuggestedCategoriesOut(BaseModel):
    created: list[CategoryOut]
    skipped: list[str]
```

- `clean_name` (§6.2) roda **antes** do limite de tamanho: "  Carnes   Bovinas " vira "Carnes Bovinas" e só então é medido. Só espaços vira `""`, recusado pelo `min_length=1`.
- `StrictBool` recusa `"false"` e `0` no `is_active`: o frontend sempre manda booleano.
- Nenhuma entrada aceita `company_id` nem `created_by` (regra de backend §2): vêm do `SecurityContext`.

---

## 6. Especificação técnica

### 6.1. `inventory/constants.py`

```python
CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (decision 18)

# Plan §2. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = ("Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis")
```

Os nomes sugeridos são texto de tela e ficam em PT-BR.

### 6.2. `inventory/normalization.py`

```python
_WHITESPACE = re.compile(r"\s+")


def clean_name(value: object) -> object:
    """Trim and collapse inner whitespace: the name as stored and shown."""
    if not isinstance(value, str):
        return value  # let the type validation report it
    return _WHITESPACE.sub(" ", value).strip()


def normalize_name(value: str) -> str:
    """Key for uniqueness and search: no accents, case-folded, collapsed spaces."""
    decomposed = unicodedata.normalize("NFKD", clean_name(value))
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return without_marks.casefold()
```

| Entrada | `clean_name` | `normalize_name` |
|---------|--------------|------------------|
| `"  Laticínios  "` | `"Laticínios"` | `"laticinios"` |
| `"HORTIFRÚTI"` | `"HORTIFRÚTI"` | `"hortifruti"` |
| `"Muçarela"` | `"Muçarela"` | `"mucarela"` |
| `"Carnes\t  Bovinas"` | `"Carnes Bovinas"` | `"carnes bovinas"` |

- A normalização fica no Python, e não na extensão `unaccent` do Postgres. O resultado vai para a coluna `normalized_name`, e a busca compara a mesma normalização dos dois lados.
- O arquivo fica no módulo porque só o `inventory` usa (insumos na Inventory 02). Se outro módulo precisar, sobe para `core/` numa spec própria.

### 6.3. Migração — `alembic/versions/<rev>_inventory_create_categories_and_audit_logs.py`

Gerada com `uv run alembic revision --autogenerate -m "inventory: create categories and audit logs"` depois de registrar o model no `env.py` (`import src.modules.inventory.database.model  # noqa: F401`). Revisão manual pela skill `migration` §1.5. O autogenerate não enxerga funções nem triggers: o trecho abaixo entra à mão no fim do `upgrade()`, e o inverso no começo do `downgrade()`.

```python
APPEND_ONLY_FUNCTION = """
CREATE FUNCTION inventory_block_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% on % is not allowed: append-only table', TG_OP, TG_TABLE_NAME;
END
$$;
"""


def upgrade() -> None:
    # ... create_table inventory_categories and inventory_audit_logs (autogenerate) ...
    op.execute(APPEND_ONLY_FUNCTION)
    op.execute(
        "CREATE TRIGGER inventory_audit_logs_no_update_delete BEFORE UPDATE OR DELETE "
        "ON inventory_audit_logs FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER inventory_audit_logs_no_truncate BEFORE TRUNCATE "
        "ON inventory_audit_logs FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER inventory_audit_logs_no_truncate ON inventory_audit_logs")
    op.execute("DROP TRIGGER inventory_audit_logs_no_update_delete ON inventory_audit_logs")
    op.execute("DROP FUNCTION inventory_block_mutation()")
    # ... drop_table (autogenerate) ...
```

- A função `inventory_block_mutation()` é genérica e será reaproveitada pela Inventory 02 no `UPDATE` do livro-razão. O `DELETE` do livro-razão terá uma função própria (exceção do cascade, decisão 3).
- O `RAISE` usa o SQLSTATE padrão (`P0001`), que o SQLAlchemy entrega como `InternalError`, **não** como `IntegrityError`. Assim, uma escrita indevida nunca é confundida com duplicidade (§6.7) e sobe como `500`: é bug, não regra de negócio.
- **Comportamento conferido** com teste descartável no Postgres 16 local (2026-10-07), numa transação revertida: o trigger barra `UPDATE`, `DELETE` e `TRUNCATE`, e o dono da tabela consegue `ALTER TABLE ... DISABLE TRIGGER USER` (usado só na limpeza de testes que fazem `commit`, a partir da Inventory 04).
- Validar com `upgrade head`, `downgrade -1` (pede confirmação, `AGENT.md` §6.2), `upgrade head` e `alembic check` no banco local.

### 6.4. `inventory/database/model.py`

```python
class AuditEntityType(StrEnum):
    CATEGORY = "category"
    ITEM = "item"
    PACKAGE = "package"


class AuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    DELETE = "delete"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


class InventoryCategory(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_categories"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name="uq_inventory_categories_company_normalized_name"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class InventoryAuditLog(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Append-only: a trigger refuses UPDATE, DELETE and TRUNCATE (decision 3)."""

    __tablename__ = "inventory_audit_logs"
    __table_args__ = (
        CheckConstraint(f"entity_type IN ({_values(AuditEntityType)})", name="entity_type_valid"),
        CheckConstraint(f"action IN ({_values(AuditAction)})", name="action_valid"),
        Index("ix_inventory_audit_logs_entity", "company_id", "entity_type", "entity_id", "created_at"),
    )

    actor_name: Mapped[str] = mapped_column(String(150), nullable=False)  # name at the time (decision 19)
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # decision 15: empty in phase 1
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

- Enums em `VARCHAR` + `CHECK` com nome, nunca `ENUM` do Postgres (decisão 1). Os `CheckConstraint` viram `ck_inventory_audit_logs_entity_type_valid` e `ck_inventory_audit_logs_action_valid` pela `NAMING_CONVENTION`.
- `InventoryAuditLog` não usa o `TimestampMixin`: um registro imutável não tem `updated_at`.
- `created_by` (do `AuditMixin`) é quem fez a alteração; `actor_name` guarda o nome dele naquele momento.
- `entity_id` **não** tem chave estrangeira: aponta para categoria, insumo ou embalagem, e o registro sobrevive à exclusão física da entidade.
- `company_id` e `created_by` com `ON DELETE RESTRICT` (mixins): empresa e usuário com histórico não são apagados (comentário do `base.py`).
- O índice composto atende a leitura do histórico de uma entidade (Inventory 04).

### 6.5. `inventory/database/repository.py`

Todas as funções recebem `company_id` e filtram por ele (regra de backend §5). Nenhuma faz `commit`.

| Função | O que faz |
|--------|-----------|
| `count_categories(session, *, company_id) -> int` | Total da empresa (ativas e inativas) |
| `get_category(session, *, company_id, category_id, for_update=False) -> InventoryCategory \| None` | Por id **e** empresa; `FOR UPDATE` quando pedido |
| `find_category_by_normalized_name(session, *, company_id, normalized_name) -> InventoryCategory \| None` | Para a mensagem de ativa/inativa do `409` |
| `list_categories(session, *, company_id, search, status, params) -> tuple[list[InventoryCategory], int]` | Busca em `normalized_name` com `normalize_name(search)` e `ILIKE` escapado (`%`, `_`, `\`, como o `_escape_like` do `auth`); ordem do §4.1; `LIMIT`/`OFFSET` do `params` |
| `list_active_categories(session, *, company_id) -> list[InventoryCategory]` | Ativas, por `normalized_name` |
| `add_category(session, category) -> InventoryCategory` | `add` + `flush` |
| `insert_categories_skipping_existing(session, *, company_id, created_by, names) -> list[InventoryCategory]` | `INSERT ... ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING RETURNING *` |
| `delete_category(session, category) -> None` | `delete` + `flush` |
| `add_audit_log(session, entry) -> None` | `add` + `flush` |

O `ON CONFLICT DO NOTHING` torna as sugeridas seguras mesmo com duas chamadas simultâneas: a segunda simplesmente não recebe as linhas de volta.

### 6.6. `inventory/services/audit.py`

```python
def diff(before: Mapping[str, object], after: Mapping[str, object]) -> dict[str, dict[str, object]]:
    """{"field": {"from": old, "to": new}} for the fields that changed."""
    return {
        key: {"from": before.get(key), "to": after.get(key)}
        for key in sorted(before.keys() | after.keys())
        if before.get(key) != after.get(key)
    }


async def record(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    entity_type: AuditEntityType,
    entity_id: uuid.UUID,
    action: AuditAction,
    changes: dict[str, dict[str, object]] | None,
) -> None:
    await repository.add_audit_log(
        session,
        InventoryAuditLog(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            actor_name=ctx.name,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            changes=changes,
        ),
    )
```

Formato de `changes` (plano §8, "de/para"), com chaves em inglês:

| Ação | `changes` |
|------|-----------|
| `create` | Snapshot: `{"name": {"from": null, "to": "Carnes"}, "is_active": {"from": null, "to": true}}` |
| `update` | Só o que mudou: `{"name": {"from": "Carnes", "to": "Carnes Bovinas"}}` |
| `deactivate` / `reactivate` | `{"is_active": {"from": true, "to": false}}` e o inverso |
| `delete` | Snapshot: `{"name": {"from": "Carnes", "to": null}, "is_active": {"from": true, "to": null}}` |

`record` não faz `commit`: o registro entra na mesma transação da alteração, e as duas coisas acontecem juntas ou nenhuma acontece. Valores do `changes` são sempre serializáveis em JSON (decimais e datas viram string antes, a partir da Inventory 02).

### 6.7. `inventory/services/categories.py`

```python
async def create_category(session: AsyncSession, ctx: SecurityContext, payload: CreateCategoryRequest) -> CategoryOut:
    normalized = normalize_name(payload.name)
    existing = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if existing is not None:
        raise errors.category_already_exists(inactive=not existing.is_active)
    if await repository.count_categories(session, company_id=ctx.company_id) >= CATEGORY_LIMIT_PER_COMPANY:
        raise errors.category_limit_reached()

    category = InventoryCategory(
        company_id=ctx.company_id, created_by=ctx.user_id, name=payload.name, normalized_name=normalized
    )
    try:
        # Savepoint: after a duplicated name the session stays usable (as auth's create_member_user)
        async with session.begin_nested():
            await repository.add_category(session, category)
    except IntegrityError as exc:
        if _constraint_name(exc) == UNIQUE_NAME_CONSTRAINT:
            raise errors.category_already_exists(inactive=False) from None  # lost the race
        raise
    await audit.record(session, ctx, entity_type=AuditEntityType.CATEGORY, entity_id=category.id,
                       action=AuditAction.CREATE, changes=audit.diff({}, _snapshot(category)))
    await session.commit()
    logger.info("inventory_category_created company_id=%s category_id=%s user_id=%s", ...)
    return CategoryOut.model_validate(category)
```

Regras de cada caso de uso:

| Caso de uso | Regra |
|-------------|-------|
| `list_categories` | Repassa filtros e paginação; leitura sem `commit` |
| `list_category_options` | Ativas por nome |
| `create_category` | Como acima. Corrida de nomes iguais cai na constraint (o `_constraint_name` lê `exc.orig.diag.constraint_name`, como no `auth`) |
| `create_suggested_categories` | Normaliza as 6 sugeridas; separa as que já existem; se `total + faltantes > 200`, `CATEGORY_LIMIT_REACHED` sem criar nada; insere com `insert_categories_skipping_existing`; um registro `create` por categoria **devolvida** pelo `RETURNING`; `created` na ordem sugerida e `skipped` com o restante |
| `rename_category` | `get_category(for_update=True)` ou `404`; nome idêntico → devolve sem auditoria; outro registro com o mesmo `normalized_name` → `409` (ativa/inativa); grava `name` e `normalized_name`; auditoria `update` com o diff; mesma captura de corrida do `create` |
| `set_category_status` | `get_category(for_update=True)` ou `404`; mesmo estado → devolve sem auditoria; senão grava e audita `deactivate` ou `reactivate` |
| `delete_category` | `get_category(for_update=True)` ou `404`; auditoria `delete` com snapshot **antes** do `DELETE`; `delete_category`; `commit`; devolve `None` |

- **`updated_at` depois de alterar.** No `INSERT`, o SQLAlchemy 2.0 já traz `created_at` e `updated_at` pelo `RETURNING`. No `UPDATE` não: o `onupdate=func.now()` deixa `updated_at` vencido, e lê-lo na sessão async levanta `MissingGreenlet`. `rename_category` e `set_category_status` fazem `await session.refresh(category, ["updated_at"])` depois do `commit` e antes de montar o `CategoryOut`. **Conferido** com script descartável no Postgres 16 local (2026-10-07).
- **Limite de 200.** A contagem e o insert não são atômicos: duas criações simultâneas com 199 categorias podem chegar a 201. É aceito: o limite existe para manter a lista sem paginação pequena, e passar por uma ou duas não muda isso. Nenhuma trava extra.
- **Logs:** `inventory_category_created`, `inventory_category_renamed`, `inventory_category_status_changed`, `inventory_category_deleted` e `inventory_suggested_categories_created`, só com ids e contagens (nunca nomes de pessoas).
- O `company_id` vem **só** do `SecurityContext`.

### 6.8. `inventory/router.py`

```python
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/categories", response_model=PaginatedResponse[CategoryOut])
async def list_categories(
    ctx: CurrentContext,
    query: Annotated[ListCategoriesQuery, Query()],
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CategoryOut]:
    items, total = await categories.list_categories(db, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/categories/options", response_model=SuccessResponse[list[CategoryOptionOut]])
async def list_category_options(ctx: CurrentContext, db: AsyncSession = Depends(get_db)) -> ...: ...


@router.post("/categories", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[CategoryOut])
async def create_category(payload: CreateCategoryRequest, ctx: AdminContext, db: ...) -> ...: ...


@router.post("/categories/suggested", response_model=SuccessResponse[SuggestedCategoriesOut])
async def create_suggested_categories(ctx: AdminContext, db: ...) -> ...: ...


@router.patch("/categories/{category_id}", response_model=SuccessResponse[CategoryOut])
async def rename_category(category_id: uuid.UUID, payload: UpdateCategoryRequest, ctx: AdminContext, db: ...) -> ...: ...


@router.patch("/categories/{category_id}/status", response_model=SuccessResponse[CategoryOut])
async def set_category_status(category_id: uuid.UUID, payload: UpdateCategoryStatusRequest, ctx: AdminContext, db: ...) -> ...: ...


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: uuid.UUID, ctx: AdminContext, db: ...) -> Response:
    await categories.delete_category(db, ctx, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

- `CurrentContext` e `AdminContext` vêm de `src.modules.auth.public`.
- `/categories/options` e `/categories/suggested` são declaradas **antes** das rotas com `{category_id}` (`api-contract` §1.4). O `suggested` é `POST` e não colide com `PATCH`/`DELETE`, mas segue a mesma ordem por clareza.
- Uma chamada de service por rota; o router só embrulha a resposta.

### 6.9. `main.py`

```python
from src.modules.inventory.router import router as inventory_router

NO_STORE_PREFIXES = ("/api/v1/auth", "/api/v1/team", "/api/v1/inventory")

app.include_router(inventory_router)
```

O comentário do middleware passa a citar também o `inventory`: as respostas trazem custos do restaurante e, a partir da Inventory 04, nomes de funcionários no histórico.

### 6.10. Regra `api-contract.md`

- **§4 (Listas e paginação)** ganha dois itens:
  - "6. **Ordenação.** Quando a lista aceita ordenação, o parâmetro é `sort`, com o campo em `snake_case` (crescente) ou precedido de `-` (decrescente). Os valores aceitos ficam num enum do schema de query de cada rota; valor fora dele é `422`. Sem `sort`, a lista tem ordem fixa documentada na spec, sempre com `id` como último desempate."
  - "7. **Lista sem paginação.** Só para opções de seleção com tamanho limitado por uma regra de negócio da spec (ex.: até 200 categorias por empresa, Inventory 01). Resposta `SuccessResponse[list[T]]`, em rota própria (`/{recursos}/options`)."
- **§9:** saem as linhas "Ordenação de listas" e "Lista sem paginação". Fica só "Números decimais", fechada pela Inventory 02.
- **Cabeçalho (Origem):** acrescentar "acordo do `inventory`, decisão 18 (2026-10-07)".

A aprovação desta spec vale como aprovação dessa mudança na regra (decisão 18 do acordo).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CATEGORY_LIMIT_REACHED` com 200 categorias por empresa (ativas e inativas) | A lista sem paginação precisa de limite garantido (decisão 18). Um restaurante usa dezenas, não centenas |
| D2 | Mensagem de `409` diferente para nome igual a uma categoria **inativa**, com o mesmo código | O admin descobre que basta reativar. O código continua estável para o frontend |
| D3 | `POST /categories/suggested` responde `200` com `created` e `skipped` | A ação pode não criar nada; a tela mostra quantas entraram |
| D4 | Busca sem diferenciar acentos, pela coluna `normalized_name` | Cozinha digita sem acento; a coluna já existe para a unicidade |
| D5 | Renomear para o mesmo nome e mudar para o mesmo status não geram auditoria | O log registra mudanças, não cliques |
| D6 | Snapshot da auditoria gravado **antes** do `DELETE` | O registro sobrevive à exclusão (sem FK em `entity_id`) e guarda o que foi apagado (plano §8) |
| D7 | `normalization.py` no módulo, não em `core/` | Só o `inventory` usa (YAGNI) |
| D8 | `no-store` em `/api/v1/inventory/*` | Custos do negócio e nomes de funcionários no histórico não devem ficar em cache |
| D9 | `services/` como pasta desde já; `router.py` e `schema.py` viram pasta na Inventory 02 | Regra de backend §1: camada com mais de um arquivo vira pasta, nem antes nem depois |
| D10 | Trigger levanta `P0001`, não um código de integridade | Escrita indevida no log é bug (`500`), nunca confundida com duplicidade |

---

## 8. Ajustes em outras specs

A aplicar quando as specs forem escritas (já registrado no acordo §5):

- **Inventory 02:** a exclusão de categoria passa a recusar quando há insumos vinculados (`409 CATEGORY_IN_USE`, "Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a."), e o `CategoryOut` ganha `item_count` (insumos ativos e inativos). Acrescentar campo de saída não quebra o contrato (`api-contract` §7.2).
- **Inventory 06 (tela de categorias):** depende também da Inventory 02, por causa do `item_count` e do `CATEGORY_IN_USE`.

---

## 9. Critérios de aceite

- [x] O módulo `inventory` existe com a estrutura do §3, registrado no `main.py`, e importa do `auth` só o `public.py` (`tests/test_architecture.py` verde).
- [x] A migração cria as duas tabelas, a função e os dois triggers; `upgrade head` → `downgrade -1` → `upgrade head` funciona no banco local, e `uv run alembic check` não acusa diferença.
- [x] `UPDATE`, `DELETE` e `TRUNCATE` em `inventory_audit_logs` falham no banco.
- [x] Leituras de categoria funcionam para os três papéis; escritas recusam estoquista e cozinheiro com `403 FORBIDDEN_ROLE`; sem token, `401`.
- [x] Nenhuma rota lê ou altera categoria de outra empresa: leitura não a lista, escrita responde `404 CATEGORY_NOT_FOUND`.
- [x] Nomes duplicados são barrados sem diferenciar maiúsculas, acentos e espaços, com a mensagem de ativa ou inativa; a corrida também vira `409` (constraint).
- [x] As sugeridas criam só as que faltam, são idempotentes e respeitam o limite.
- [x] Toda escrita efetiva gera exatamente um registro de auditoria por categoria afetada, com `created_by`, `actor_name`, `entity_type`, `action` e `changes` no formato do §6.6; escritas sem mudança não geram registro.
- [x] Respostas de `/api/v1/inventory/*`, inclusive erros, têm `Cache-Control: no-store`.
- [x] A regra `api-contract.md` foi atualizada conforme o §6.10.
- [x] Suíte completa verde (ciclos com `TEST_DB=local`, conclusão sem `TEST_DB`, skill `tdd` §5.1).

## 10. Casos de teste

**Banco dos testes.** `db_session` com rollback por teste. Um teste que espera erro do banco embrulha o comando em `async with db_session.begin_nested():`, para a falha não abortar a transação externa. Nenhum teste desta spec faz `commit` real.

**Fixtures (`tests/modules/inventory/conftest.py`).** Reaproveita `create_company`, `create_member` e `bearer` de `tests/modules/team/conftest.py` (importados, sem mudar o arquivo do `team`). Empresas A e B; admin, estoquista e cozinheiro de A; admin de B; headers `as_admin`, `as_stockist`, `as_cook`, `as_admin_b`; fábrica `make_category(company, name=..., is_active=...)` que insere direto no banco; `audit_rows(company)` que lê os registros de auditoria.

### 10.1. `test_normalization.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `clean_name("  Carnes\t  Bovinas ")` | `"Carnes Bovinas"` |
| 02 | `normalize_name` dos quatro exemplos da tabela do §6.2 | Valores da tabela |
| 03 | `normalize_name("Ação")` e `normalize_name("ACAO")` | Iguais (`"acao"`) |
| 04 | `clean_name(123)` | Devolve `123` sem mudar (a validação de tipo reclama depois) |

### 10.2. `test_category_models.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 05 | Duas categorias da mesma empresa com o mesmo `normalized_name` | `IntegrityError` com `uq_inventory_categories_company_normalized_name` |
| 06 | Mesmo `normalized_name` em empresas diferentes | Aceito |
| 07 | Categoria com `name = ''` | `IntegrityError` com `ck_inventory_categories_name_not_blank` |
| 08 | Registro de auditoria com `entity_type = 'supplier'` | `IntegrityError` com `ck_inventory_audit_logs_entity_type_valid` |
| 09 | Registro de auditoria com `action = 'purge'` | `IntegrityError` com `ck_inventory_audit_logs_action_valid` |
| 10 | `UPDATE inventory_audit_logs SET action = 'update'` | `InternalError` com "UPDATE on inventory_audit_logs is not allowed" |
| 11 | `DELETE FROM inventory_audit_logs WHERE id = ...` | `InternalError` com "DELETE on inventory_audit_logs is not allowed" |
| 12 | `TRUNCATE inventory_audit_logs` | `InternalError` com "TRUNCATE on inventory_audit_logs is not allowed" |
| 13 | `is_active` sem valor informado | `true` (`server_default`) |

### 10.3. `test_categories.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 14 | `GET /categories` sem token | `401 ACCESS_TOKEN_INVALID` |
| 15 | `GET /categories` e `GET /categories/options` com admin, estoquista e cozinheiro | `200` nos três |
| 16 | `POST /categories`, `POST /categories/suggested`, `PATCH /categories/{id}`, `PATCH /categories/{id}/status` e `DELETE /categories/{id}` com estoquista e com cozinheiro | `403 FORBIDDEN_ROLE` em todas, nada gravado |
| 17 | Admin de A lista com categorias em A e em B | Só as de A |
| 18 | Conferir campos de um item da lista | `id`, `name`, `is_active`, `created_at`, `updated_at`; sem `company_id`, `normalized_name` ou `created_by` |
| 19 | Ordem com ativas e inativas de nomes misturados ("Secos" inativa, "Bebidas", "Carnes") | "Bebidas", "Carnes", "Secos" |
| 20 | `search=laticinios` com "Laticínios" cadastrada | Encontra |
| 21 | `search=%` e `search=_` com "Secos" e "100%_Natural" | Só "100%_Natural" |
| 22 | `search="   "` | Mesma resposta de sem busca |
| 23 | `status=inactive` | Só as inativas |
| 24 | `page_size=2` com 5 categorias | 2 itens, `total_items = 5`, `total_pages = 3` |
| 25 | `status=deleted` e parâmetro desconhecido (`company_id=...`) | `422 VALIDATION_ERROR` |
| 26 | `GET /categories/options` com ativas e inativas, A e B | Só as ativas de A, por nome; cada item só com `id` e `name` |
| 27 | `POST /categories` `{"name": "  Congelados  "}` | `201`, `name = "Congelados"`, `is_active = true`; linha no banco com `normalized_name = "congelados"`, `company_id` e `created_by` do token |
| 28 | `POST` com nome vazio, só espaços, 81 caracteres e campo extra (`company_id`) | `422` em cada um |
| 29 | `POST` "LATICINIOS" com "Laticínios" ativa | `409 CATEGORY_ALREADY_EXISTS`, `field = "name"`, mensagem de ativa |
| 30 | `POST` "Laticínios" com "laticinios" inativa | `409 CATEGORY_ALREADY_EXISTS`, mensagem de inativa |
| 31 | `POST` "Laticínios" em A com "Laticínios" só em B | `201` |
| 32 | `POST` com 200 categorias na empresa | `409 CATEGORY_LIMIT_REACHED` |
| 33 | Corrida: a checagem prévia é contornada (`monkeypatch` em `find_category_by_normalized_name` devolvendo `None`) e o nome já existe | `409 CATEGORY_ALREADY_EXISTS` vindo da constraint; nenhum registro de auditoria novo |
| 34 | `POST /categories/suggested` em empresa sem categorias | `200`, `created` com as 6 na ordem do §6.1, `skipped = []`; 6 registros `create` na auditoria |
| 35 | `POST /categories/suggested` com "laticinios" (inativa) e "Carnes" já cadastradas | `created` com as outras 4; `skipped = ["Laticínios", "Carnes"]` |
| 36 | `POST /categories/suggested` duas vezes seguidas | Segunda: `created = []`, `skipped` com as 6; nenhum registro de auditoria novo |
| 37 | `POST /categories/suggested` com 197 categorias e nenhuma sugerida | `409 CATEGORY_LIMIT_REACHED`, nada criado |
| 38 | `PATCH /categories/{id}` "Carnes" → "Carnes Bovinas" | `200` com o nome novo; auditoria `update` com `{"name": {"from": "Carnes", "to": "Carnes Bovinas"}}`, `actor_name` e `created_by` do admin |
| 39 | `PATCH` "laticinios" → "Laticínios" (mesma categoria) | `200`, nome trocado |
| 40 | `PATCH` para o nome de outra categoria (sem diferenciar acento) | `409 CATEGORY_ALREADY_EXISTS` |
| 41 | `PATCH` com o mesmo nome atual | `200`, nenhum registro de auditoria |
| 42 | `PATCH`, `PATCH /status` e `DELETE` de categoria de B pelo admin de A | `404 CATEGORY_NOT_FOUND`; nada muda em B |
| 43 | `PATCH`, `PATCH /status` e `DELETE` com id inexistente | `404 CATEGORY_NOT_FOUND` |
| 44 | `PATCH /categories/{id}` com id que não é UUID | `422 VALIDATION_ERROR` |
| 45 | `PATCH /status` `{"is_active": false}` em ativa e depois `{"is_active": true}` | `200` nas duas, com `updated_at` presente; auditoria `deactivate` e `reactivate` com o diff de `is_active` |
| 46 | `PATCH /status` com o estado atual | `200`, nenhum registro de auditoria |
| 47 | `PATCH /status` com `{"is_active": "false"}` | `422` (`StrictBool`) |
| 48 | `DELETE /categories/{id}` | `204` sem corpo; a categoria some da lista; auditoria `delete` com o snapshot (§6.6) e `entity_id` igual ao id apagado |
| 49 | Headers de um `200`, de um `403` e de um `404` em `/api/v1/inventory/categories` | `Cache-Control: no-store` |
