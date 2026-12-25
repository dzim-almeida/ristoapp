# Inventory 53 — Vínculo insumo × fornecedor, preço e histórico

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (fornecedores e a fachada `supplier_bridge`) |
| Bloqueia     | [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (fornecedor na Entrada); specs de frontend de Fornecedores e do detalhe do insumo (fase 4) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-03, F-04, I-01, I-02, I-05 e §12 ("o último valor vence"); [índice da série](../../purchasing/README.md) (pendência da constraint composta); Figma Fornecedores 03 Editar (`2085:1535`, [links](../../../docs/purchasing/figma/LINKS.md)); [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) |

> **Revisão 4 (2026-12-23) — Troca de unidade ([Inventory 62](./SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) e [63](./SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md)):** D7 mudou. A troca não limpa mais os preços: o insumo novo recebe os mesmos fornecedores, com o preço convertido e a origem `unit_change`. A origem `base_unit_change` só existe em linhas antigas do histórico.

> **Aprovada (2026-12-18):** o usuário aprovou a spec com as recomendações A das perguntas Q1 (FK composta), Q2 (preço volta no estorno), Q3 (fachada interna `supplier_bridge`) e Q4 (admin e estoquista mudam a situação) e as decisões leves.

> **Revisão 1 (2026-12-18) — vínculos no Salvar único do Editar (design de Fornecedores, fase 4; aprovada pelo usuário em 2026-12-18):** ([revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §3; Q4 na recomendação A)
> - A gravação única da [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`PATCH /suppliers/{supplier_id}`, Revisão 1 dela) ganha o bloco `items` como **diferença** (a tabela do Editar é paginada): `link`, `set_price`, `unlink`, até 100 operações, cada insumo uma vez (§4.1). As regras de cada operação são as das rotas por par; o primeiro erro desfaz tudo, com `field = items.{bloco}.{i}.item_id`.
> - Regras do vínculo avaliadas contra a **situação final** do fornecedor na gravação (inativar e vincular juntos → `409 SUPPLIER_INACTIVE`).
> - Ordem de travas para vários insumos: insumos por `id` (`lock_items`, nova em `services/items.py`) → fornecedor → vínculos (§6.2.5).
> - Rota nova `GET /suppliers/{supplier_id}/item-options` (busca para vincular, até 20, com `is_linked` e `at_supplier_limit`).
> - As rotas de escrita por par ficam para o detalhe do insumo e usam as mesmas funções do bloco `items`, sem `commit` dentro (§6.4).
> - Sai o `search` de `GET /suppliers/{supplier_id}/items`: a busca do Editar não filtra mais a tabela.
> - Caso 16 revisto; casos 31 a 43 novos.

> **Revisão 2 (2026-12-18) — `apply_price` com dono do preço (Revisão 1 da [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md); Q6 A da Onda 2 de Compras, aprovada pelo usuário):** `apply_price` (§6.4) ganha `take_ownership: bool = False`. Com o mesmo valor e `take_ownership=True` (só a Entrada usa), passa `price_source` e `price_movement_id` para a Entrada nova, sem histórico e sem mudar `price_updated_at`; devolve `False` como hoje. Sem o parâmetro, nada muda nesta spec.

---

> **Revisão 3 (2026-12-20) — cadastro do insumo ([Inventory 58](./SPEC-58-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md)):** `POST /items` também vincula fornecedores (com preço) na mesma transação do insumo, pelas mesmas regras de `stage_link`; as rotas por par e a gravação única não mudam.

## 1. Objetivo

Um insumo pode ter **vários fornecedores**, e cada vínculo guarda o **preço daquele fornecedor**, em R$ por **unidade-base** do insumo, exibido na **unidade de exibição** (decisão 9). O preço é informado ou corrigido à mão na tela do fornecedor e no detalhe do insumo; toda mudança vira **histórico** com valor, data e origem (I-05). O último valor vence.

Esta spec decide a pendência do índice: `inventory_items` ganha `UNIQUE (company_id, id)`, alvo das FKs compostas que impedem, no banco, um vínculo entre empresas diferentes (Q1).

## 2. Escopo

**Dentro do escopo**
- Tabelas `supplier_items` (vínculo e preço atual) e `supplier_price_history` (histórico), e `uq_inventory_items_company_id`, com a migração.
- Rotas do vínculo pelo fornecedor (lista paginada, vincular, corrigir preço, desvincular; as de escrita servem ao detalhe do insumo) e a leitura dos fornecedores de um insumo (detalhe do insumo).
- Bloco `items` da gravação única do Editar ([Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) §4.1) e a busca de insumo para vincular (`item-options`), Revisão 1.
- `item_count` real na lista e no detalhe do fornecedor (troca a função provisória da Inventory 52).
- Troca de unidade base do insumo limpa o preço dos vínculos (D7), pela fachada.

**Fora do escopo**
- Fornecedor na Entrada e preço atualizado pela Entrada: [Inventory 54](./SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md).
- Leitura do histórico de preço por rota: fica para quando uma tela precisar (o design decide; Onda 3 usa o preço guardado no pedido, decisão 10). O vínculo já devolve a última mudança (`price_updated_at`, `price_source`). Registrado em §7 (D9).
- Fornecedor sugerido e preço de referência do pedido (decisão 11): Onda 2.
- Telas: specs de frontend, depois do design.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/supplier_model.py` | alterar | `SupplierItem`, `SupplierPriceHistory`, enum `SupplierPriceSource` (§6.1) |
| `backend/src/modules/inventory/database/model.py` | alterar | `UniqueConstraint("company_id", "id", name="uq_inventory_items_company_id")` em `InventoryItem` (§6.1) |
| `backend/src/modules/inventory/database/supplier_repository.py` | alterar | Consultas do vínculo e do histórico; `count_items_by_supplier` passa a contar `supplier_items` (§6.3) |
| `backend/src/modules/inventory/schemas/suppliers.py` | alterar | Requests, query e `Out` do vínculo (§5) |
| `backend/src/modules/inventory/services/supplier_items.py` | criar | Casos de uso do vínculo e do preço (§6.4) |
| `backend/src/modules/inventory/services/supplier_bridge.py` | alterar | `clear_item_prices` (§6.5) |
| `backend/src/modules/inventory/services/items.py` | alterar | `change_base_unit` chama `supplier_bridge.clear_item_prices` (§6.5); `lock_items` (trava em lote, §6.4, Revisão 1) |
| `backend/src/modules/inventory/routers/suppliers.py` | alterar | Rotas do §4 |
| `backend/src/modules/inventory/errors.py` | alterar | Bloco de fornecedores: erros do vínculo (§4) |
| `backend/src/modules/inventory/constants.py` | alterar | `SUPPLIERS_PER_ITEM_MAX = 20` |
| `backend/alembic/versions/<rev>_inventory_create_supplier_items.py` | criar | §6.6 |
| `backend/src/modules/inventory/README.md` | alterar | `services/supplier_items.py` na linha de `services/` |
| `backend/tests/modules/inventory/conftest.py` | alterar | Fixture `link_supplier(supplier, item, price=None)` |
| `backend/tests/modules/inventory/test_supplier_items.py` | criar | Casos 01 a 20 |
| `backend/tests/modules/inventory/test_item_suppliers_api.py` | criar | Casos 21 a 25 |
| `backend/tests/modules/inventory/test_supplier_save_items.py` | criar | Casos 31 a 40 (bloco `items` da gravação única) |
| `backend/tests/modules/inventory/test_supplier_item_options.py` | criar | Casos 41 e 42 |
| `backend/tests/modules/inventory/test_supplier_items_concurrency.py` | criar | Casos 26 a 28 e 43 (`committed_company`) |
| `backend/tests/modules/inventory/test_supplier_items_migration.py` | criar | Casos 29 e 30 (Postgres local) |

Conferido no código (2026-12-18):
- `InventoryItem` tem `UNIQUE (company_id, normalized_name)` e `(company_id, normalized_sku)`; não tem `(company_id, id)`. O `test_item_models.py` confere só os nomes das duas que existem (`:34`, `:44`): nenhum teste quebra com a constraint nova.
- `lock_item` (`services/items.py:554`) trava o insumo com `FOR UPDATE` e `populate_existing`; a Entrada (`stage_movement`) e a troca de unidade base já começam por ele.
- `delete_item` só apaga insumo recém-criado e traduz FK `RESTRICT` em `409 ITEM_IN_USE` (`_is_foreign_key_violation`). As FKs novas para o insumo são `CASCADE` (D6): o insumo recém-criado com vínculo continua excluível.
- `change_base_unit` (`services/items.py:672`) trava o insumo, troca a unidade e faz `commit` no fim: a limpeza dos preços entra antes do `commit`.
- `display_cost` (`services/items.py:338`) converte custo por base em custo por unidade de exibição com 4 casas; `factor_to_base` (`units.py`) dá 1 ou 1000.
- `UnitPrice` (`schemas/items.py:40`): decimal em texto, `> 0`, até `99999.9999`, 4 casas.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Todas: `InventoryWriterContext` (admin e estoquista; **cozinheiro `403 FORBIDDEN_ROLE`**).

| Método e rota | Sucesso | Corpo |
|---------------|---------|-------|
| `GET /suppliers/{supplier_id}/items` | `200` | `PaginatedResponse[SupplierItemOut]`; query `ListSupplierItemsQuery` |
| `POST /suppliers/{supplier_id}/items` | `201` | `SuccessResponse[SupplierItemOut]` |
| `PATCH /suppliers/{supplier_id}/items/{item_id}` | `200` | `SuccessResponse[SupplierItemOut]` |
| `DELETE /suppliers/{supplier_id}/items/{item_id}` | `204` | Sem corpo |
| `GET /items/{item_id}/suppliers` | `200` | `SuccessResponse[list[ItemSupplierOut]]` (sem paginação: até 20 por insumo, `api-contract.md` §4.7) |
| `GET /suppliers/{supplier_id}/item-options` | `200` | `SuccessResponse[list[SupplierItemOptionOut]]`; query `SupplierItemOptionsQuery`; até 20 resultados (`api-contract.md` §4.7; Revisão 1) |
| `PATCH /suppliers/{supplier_id}` | `200` | Bloco `items` da gravação única da Inventory 52 (§4.1) |

O vínculo é identificado pelo par fornecedor × insumo. O detalhe do insumo (I-01, I-02) grava pelas rotas por par; a tela do fornecedor (F-03, F-04) grava pelo bloco `items` da gravação única (§4.1, Revisão 1). As duas chegam às mesmas funções (§6.4).

Ordens fixas:
- `GET /suppliers/{supplier_id}/items`: nome normalizado do insumo, depois `id` do insumo.
- `GET /items/{item_id}/suppliers`: fornecedores ativos primeiro, depois nome normalizado do fornecedor, depois `id`.
- `GET /suppliers/{supplier_id}/item-options`: nome normalizado do insumo, depois `id`; só insumos brutos e ativos da empresa cujo nome ou SKU normalizado contém o `search` (sem acento). Os 20 primeiros.

### 4.1. Bloco `items` da gravação única (Revisão 1)

Diferença, não lista completa: a tabela do Editar é paginada e a tela não tem todos os vínculos. Exemplo fictício, dentro do corpo do `PATCH /suppliers/{supplier_id}` da Inventory 52:

```json
"items": {
  "link":      [ { "item_id": "3c2a…", "price": "38.9000" } ],
  "set_price": [ { "item_id": "91fd…", "price": "24.5000" }, { "item_id": "a7e0…", "price": null } ],
  "unlink":    [ "5d44…" ]
}
```

| Operação | Regra | Erros |
|----------|-------|-------|
| `link` `{item_id, price?}` | A do vincular (§6.2.1), com o fornecedor na situação final da gravação | `404 ITEM_NOT_FOUND`, `409 ITEM_INACTIVE`, `409 SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `409 SUPPLIER_ITEM_ALREADY_LINKED`, `409 ITEM_SUPPLIER_LIMIT_REACHED`, `409 SUPPLIER_INACTIVE` |
| `set_price` `{item_id, price}` | A do corrigir (§6.2.3): `null` limpa; o mesmo valor não grava nada; aceita inativos | `404 ITEM_NOT_FOUND`, `404 SUPPLIER_ITEM_NOT_FOUND` |
| `unlink` `item_id` | A do desvincular (§6.2.4): o histórico do par fica | `404 ITEM_NOT_FOUND`, `404 SUPPLIER_ITEM_NOT_FOUND` |

- Cada `item_id` aparece uma vez somando as três listas; até 100 operações (`SUPPLIER_SAVE_ITEM_CHANGES_MAX`). Fora disso → `422`, `field=items`.
- Na gravação, todo erro de uma operação traz `field = items.{bloco}.{i}.item_id` (`items.link.0.item_id`), exceto o `SUPPLIER_INACTIVE`: `field=is_active` quando a própria gravação inativa o fornecedor, `—` quando ele já estava inativo.
- `null` explícito em `items` → `422`. Bloco vazio não muda nada.

Erros:

| Código | Status | `field` | Quando |
|--------|--------|---------|--------|
| `SUPPLIER_NOT_FOUND` | `404` | — | Fornecedor do path inexistente ou de outra empresa |
| `ITEM_NOT_FOUND` | `404` | `item_id` no corpo; — no path | Insumo inexistente ou de outra empresa (no corpo, como `CATEGORY_NOT_FOUND` com `field`) |
| `SUPPLIER_ITEM_NOT_FOUND` | `404` | — | `PATCH`/`DELETE` de um par sem vínculo |
| `SUPPLIER_ITEM_ALREADY_LINKED` | `409` | `item_id` | Par já vinculado (também sob corrida) |
| `SUPPLIER_INACTIVE` | `409` | — | Vincular a um fornecedor inativo |
| `ITEM_INACTIVE` | `409` | — | Vincular um insumo inativo (o código de hoje) |
| `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | `409` | `item_id` | Vincular um insumo produzido |
| `ITEM_SUPPLIER_LIMIT_REACHED` | `409` | — | O insumo já tem 20 fornecedores |
| `VALIDATION_ERROR` | `422` | por campo | Preço como número JSON, zero, negativo, com mais de 4 casas ou acima do teto; `PATCH` sem a chave `price`; campo extra; `item-options` sem `search`; na gravação, `item_id` repetido entre as listas ou mais de 100 operações (Revisão 1) |
| `FORBIDDEN_ROLE` | `403` | — | Cozinheiro |

Mensagens novas:

| Código | Mensagem |
|--------|----------|
| `SUPPLIER_ITEM_NOT_FOUND` | "Este insumo não está vinculado ao fornecedor." |
| `SUPPLIER_ITEM_ALREADY_LINKED` | "Este insumo já está vinculado ao fornecedor." |
| `SUPPLIER_INACTIVE` | "Este fornecedor está inativo. Reative-o antes de continuar." |
| `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | "Insumos produzidos não têm fornecedor." |
| `ITEM_SUPPLIER_LIMIT_REACHED` | "Limite de 20 fornecedores por insumo atingido." |

## 5. Schemas (`schemas/suppliers.py`)

```python
class SupplierPriceSource(StrEnum):  # lives in supplier_model.py; re-exported here for the Out
    MANUAL = "manual"
    ENTRY = "entry"  # an Entrada with this supplier (Inventory 54)
    REVERSAL = "reversal"  # the reversal of that Entrada brought the price back (Inventory 54, Q2)
    BASE_UNIT_CHANGE = "base_unit_change"  # the base unit of the item changed: the price lost its meaning (D7)


class ListSupplierItemsQuery(PaginationParams):
    # No search (Revision 1): the search of the edit form finds items to link, not linked ones
    model_config = ConfigDict(extra="forbid")


class LinkSupplierItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    price: UnitPrice | None = None  # R$ per display unit of the item (decision 9); None = no price yet


class SupplierPriceRequest(BaseModel):
    """The key is required: null clears the price on purpose."""

    model_config = ConfigDict(extra="forbid")

    price: UnitPrice | None


class SupplierItemPriceChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    price: UnitPrice | None  # required key, as SupplierPriceRequest: null clears the price


class SupplierItemChanges(BaseModel):
    """The items block of the single save (Inventory 52 rev. 1): a diff, since the table is paginated."""

    model_config = ConfigDict(extra="forbid")

    link: list[LinkSupplierItemRequest] = []
    set_price: list[SupplierItemPriceChange] = []
    unlink: list[uuid.UUID] = []

    @model_validator(mode="after")
    def each_item_once(self) -> Self:
        ids = [change.item_id for change in self.link] + [change.item_id for change in self.set_price] + self.unlink
        # loc () inside the nested model: the error comes out with field "items" (checked with pydantic 2.13)
        if len(ids) > SUPPLIER_SAVE_ITEM_CHANGES_MAX:
            raise field_error(type(self).__name__, (), "Salve até 100 alterações de insumos por vez.", None)
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, (), "Cada insumo pode aparecer uma vez só.", None)
        return self


class SupplierItemOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ITEM_NAME_MAX_LENGTH)]  # name or SKU


class SupplierItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category_name: str  # the group name when there is no category, as MovementItemOut
    unit: Unit  # display unit: the unit of `price`
    base_unit: BaseUnit
    is_active: bool


class SupplierRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class SupplierPriceOut(BaseModel):
    price: Decimal | None  # R$ per display unit, 4 places; None without a price
    price_updated_at: datetime | None  # last change, None if it never had one
    price_source: SupplierPriceSource | None


class SupplierItemOut(SupplierPriceOut):
    """A row of the supplier screen."""

    item: SupplierItemRefOut
    linked_at: datetime


class ItemSupplierOut(SupplierPriceOut):
    """A row of the item detail."""

    supplier: SupplierRefOut
    primary_vendor_name: str | None  # who to call; the phone stays in the supplier detail
    unit: Unit  # display unit of the item: the unit of `price`
    linked_at: datetime


class SupplierItemOptionOut(BaseModel):
    """A search result of the edit form (Revision 1)."""

    item: SupplierItemRefOut
    is_linked: bool  # "Já vinculado"
    at_supplier_limit: bool  # the item already has 20 suppliers
```

`UpdateSupplierRequest` (Inventory 52 §5) ganha `items: SupplierItemChanges | None = None`; `null` explícito → `422`. `SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100` entra no `constants.py`, ao lado de `SUPPLIERS_PER_ITEM_MAX` (o mesmo teto do `page_size`).

`SupplierPriceRequest` sem a chave `price` → `422` ("Informe o preço."): a chave é obrigatória para `null` ser uma escolha, não um esquecimento.

## 6. Especificação técnica

### 6.1. Models

`database/model.py` — só a constraint nova no `InventoryItem`:

```python
# Target of the composite foreign keys of the supplier tables (Inventory 53, Q1)
UniqueConstraint("company_id", "id", name="uq_inventory_items_company_id"),
```

`database/supplier_model.py`:

```python
class SupplierItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """An item a supplier sells, with its current price per base unit (purchasing decision 9). The only
    link of the supplier tables to the stock is item_id (decision 7)."""

    __tablename__ = "supplier_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_items_supplier_suppliers", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_supplier_items_item_inventory_items", ondelete="CASCADE",  # a newly created item is deleted (D6)
        ),
        UniqueConstraint("supplier_id", "item_id", name=SUPPLIER_ITEM_UNIQUE_CONSTRAINT),
        Index("ix_supplier_items_company_item", "company_id", "item_id"),
        CheckConstraint("price IS NULL OR price > 0", name="price_positive"),
        CheckConstraint("(price_source IS NULL) = (price_updated_at IS NULL)", name="price_change_consistent"),
        CheckConstraint(f"price_source IS NULL OR price_source IN ({_values(SupplierPriceSource)})", name="price_source_valid"),
    )  # fmt: skip

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # R$ per base unit, like unit_cost
    price_source: Mapped[str | None] = mapped_column(String(20))
    price_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # the Entrada that set it (Inventory 54); opaque, no FK
    price_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SupplierPriceHistory(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Every change of a price (I-05). Keyed by supplier and item, not by the link: it outlives an
    unlink and a new link of the same pair (D5). Written only by inserts."""

    __tablename__ = "supplier_price_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_price_history_supplier_suppliers", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_supplier_price_history_item_inventory_items", ondelete="CASCADE",
        ),
        Index("ix_supplier_price_history_pair", "company_id", "supplier_id", "item_id", "created_at"),
        CheckConstraint("price IS NULL OR price > 0", name="price_positive"),
        CheckConstraint(f"source IN ({_values(SupplierPriceSource)})", name="source_valid"),
    )  # fmt: skip

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # None: cleared
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # the Entrada or the reversal (Inventory 54)
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # name at the time
    # Filled by the application with datetime.now(UTC): now() ties inside one transaction
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
```

- `SUPPLIER_ITEM_UNIQUE_CONSTRAINT = "uq_supplier_items_supplier_item"`, ao lado das constantes da 52.
- `_values` vem do `model.py` (helper do módulo); o enum `SupplierPriceSource` fica no `supplier_model.py`.
- `created_at` do histórico sem `server_default`: a ordem por tempo importa e o `now()` empata na transação (aprendizado `_shared/2026-11-25-same-transaction-now-ties.md`).

### 6.2. Regras de negócio

1. **Vincular** (`POST /suppliers/{id}/items`): o insumo é da empresa, bruto (`kind = raw`) e ativo; o fornecedor é da empresa e ativo; o par não existe; o insumo tem menos de 20 fornecedores. Com `price`, o vínculo nasce com preço (`price_source = manual`) e uma linha de histórico.
2. **Preço informado** está em R$ por **unidade de exibição** do insumo (o que a tela mostra, "R$ 32,90 / kg"). Gravado na base: `price / factor_to_base(unit)`, com 8 casas (exato: o fator é 1 ou 1000 e a entrada tem até 4 casas). Devolvido na unidade de exibição com 4 casas (`display_cost`). Se a unidade de exibição mudar (kg → g), o preço exibido acompanha.
3. **Corrigir** (`PATCH`): grava o preço novo (`source = manual`, `price_movement_id = null`) e uma linha de histórico. **O mesmo valor não muda nada** (nem histórico, nem `price_updated_at`). `null` limpa o preço, com histórico (`price = null`). Fornecedor inativo e insumo inativo **aceitam** a correção (só vínculo novo é recusado).
4. **Desvincular** (`DELETE`): apaga o vínculo; o histórico do par fica (D5). Vincular de novo começa sem preço, ou com o `price` enviado.
5. **Toda escrita trava na mesma ordem: insumo → fornecedor → vínculo.** Na gravação única (Revisão 1), **todos** os insumos do bloco `items` primeiro, ordenados por `id` (`lock_items`), depois o fornecedor com `FOR NO KEY UPDATE` (Inventory 52 §6.2.7, que também cobre a leitura da situação), depois os vínculos; a ordem por `id` evita impasse entre duas gravações. `lock_item` (o de hoje, `FOR UPDATE`) primeiro; depois o fornecedor com `FOR SHARE` quando a regra lê a situação (vincular); depois o vínculo com `FOR NO KEY UPDATE` + `populate_existing` (corrigir, desvincular). A Entrada da Inventory 54 segue a mesma ordem. Motivo: a Entrada trava o insumo e atualiza o vínculo; se a correção manual travasse o vínculo antes do insumo, as duas se esperariam (aprendizado `_shared/2026-12-12-for-update-parent-deadlocks-fk-insert.md`). A trava do insumo também serializa o limite de 20.
6. Corrida no par → `IntegrityError` em `uq_supplier_items_supplier_item` → `409 SUPPLIER_ITEM_ALREADY_LINKED`, como sem corrida.
7. `actor_name` do histórico é `ctx.name`, como no livro-razão.
8. **Gravação única** (Revisão 1): as regras de `link` avaliam a situação **final** do fornecedor nesta gravação (inativar e vincular juntos → `409 SUPPLIER_INACTIVE`; reativar e vincular → aceito). Vincular com preço gera uma linha de histórico só. Qualquer mudança em `items` faz a Inventory 52 gravar `suppliers.updated_at` (52 §6.2.6); as rotas por par não.
9. **`item-options`**: só leitura, sem trava; `is_linked` pelo par em `supplier_items`; `at_supplier_limit` quando o insumo já tem 20 vínculos. Fornecedor de outra empresa → `404 SUPPLIER_NOT_FOUND`.

### 6.3. `database/supplier_repository.py`

```python
async def list_supplier_items(session, *, company_id, supplier_id, search, offset, limit) -> tuple[list[SupplierItemRow], int]:
    """Links of one supplier with the item, its category and group (the label of MovementItemOut), in a fixed
    number of queries. search: item normalized_name ILIKE or normalized_sku ILIKE."""

async def list_item_suppliers(session, *, company_id, item_id) -> list[ItemSupplierRow]:
    """Links of one item with the supplier and its primary vendor name."""

async def get_link(session, *, company_id, supplier_id, item_id, lock: bool = False) -> SupplierItem | None: ...
async def count_item_links(session, *, company_id, item_id) -> int: ...
async def count_items_by_supplier(session, *, company_id, supplier_ids) -> dict[uuid.UUID, int]:
    """Now from supplier_items (replaces the Inventory 52 stub)."""
async def priced_links_of_item(session, *, company_id, item_id) -> list[SupplierItem]: ...
async def add_link(session, link) -> SupplierItem: ...
async def delete_link(session, link) -> None: ...
async def add_price_history(session, row) -> SupplierPriceHistory: ...
```

### 6.4. `services/supplier_items.py`

```python
async def list_supplier_items(session, ctx, supplier_id, query) -> tuple[list[SupplierItemOut], int]: ...
async def link_item(session, ctx, supplier_id, payload: LinkSupplierItemRequest) -> SupplierItemOut: ...
async def set_price(session, ctx, supplier_id, item_id, payload: SupplierPriceRequest) -> SupplierItemOut: ...
async def unlink_item(session, ctx, supplier_id, item_id) -> None: ...
async def list_item_suppliers(session, ctx, item_id) -> list[ItemSupplierOut]: ...
async def list_item_options(session, ctx, supplier_id, query: SupplierItemOptionsQuery) -> list[SupplierItemOptionOut]: ...


async def apply_item_changes(
    session: AsyncSession, ctx: SecurityContext, supplier: Supplier, items: dict[uuid.UUID, InventoryItem],
    changes: SupplierItemChanges,
) -> bool:
    """The items block of the single save (Revision 1). The caller (services/suppliers.save_supplier) locked
    the items and the supplier and commits. Runs link, set_price and unlink with the same staged functions as
    the pair routes; errors carry the path of the row in field. Returns whether anything changed."""


def apply_price(
    session: AsyncSession, ctx: SecurityContext, link: SupplierItem, price: Decimal | None, *,
    source: SupplierPriceSource, movement_id: uuid.UUID | None = None,
) -> bool:
    """The one place a price changes: sets the link and adds the history row, with created_at =
    datetime.now(UTC). Returns False (and writes nothing) when the price is the same. Used by the manual
    edit, by the base unit change and by the Entrada (Inventory 54). No commit."""
```

- Ordem das recusas em toda escrita: fornecedor do path (`404 SUPPLIER_NOT_FOUND`, leitura sem trava) → insumo → vínculo. A leitura sem trava só responde o `404`; a trava vem depois, na ordem do §6.2.5, com `populate_existing` (o objeto já está na sessão).
- `link_item`: fornecedor (`404`) → `lock_item` (`404 ITEM_NOT_FOUND` com `field=item_id`) → regras do insumo do §6.2.1 → fornecedor `FOR SHARE` e situação → conta vínculos do insumo → insere o vínculo (savepoint para traduzir a corrida) → `apply_price` se veio `price` → `commit`.
- `set_price` e `unlink_item`: fornecedor (`404`) → `lock_item` (`404 ITEM_NOT_FOUND`) → vínculo `FOR NO KEY UPDATE` (`404 SUPPLIER_ITEM_NOT_FOUND`) → muda → `commit`.
- **Revisão 1:** a regra de cada operação (vincular, corrigir, desvincular) mora numa função sem `commit`, que recebe o insumo e o fornecedor já travados e um `field` opcional para o erro. A rota por par trava, chama e faz `commit`; `apply_item_changes` chama a mesma função por linha. Uma regra só para as duas portas.
- `lock_items(session, ctx, item_ids) -> dict[uuid.UUID, InventoryItem]` (`services/items.py`, Revisão 1): `FOR UPDATE` + `populate_existing` numa consulta, `ORDER BY id`, filtrada por `company_id`. Id que não voltou → `404 ITEM_NOT_FOUND` com o `field` da primeira linha que o usa. Não usa fornecedor (a fachada da 52 §6.7 continua valendo).
- `list_item_suppliers`: `404 ITEM_NOT_FOUND` para insumo de outra empresa; insumo produzido devolve lista vazia.
- Logs só com ids.

### 6.5. Fachada e troca de unidade base

```python
# services/supplier_bridge.py
async def clear_item_prices(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> None:
    """The base unit of the item changed (Inventory 04): a price per gram means nothing per milliliter.
    Every link with a price goes to None, source base_unit_change, with history. The caller locked the
    item and commits."""
```

`services/items.py` `change_base_unit`: chama `await supplier_bridge.clear_item_prices(session, ctx, item.id)` antes do `commit`, depois da troca de unidade. É o único ponto de `items.py` que usa fornecedor.

### 6.6. Migração (`inventory: create supplier items`)

- `upgrade()`: cria `uq_inventory_items_company_id` (`UNIQUE (company_id, id)`; sem dados a conferir: `id` já é único); cria `supplier_items` e `supplier_price_history` com as FKs compostas nomeadas, os índices e os `CHECK` do §6.1.
- `downgrade()`: apaga `supplier_price_history`, `supplier_items` e a constraint, nessa ordem. **Apaga os dados das duas tabelas** (confirmação do usuário antes de validar).
- Encadeada na migração da Inventory 52.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `UNIQUE (company_id, id)` em `inventory_items` e FKs compostas nas tabelas de fornecedor | Pergunta **Q1**, recomendação A (aprovada); resolve a pendência do índice da série. O banco recusa vínculo e histórico entre empresas; a checagem no service continua (`backend-architecture.md` §5.6) |
| D2 | O vínculo é endereçado pelo par (`/suppliers/{supplier_id}/items/{item_id}`), e as duas telas usam as mesmas rotas de escrita | Um vínculo por par (unicidade); evita duas rotas para a mesma escrita |
| D3 | Preço opcional no vínculo (`null` = sem preço) | F-03 pede preço, mas o fornecedor pode ser vinculado antes da primeira compra; a primeira Entrada com fornecedor preenche (Inventory 54) |
| D4 | Preço em `Numeric(20, 8)` por unidade-base, recebido e devolvido por unidade de exibição com 4 casas | Decisão 9; mesma precisão do `unit_cost` do livro e do `display_cost` |
| D5 | Histórico pelo par fornecedor × insumo, sobrevive ao desvínculo; só inserção | I-05 é base da análise de preços; desvincular e vincular de novo não apaga o passado |
| D6 | FKs para o insumo com `CASCADE` (vínculo e histórico); para o fornecedor, `RESTRICT` | Insumo recém-criado é excluível (Inventory 04); fornecedor nunca é excluído (decisão 8) |
| D7 | Troca de unidade base limpa o preço dos vínculos (histórico `base_unit_change`) | Preço por grama não vale por mililitro; a troca só existe em insumo recém-criado, sem compras |
| D8 | Vínculo novo recusa insumo produzido, insumo inativo e fornecedor inativo; correção de preço aceita inativos | Produzido não é comprado (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`); inativo "não fica disponível para novas seleções" (documento original §6 e §9) |
| D9 | Sem rota de leitura do histórico nesta spec | YAGNI: nenhuma tela da V2 lista o histórico; o vínculo devolve a última mudança. O design pode pedir a rota (revisão desta spec na fase 4) |
| D10 | Até 20 fornecedores por insumo; lista do insumo sem paginação | `api-contract.md` §4.7 exige limite de negócio para lista sem paginação; 20 é o mesmo teto dos fardos |
| D11 | Ordem das travas insumo → fornecedor → vínculo em toda escrita de preço | Evita o impasse com a Entrada (§6.2.5) |
| D12 | Bloco `items` da gravação única como diferença, até 100 operações, com as funções das rotas por par (Revisão 1) | Decisão do usuário no design (formulário único); a tabela do Editar é paginada; uma regra só para as duas portas |
| D13 | Rota `item-options` com `is_linked` e `at_supplier_limit`, até 20 resultados (Revisão 1) | Q4 do design, recomendação A: a tela não sabe quais insumos já estão vinculados; o `GET /items` não pode usar fornecedor fora da fachada (52 §6.7) |
| D14 | Sem `search` na lista de vínculos do fornecedor (Revisão 1) | A busca do Editar procura insumos para vincular, não filtra a tabela (design, Rodada 1) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 52](./SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md): revisão — `item_count` real.
- [Inventory 04](./SPEC-04-ITEM-LIFECYCLE-INVENTORY.md): revisão — a troca de unidade base limpa o preço dos fornecedores.
- `docs/inventory/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [x] Vincular, corrigir preço e desvincular pelas rotas do fornecedor, com as recusas do §4 (casos 01 a 16).
- [x] Preço recebido e devolvido na unidade de exibição, gravado na base, com histórico de toda mudança e sem histórico para o mesmo valor (casos 05 a 10).
- [x] Fornecedores do insumo no detalhe, com ordem e preço (casos 21 a 25).
- [x] Troca de unidade base limpa os preços com histórico; exclusão de insumo recém-criado leva vínculos e histórico (casos 17 e 18).
- [x] Isolamento por empresa no service e no banco (casos 19, 20, 25, 38 e 42).
- [x] Bloco `items` da gravação única, tudo ou nada, e busca para vincular (casos 31 a 43).
- [x] Concorrência sem impasse e sem duplicidade (casos 26 a 28).
- [x] Migração sobe e desce; `alembic check` limpo (casos 29 e 30).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

### `test_supplier_items.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | Vincular insumo (base g, exibição kg) sem preço | `201`, `price=null`, `price_source=null`; `item_count=1` no fornecedor |
| 02 | Vincular com `price: "32.9000"` | `201`, `price="32.9000"`, `price_source=manual`; no banco `0.03290000` por g; uma linha de histórico com `actor_name` |
| 03 | Vincular o mesmo par de novo | `409 SUPPLIER_ITEM_ALREADY_LINKED`, `field=item_id` |
| 04 | Vincular a fornecedor inativo; insumo inativo; insumo produzido | `409 SUPPLIER_INACTIVE`; `409 ITEM_INACTIVE`; `409 SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` |
| 05 | `PATCH` com preço novo | `200`, preço e `price_updated_at` novos; segunda linha de histórico |
| 06 | `PATCH` com o mesmo preço | `200`, sem linha nova e `price_updated_at` igual |
| 07 | `PATCH` com `price: null` | `200`, `price=null`, `price_source=manual`; histórico com `price=null` |
| 08 | `PATCH` sem a chave `price`; preço como número JSON; `"0"`; `"-1"`; `"1.12345"`; `"100000"` | `422 VALIDATION_ERROR` |
| 09 | Insumo com exibição em g: vincular a `"0.0329"` | Na base `0.03290000`; devolve `"0.0329"` |
| 10 | Trocar a exibição do insumo de kg para g depois de vincular a `"32.9000"` / kg | `GET` devolve `"0.0329"` e `unit=g` |
| 11 | `PATCH` de preço com fornecedor inativo e com insumo inativo | `200` (D8) |
| 12 | `DELETE` do vínculo | `204`; some da lista; `item_count=0`; histórico do par continua no banco |
| 13 | Vincular de novo depois do `DELETE`, sem preço | `price=null`; o histórico antigo continua |
| 14 | `PATCH`/`DELETE` de par sem vínculo | `404 SUPPLIER_ITEM_NOT_FOUND` |
| 15 | 21º fornecedor do mesmo insumo | `409 ITEM_SUPPLIER_LIMIT_REACHED` |
| 16 | `GET /suppliers/{id}/items` com paginação; com `search` (Revisão 1) | Só os do fornecedor, em ordem de nome; `meta` certo; `search` → `422` (campo extra) |
| 17 | Troca de unidade base de insumo recém-criado com dois vínculos com preço e um sem | Os dois com preço ficam `null`, `price_source=base_unit_change`, duas linhas de histórico; o sem preço não muda |
| 18 | Excluir insumo recém-criado com vínculo e histórico | `204`; vínculo e histórico apagados |
| 19 | Isolamento: insumo da empresa B no corpo; fornecedor da B no path | `404 ITEM_NOT_FOUND` com `field=item_id`; `404 SUPPLIER_NOT_FOUND` |
| 20 | Isolamento no banco: inserir direto um `SupplierItem` com `company_id` da A, fornecedor da A e insumo da B (com `begin_nested`) | `IntegrityError` da FK composta |

### `test_item_suppliers_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 21 | `GET /items/{id}/suppliers` com fornecedores ativo e inativo, com e sem preço | Ativos primeiro, depois nome; `unit` do insumo; `primary_vendor_name` |
| 22 | Insumo sem fornecedores; insumo produzido | `200`, `[]` |
| 23 | Insumo de outra empresa | `404 ITEM_NOT_FOUND` |
| 24 | Cozinheiro | `403 FORBIDDEN_ROLE` |
| 25 | Vínculos da empresa B ao mesmo nome de insumo | Fora da lista da A |

### `test_supplier_save_items.py` (Revisão 1; todo `PATCH` com o `expected_updated_at` do último `GET`)

| # | Caso | Esperado |
|---|------|----------|
| 31 | `link` sem preço e com `"38.9000"` | `200`; dois vínculos; uma linha de histórico só, a do com preço |
| 32 | `set_price` com valor novo, com o mesmo valor e com `null` | Histórico só no novo e no `null` |
| 33 | `unlink` | Vínculo some; histórico do par fica |
| 34 | `item_id` em `link` e em `unlink`; 101 operações; `items: null` | `422` com `field=items` |
| 35 | Cada recusa de `link` (insumo inexistente, inativo, produzido, já vinculado, com 20 fornecedores) e de `set_price`/`unlink` (par sem vínculo) | O código do §4.1 com `field=items.{bloco}.{i}.item_id` |
| 36 | `is_active: false` e `link` na mesma gravação; `is_active: true` e `link` num fornecedor inativo | `409 SUPPLIER_INACTIVE`, `field=is_active`; `200` |
| 37 | Tudo ou nada: dois `link` válidos e um terceiro inválido, mais nome novo | Erro do terceiro; nenhum vínculo novo; nome igual |
| 38 | Isolamento: insumo da empresa B em `link` | `404 ITEM_NOT_FOUND`, `field=items.link.0.item_id` |
| 39 | Gravação só com `items` | `updated_at` do fornecedor novo; `item_count` certo |
| 40 | `set_price` com fornecedor inativo e insumo inativo | `200` (D8) |

### `test_supplier_item_options.py` (Revisão 1)

| # | Caso | Esperado |
|---|------|----------|
| 41 | `search` por nome sem acento e por SKU, com insumos vinculado, com 20 fornecedores, inativo e produzido; 25 resultados possíveis | Só brutos e ativos, em ordem de nome, no máximo 20; `is_linked` e `at_supplier_limit` certos |
| 42 | Fornecedor da empresa B; cozinheiro; sem `search` | `404 SUPPLIER_NOT_FOUND`; `403 FORBIDDEN_ROLE`; `422` |

### `test_supplier_items_concurrency.py` (`committed_company`, provado com as travas desligadas)

| # | Caso | Esperado |
|---|------|----------|
| 26 | Dois `POST` do mesmo par ao mesmo tempo | Um `201`, um `409 SUPPLIER_ITEM_ALREADY_LINKED` |
| 27 | Dois `POST` de fornecedores diferentes para um insumo com 19 vínculos | Um `201`, um `409 ITEM_SUPPLIER_LIMIT_REACHED` |
| 28 | Dois `PATCH` de preço do mesmo vínculo ao mesmo tempo | Os dois `200`; o preço final é o do segundo a gravar; duas linhas de histórico, sem `DeadlockDetected` |
| 43 | Gravações de dois fornecedores que vinculam os mesmos dois insumos, enviados em ordens opostas; e uma gravação com `set_price` ao mesmo tempo que o `PATCH` por par do mesmo vínculo | Sem `DeadlockDetected`; todos `200` |

### `test_supplier_items_migration.py` (Postgres local)

| # | Caso | Esperado |
|---|------|----------|
| 29 | `upgrade` com insumos existentes | `uq_inventory_items_company_id` criada; tabelas e FKs compostas com os nomes do §6.1 |
| 30 | `downgrade` | Tabelas e constraint removidas; schema igual ao da Inventory 52 (diff) |
