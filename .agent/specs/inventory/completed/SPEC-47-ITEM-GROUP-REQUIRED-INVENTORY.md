# Inventory 47 — Grupo obrigatório no insumo e categoria opcional (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-12) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 46 (grupos, vínculos, `group_id` nulo preenchido pela migração) |
| Bloqueia     | Tech-spec 20, Inventory 49 |
| Referência   | [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md) decisões 5, 7, 8, 10, 12, 13, 18, 23 e 25, §4 e §5 (linha 2); [ADR-003](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) §2 e §5; [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md) §6.6 e §8; padrão: [Inventory 02](./SPEC-02-ITEMS-LEDGER-INVENTORY.md) e [Inventory 03](./SPEC-03-LIST-SUMMARY-INVENTORY.md) |

> **Revisão 1 (2026-12-12) — implementação:**
> - Migração `e613dfa46e9b`.
> - **Trava do grupo:** `repository.get_group(for_update=True)` passa a usar `FOR NO KEY UPDATE`, que também vale para o código da Inventory 46. Com `FOR UPDATE`, o desvincular entrava em deadlock com o cadastro de insumo: o cadastro segura o vínculo `FOR SHARE`, e a checagem da FK do grupo pede `FOR KEY SHARE`. O caso 17 reproduziu o deadlock antes da correção. `FOR NO KEY UPDATE` continua serializando vincular, desvincular, renomear e excluir entre si; a exclusão com insumo gravado na corrida segue caindo na FK (`409 GROUP_IN_USE`).
> - **Caso 30:** o cozinheiro não lê `GET /items/summary` (`403`, decisão 122 da contagem), então o caso roda com admin e estoquista.
> - **Arquivos de teste:** os casos 01 a 35, 37 e 48 a 51 ficam em `test_items_group_fields.py`; o 17, o 36 e o 46 em `test_item_groups_concurrency.py`, porque precisam de commits reais. Os testes que já existiam foram ajustados como a §10.0 previa.
> - **Fixtures:** `make_group` e `link_category`, da Inventory 46, viraram `make_item_group` e `link_group_category`, porque o `conftest.py` da contagem já tem uma fixture `make_group` (grupos de contagem). O `make_item` usa `group_a` ou `group_b` quando o grupo não é informado.
> - **Fora da lista:** `tests/modules/production/test_production_cook_app_read_only.py`, `tests/modules/stock_count/test_executions_api.py`, `tests/modules/recipes/test_recipe_import.py` e os testes de concorrência e de reversão do `inventory` que montam o corpo com o `committed_company`. Todos só ganharam o `group_id`.

---

## 1. Objetivo

Tornar o grupo obrigatório no insumo e a categoria opcional, presa ao grupo (decisões 5 e 7):

- `inventory_items.group_id NOT NULL` e `category_id` nulo, com migração (§6.1);
- cadastro, edição e importação com "Grupo" obrigatório e "Categoria" opcional, que só vale se estiver vinculada ao grupo (decisões 12 e 18; `422 CATEGORY_NOT_IN_GROUP`);
- filtro `group_id` repetido em `GET /items` e `GET /items/summary`, com os cards no recorte (decisão 13);
- `group` nas saídas do insumo e o texto `category` do contrato público com o nome do grupo quando não há categoria (decisão 8);
- o insumo produzido no grupo de sistema Produção, com grupo e categoria travados para edição direta (decisão 10).

## 2. Escopo

**Dentro do escopo**
- Migração: preenche o `group_id` que ficou nulo, `group_id NOT NULL`, `category_id` nulo, e o `downgrade` (ADR-003 §5).
- `CreateItemRequest`, `ImportItemRequest`, `UpdateItemRequest`, `ListItemsQuery`, `ItemsSummaryQuery` e as saídas `ItemOut`, `ItemListOut`, `ItemCookOut`.
- Todas as leituras do módulo que juntam a categoria do insumo (lista, contagem, livro-razão, lotes, etiquetas): junção externa com a categoria e o nome do grupo quando ela falta (§6.4).
- Importação de insumos com "Grupo" (§6.7).
- `create_semi_prepared` com o grupo Produção, criado sob demanda (§6.6).
- Uma linha do `sales` (§7 D9, aprovada).

**Fora do escopo**
- Categoria do insumo produzido vinda da sub-receita e o fim de "Semi-preparados" no código: **Tech-spec 20**. Até lá o produzido novo continua em "Semi-preparados", agora vinculada ao grupo Produção (§6.6).
- Telas (Visão Geral com filtro e coluna "Grupo", cadastro, edição, importação, histórico, aparelho): **Inventory 49**. As saídas mudam aqui (§4.6) e o frontend acompanha na 49, no mesmo PR da série (`api-contract` §7.1; D10).
- Campo `group` no `public.py` (`StockItemInfo`): decisão 8 e acordo §7.
- Contagem: as listas continuam por categoria (decisão 23); o insumo sem categoria entra pelo nome do grupo no texto e não entra numa seleção "por categorias" (§6.4).

---

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/alembic/versions/<rev>_inventory_require_item_group.py` | criar | Preenchimento, `NOT NULL`, `category_id` nulo e `downgrade` (§6.1). `down_revision` = revisão da Inventory 46 |
| `backend/src/modules/inventory/constants.py` | alterar | `GROUP_FILTER_MAX = 100` |
| `backend/src/modules/inventory/database/model.py` | alterar | `InventoryItem.group_id` obrigatório, `category_id` opcional, `relationship` `group` e `category` opcional (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Junções da §6.4; filtro e resumo por grupo; `get_group_category_for_share` |
| `backend/src/modules/inventory/schemas/items.py` | alterar | Entradas e saídas (§5) |
| `backend/src/modules/inventory/services/items.py` | alterar | `check_item_group_and_category`, cadastro, edição, travas do produzido, lista, resumo, `category_label` (§6.3, §6.5) |
| `backend/src/modules/inventory/services/groups.py` | alterar | `production_group` e `ensure_system_link` (§6.6) |
| `backend/src/modules/inventory/services/semi_prepared.py` | alterar | Grupo Produção e vínculo de "Semi-preparados" (§6.6) |
| `backend/src/modules/inventory/services/stock_items.py` | alterar | `category` com o nome do grupo quando falta a categoria (decisão 8) |
| `backend/src/modules/inventory/services/{movements,lots,labels,label_uses}.py` | alterar | `category_name` das saídas pelo rótulo da §6.4 |
| `backend/src/modules/inventory/services/imports.py` | alterar | Coluna "Grupo" e regras da §6.7 |
| `backend/src/modules/inventory/errors.py` | alterar | `group_not_found_for_item`, `category_not_in_group` (§4.7) |
| `backend/src/modules/sales/services/options.py` | alterar | **Outro módulo** (D9, aprovada): `category` com o nome do grupo quando o insumo não tem categoria |
| `backend/scripts/seed_count_and_label.py`, `backend/scripts/seed_verification.py` | alterar | Corpos de `POST /inventory/items` ganham `group_id` (um grupo "Geral" criado antes pela rota de grupos, com as categorias vinculadas) |
| `backend/tests/modules/inventory/conftest.py` | alterar | `group_a` e `group_b` (vinculados a `category_a` e à categoria de B); `make_item` com `group`; `item_payload` com `group_id`; helpers `insert_group` e `insert_link` para as outras pastas |
| `backend/tests/modules/{production,sales,stock_count}/conftest.py`, `tests/modules/inventory/test_count_ledger_concurrency.py`, `tests/modules/recipes/test_recipes_concurrency.py` | alterar | Todo `InventoryItem(...)` direto ganha `group_id` (pelos helpers do `conftest` do `inventory`) |
| `backend/tests/test_inventory_imports.py` | alterar | O `_Session` falso devolve grupos e vínculos; os 15 testes passam a ter a coluna "Grupo"; o teste de `category_action` vira o caso 47 |
| `backend/tests/modules/inventory/test_items_create.py`, `test_items_update.py`, `test_items_list.py`, `test_items_summary.py`, `test_items_history.py`, `test_inventory_public.py`, `test_semi_prepared_rules.py` | alterar | Casos 01 a 46 (§10) e os ajustes de testes existentes (§10.0) |
| `backend/tests/modules/inventory/test_item_group_required_migration.py` | criar | Casos 52 a 54 |
| `backend/src/modules/inventory/README.md` | alterar | Linha de `services/` cita o grupo no cadastro |

Conferido no código (skill `spec` §4):
- **Junções com a categoria do insumo** (`repository.py`): `list_active_item_ids` (:419), `list_countable_item_ids` (:445), `get_ledger_rows` (:466), `list_ledger` (:520), `list_items` (:1020), `get_lot_rows` (:1242), `list_lots` (:1326), `lot_input_lines` (:1610); `get_item` e `get_items_by_ids(with_category=True)` carregam `InventoryItem.category`. Com `JOIN` interno, o insumo sem categoria **sumiria** dessas leituras: todas viram junção externa (§6.4).
- **Quem lê `.category` do insumo:** `services/items.py` (:325, :365, :414, :440, :452), `stock_items.py:62` (contrato), `lots.py:414`, `label_uses.py:507`, `movements.py:244`, `labels.py:244`; fora do módulo, só `sales/services/options.py:35` (`ItemListOut.category.name`, via `public.list_items`). `stock_count` e `sales` (`review.py`, `confirming.py`) leem o texto `StockItemInfo.category`, que continua `str` (decisão 8). `production` guarda `category_name` da **ficha**, não do insumo.
- `alembic/env.py` e `docker-compose.yml` não mudam.

---

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Papéis como hoje: escrita de insumo por admin e estoquista (`InventoryWriterContext`), leitura por todos.

### 4.1. `POST /items`

Ganha `group_id` (**obrigatório**); `category_id` passa a ser **opcional** (ausente ou `null`).

```json
{ "name": "Alface crespa", "group_id": "5d1e…", "category_id": "9b3a…", "unit": "un", "...": "..." }
```

| Situação (na ordem) | Resposta |
|---------------------|----------|
| `group_id` ausente ou `null` | `422 VALIDATION_ERROR` |
| Grupo inexistente ou de outra empresa | `404 GROUP_NOT_FOUND`, `field: "group_id"` |
| Categoria inexistente ou de outra empresa | `404 CATEGORY_NOT_FOUND`, `field: "category_id"` (como hoje) |
| Categoria inativa | `422 CATEGORY_INACTIVE` (como hoje) |
| Categoria não vinculada ao grupo | `422 CATEGORY_NOT_IN_GROUP`, `field: "category_id"` |

O grupo de sistema Produção aceita insumo comprado (D3).

### 4.2. `PATCH /items/{item_id}`

Aceita `group_id` (não pode ser `null`) e `category_id`, que agora aceita `null` para limpar. Trocar o grupo é permitido a admin e estoquista (decisão 18). Valida o par **resultante** (grupo novo ou atual × categoria nova ou atual): fora do vínculo, `422 CATEGORY_NOT_IN_GROUP`. A API não limpa a categoria sozinha; o formulário a limpa (decisão 18).

Insumo produzido (decisão 10): mudar `group_id` ou `category_id` → `409 SEMI_PREPARED_MANAGED_BY_RECIPE`, com `field` igual ao campo. Mandar o valor atual passa (o diff vem antes da trava, como o nome hoje).

### 4.3. `GET /items`

Ganha `group_id` repetível (`?group_id=a&group_id=b`): insumos de **qualquer** um dos grupos. Sem o parâmetro, todos. Até 100 valores (`GROUP_FILTER_MAX`); id de outra empresa ou inexistente não casa com nada (como `category_id` hoje). Combina com os demais filtros, inclusive `category_id`.

Conferido em 2026-12-12 com o FastAPI 0.141.1 do projeto (teste descartável no scratchpad): `list[uuid.UUID]` num modelo de query com `extra="forbid"` aceita o parâmetro repetido, devolve `[]` sem ele e responde `422` para UUID inválido, para parâmetro desconhecido e acima do `max_length`.

### 4.4. `GET /items/summary`

Ganha o mesmo `group_id` repetível. Todos os cards respeitam o recorte de grupo (decisão 13), junto com `kind`:

- `total_stock_value`, `active_items`, `below_minimum`, `pending_limits`: como hoje, só nos insumos dos grupos escolhidos;
- `active_categories`: categorias **ativas vinculadas** a algum grupo do recorte, sem repetir (sem o parâmetro, a qualquer grupo da empresa). Muda o número de hoje: uma categoria ativa sem grupo (Inventory 46 D3) deixa de contar (D6).

### 4.5. Importação (`/items/import/*`)

A planilha ganha a coluna **"Grupo"**, obrigatória; "Categoria" passa a ser opcional (decisão 12). Regras e textos na §6.7. A prévia deixa de devolver `category_action` e `can_manage_category` (a importação não cria grupo nem categoria); devolve `original_group` quando o nome na planilha difere do cadastrado, como `original_category`. Os campos eram opcionais no schema do frontend (`import-service.ts`), então a falta deles não quebra a leitura.

### 4.6. Saídas do insumo

`ItemOut`, `ItemListOut` e `ItemCookOut`:
- `category: CategoryRefOut | null` (era obrigatório);
- `group: GroupRefOut` novo: `{ "id", "name", "is_system" }`.

`category_name` das saídas de movimentação (`MovementItemOut`), de lote e de etiqueta (`LotItemOut`) continua `str`: sem categoria, o nome do grupo (como o contrato público, decisão 8; D5).

O histórico (`GET /items/{id}/history`) passa a registrar `group_id` no snapshot e no diff do insumo (decisão 25), como já registra `category_id`.

### 4.7. Códigos de erro

| Código | Status | Mensagem (tela) | `field` |
|--------|--------|-----------------|---------|
| `GROUP_NOT_FOUND` | `404` | "Grupo não encontrado." (o da Inventory 46, com `field`) | `group_id` |
| `CATEGORY_NOT_IN_GROUP` | `422` | "Esta categoria não está no grupo escolhido. Escolha outra ou vincule-a ao grupo em Grupos." | `category_id` |

Reaproveitado: `SEMI_PREPARED_MANAGED_BY_RECIPE` (`errors.semi_prepared_managed_by_recipe(field)`).

---

## 5. Schemas — `inventory/schemas/items.py`

```python
class CreateItemRequest(UnitDependentRequest):
    name: ItemName
    sku: SkuText = None
    group_id: uuid.UUID  # groups decision 5
    category_id: uuid.UUID | None = None  # optional; must be linked to the group (decision 7)
    ...


class UpdateItemRequest(BaseModel):
    ...
    group_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None  # null clears it (decision 5)

    @model_validator(mode="after")
    def partial_rules(self) -> Self:
        ...
        for field in ("name", "group_id", "correction_factor", "is_resale"):  # category_id left the list
            ...


class GroupRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_system: bool


GroupFilter = Annotated[list[uuid.UUID], Field(max_length=GROUP_FILTER_MAX)]


class ListItemsQuery(PaginationParams):
    ...
    group_id: GroupFilter = []  # any of the groups (decision 13); empty = every group


class ItemsSummaryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ItemKind | None = None
    group_id: GroupFilter = []
```

`ItemOut`, `ItemListOut` e `ItemCookOut`: `category: CategoryRefOut | None` e `group: GroupRefOut`. `ImportItemRequest` herda `group_id` e `category_id` opcional.

---

## 6. Especificação técnica

### 6.1. Migração — `<rev>_inventory_require_item_group.py`

Mensagem `inventory: require item group`. `upgrade`, nesta ordem:

1. **Preencher** o `group_id` nulo (insumos cadastrados pela API entre a 46 e esta, Inventory 46 D13): os passos 1, 2, 3, 6 e 7 do SQL da Inventory 46 §6.2.2, com `AND i.group_id IS NULL` nos `UPDATE` e na seleção das categorias e dos produzidos; os `INSERT` com `ON CONFLICT DO NOTHING` (o grupo de sistema pelo índice parcial: `ON CONFLICT (company_id) WHERE is_system DO NOTHING`; o vínculo por `uq_inventory_group_categories_group_category`). Sem mexer em categoria de produzido (isso é da 46 e da Tech-spec 20).
2. Guarda: `RAISE EXCEPTION 'inventory items left without a group'` se sobrar algum.
3. `alter_column('inventory_items', 'group_id', nullable=False)`.
4. `alter_column('inventory_items', 'category_id', nullable=True)`. A FK `fk_inventory_items_category_id_inventory_categories` (`RESTRICT`) fica.

`downgrade` (ADR-003 §5), nesta ordem:
1. Para cada insumo sem categoria, a categoria com o nome normalizado do **grupo** dele (criada se faltar, `created_by` do grupo); o grupo de sistema dá a categoria "Semi-preparados" (`semi-preparados`), a da Inventory 12. Vínculo criado se faltar.
2. Guarda: nenhum insumo sem categoria.
3. `category_id NOT NULL`; `group_id` nulo.

Sem auditoria na migração (como a 46, D4 de lá). Validação como a Inventory 46 §6.2.4 (cada passo num comando, `downgrade -1` com confirmação, diff do schema contra um banco na revisão da 46, "não verificado" se a permissão recusar). Teste em banco próprio `ristoapp_migration_groups47_test` (D11).

### 6.2. `database/model.py`

```python
    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_groups.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Optional since Inventory 47; when set, linked to the group (checked by the service, decision 7)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    ...
    category: Mapped[InventoryCategory | None] = relationship(lazy="raise")
    group: Mapped[InventoryGroup] = relationship(lazy="raise")
```

`get_item` carrega `selectinload(InventoryItem.group)` junto com a categoria e as embalagens; `get_items_by_ids(with_category=True)` carrega os dois.

### 6.3. Grupo e categoria do insumo — `services/items.py`

```python
async def check_item_group_and_category(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, category_id: uuid.UUID | None
) -> None:
    """The group of the company; the category, when sent, active and linked to it. The link is
    read FOR SHARE: an unlink waits for this commit (Inventory 46 §6.6)."""
    group = await repository.get_group(session, company_id=ctx.company_id, group_id=group_id)
    if group is None:
        raise errors.group_not_found_for_item()
    if category_id is None:
        return
    await check_item_category(session, ctx, category_id)  # 404 and CATEGORY_INACTIVE, as today
    if not await repository.get_group_category_for_share(
        session, company_id=ctx.company_id, group_id=group_id, category_id=category_id
    ):
        raise errors.category_not_in_group()
```

- `stage_item` chama `check_item_group_and_category(payload.group_id, payload.category_id)` no lugar de `check_item_category`.
- `update_item` calcula o par resultante (`group_id` e `category_id` de `proposed`) e chama a checagem quando um dos dois mudou. O `"category_id"` de `proposed` passa a respeitar `"category_id" in sent` (hoje é `payload.category_id or item.category_id`, que não deixaria limpar). `_UPDATE_FIELDS` e `item_snapshot` ganham `group_id`.
- Produzido: depois do diff, `group_id` ou `category_id` em `changes` → `semi_prepared_managed_by_recipe(field)`, como o nome.
- `item_integrity_error`: `ITEM_GROUP_FK_CONSTRAINT` → `group_not_found_for_item()` (grupo excluído na corrida).
- Rótulo do texto da categoria (decisão 8), usado por `stock_items`, `movements`, `lots`, `labels` e `label_uses`:

```python
def category_label(category: InventoryCategory | None, group: InventoryGroup) -> str:
    """The category name, or the group's when the item has none (groups decision 8)."""
    return category.name if category is not None else group.name
```

### 6.4. Leituras com junção externa — `database/repository.py`

Em toda leitura listada na §3, `JOIN inventory_categories` vira `OUTER JOIN` (`isouter=True`, com `InventoryCategory.company_id == company_id` na condição da junção, como `list_items` já faz) e entra `JOIN inventory_groups` (interno: o grupo é obrigatório).

- `ItemRow` ganha `group: InventoryGroup`; `category` vira `InventoryCategory | None`.
- `LedgerRow`, `LotRow` e o retorno de `lot_input_lines` trocam `category: InventoryCategory` por `category_name: str`, selecionado como `func.coalesce(InventoryCategory.name, InventoryGroup.name)`.
- `list_active_item_ids` e `list_countable_item_ids` (contagem) ordenam por `func.coalesce(InventoryCategory.normalized_name, InventoryGroup.normalized_name)`, depois nome e `id`: o insumo sem categoria entra na lista na posição do nome do grupo, o mesmo texto que a contagem grava em `category_name` (D7). O filtro `category_ids` não pega insumo sem categoria.
- `list_items` filtra `InventoryItem.group_id.in_(query.group_id)` quando a lista não é vazia.
- `list_item_states(..., group_ids)` filtra da mesma forma; `count_active_categories(..., group_ids)` passa a contar `DISTINCT` categorias ativas com vínculo em `inventory_group_categories`, nos grupos do recorte ou em qualquer grupo da empresa.
- `get_group_category_for_share(session, *, company_id, group_id, category_id) -> bool`: `SELECT ... FOR SHARE` do vínculo.

### 6.5. Lista e resumo — `services/items.py`

`_to_list_out`, `build_item_out` e `_cook_out` montam `category` (ou `null`) e `group` (`GroupRefOut`). `get_summary` passa `query.group_id` a `list_item_states` e `count_active_categories`; a docstring deixa de dizer "the active categories are always the company's".

### 6.6. Insumo produzido — `services/groups.py` e `services/semi_prepared.py`

```python
async def production_group(session: AsyncSession, ctx: SecurityContext) -> InventoryGroup:
    """The system group "Produção", created on demand once per company (decision 10): past the
    limit of 10, and safe under concurrency through the partial unique index."""
```

- Acha o grupo `is_system` da empresa. Sem ele: `INSERT ... ON CONFLICT (company_id) WHERE is_system DO NOTHING RETURNING` com `name = PRODUCTION_GROUP_NAME`; inserido → auditoria `create` do grupo pelo autor da ficha; não inserido → lê o da transação concorrente.
- `ensure_system_link(session, ctx, group, category)`: vínculo com `ON CONFLICT DO NOTHING`; inserido → auditoria `update` do grupo (`{"category": {"from": null, "to": "<nome>"}}`). Ignora o limite de 15 (D4).
- `create_semi_prepared`: `group = await production_group(...)`; `category = await _semi_prepared_category(...)` (como hoje); `ensure_system_link(group, category)`; o insumo nasce com `group_id = group.id` e `category_id = category.id`. A Tech-spec 20 troca a categoria pela da sub-receita.

### 6.7. Importação — `services/imports.py`

- `FIELDS = ("name", "sku", "group", "category", "unit", ...)`; `HEADERS["group"] = "Grupo"`; `REQUIRED = ("name", "group", "unit", "initial_stock")`.
- Modelo: `Nome;SKU;Grupo;Categoria;Unidade;...` com o exemplo `Farinha de trigo;FAR-001;Mercearia;Secos;kg;1;20;5;35,00;1,00`.
- A prévia carrega os grupos da empresa e os vínculos (duas consultas). Grupo pelo nome normalizado, com a mesma equivalência de singular e plural da categoria. Categoria vazia → sem categoria. Preenchida → entre as categorias **ativas vinculadas ao grupo da linha**, com a mesma equivalência.
- Textos de linha bloqueada (`status = "invalid"`; para estoquista, prefixo "Peça a um administrador. ", como hoje):

| Caso | Texto |
|------|-------|
| Grupo vazio | "Informe o grupo do insumo na planilha." |
| Grupo inexistente | "Cadastre o grupo «Hortifruti» em Grupos para importar este insumo." |
| Categoria inexistente | "Cadastre a categoria «Folhas» no grupo «Hortifrúti» em Grupos para importar este insumo." |
| Categoria fora do grupo | "Vincule a categoria «Folhas» ao grupo «Hortifrúti» em Grupos para importar este insumo." |
| Categoria inativa | "Reative a categoria «Folhas» em Grupos para importar este insumo." |

- `category_action` e `can_manage_category` saem; `original_group` entra. A confirmação revalida pelo `stage_item` (§6.3).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A API recusa o par incoerente e não limpa a categoria sozinha ao trocar o grupo | Decisão 18: quem limpa é o formulário; uma limpeza silenciosa apagaria dado sem o usuário ver |
| D2 | `PATCH` aceita `category_id: null` para limpar | A categoria é opcional (decisão 5); sem isso não haveria como tirá-la |
| D3 | O grupo Produção aceita insumo comprado pelo cadastro | O acordo trava o grupo para renomear, excluir e vincular, não para receber insumo; recusar seria regra nova sem pedido |
| D4 | Os vínculos do sistema ignoram o limite de 15 | Decisão 10: o sistema ignora o limite de grupos; o mesmo raciocínio vale para o vínculo que ele mesmo cria |
| D5 | `category_name` de movimentação, lote e etiqueta continua `str`, com o nome do grupo | Mesma regra do contrato público (decisão 8); nenhuma tela dessas quebra |
| D6 | `active_categories` passa a contar só categorias vinculadas a grupos | Decisão 13 ("categorias ativas vinculadas aos grupos escolhidos"); sem recorte, "todos os grupos" |
| D7 | A contagem ordena o insumo sem categoria pelo nome do grupo | É o texto que ela grava em `category_name` (decisão 8); a contagem não muda (decisão 23) |
| D8 | `group_id` no filtro: até 100, sem `404` para id desconhecido | Mesmo comportamento do `category_id`; o teto só barra abuso |
| D9 | `sales/services/options.py` passa a usar o nome do grupo quando o insumo não tem categoria | `ItemListOut.category` pode ficar nulo. Aprovado pelo usuário em 2026-12-12 (a decisão 8 dizia que nenhum consumidor muda) |
| D10 | Saídas com `category` nulo e `group` novo já nesta spec; o frontend na 49 | Nenhuma tela atual cadastra insumo sem categoria, então o nulo só aparece pela API até a 49, que vem no mesmo PR |
| D11 | Teste da migração em banco próprio | Mesmo motivo da Inventory 46 D12 |
| D12 | A importação não oferece mais criar ou reativar categoria pela prévia | Decisão 12: a importação não cria grupo nem categoria; o lugar é a tela de grupos |

---

## 8. Ajustes em outras specs

- **Tech-spec 20:** troca, em `create_semi_prepared`, "Semi-preparados" pela categoria da sub-receita e acrescenta a troca de categoria na edição da ficha; usa `production_group` e `ensure_system_link` desta spec.
- **Inventory 49:** zod de `ItemOut`, `ItemListOut`, `ItemCookOut` (inclusive `features/inventory/device/service.ts`) com `category` nulo e `group`; filtro `group_id` repetido; histórico renderiza `group_id`; importação com "Grupo" e sem os botões de categoria; a coluna "Categoria" mostra vazio (ou o que o design definir) quando o insumo não tem categoria.

---

## 9. Critérios de aceite

- [x] Migração sobe num banco com insumos sem grupo e com insumos já migrados; `downgrade -1` (com confirmação) e `upgrade head` funcionam; `alembic check` limpo; schema igual ao da revisão da 46 depois do `downgrade`.
- [x] Cadastro, edição e importação exigem o grupo, aceitam sem categoria e recusam o par fora do vínculo (`422 CATEGORY_NOT_IN_GROUP`).
- [x] Insumo produzido: grupo e categoria travados para edição direta; o novo nasce no grupo Produção, criado sob demanda uma vez por empresa, também sob concorrência.
- [x] `GET /items` e `GET /items/summary` filtram por um ou vários grupos; os cards seguem o recorte.
- [x] Nenhuma leitura perde o insumo sem categoria (lista, contagem, livro-razão, lotes, etiquetas); o texto da categoria vira o nome do grupo onde é `str`.
- [x] Isolamento: grupo de outra empresa → `404` na escrita, nada na leitura.
- [x] Suíte completa do backend verde com `TEST_DB=local`. Por instrução do usuário (2026-12-12), ela roda uma vez depois da Tech-spec 20. Nesta spec rodaram a pasta `inventory` e os testes de importação (995 passed) e os demais módulos (1978 passed).

## 10. Casos de teste

### 10.0. Testes existentes que a mudança quebra

| Teste | O que muda |
|-------|-----------|
| Todo `InventoryItem(...)` direto (`conftest.py` de `inventory`, `production`, `sales`, `stock_count`; `test_count_ledger_concurrency.py`; `test_recipes_concurrency.py`) | Ganha `group_id` pelos helpers; sem isso, `NOT NULL` recusa |
| Corpos de `POST /items` (pelo `item_payload` ou escritos à mão) | Ganham `group_id` (um `grep` por `"/api/v1/inventory/items"` com `post(` em `tests/` acha os escritos à mão) |
| `test_items_create.py` e `test_items_history.py` que conferem o snapshot de `create` do insumo | O snapshot ganha `group_id` |
| `test_items_update.py`: "category_id: null → 422" | Passa a ser `200`, limpando a categoria (caso 13) |
| `test_items_summary.py`: `active_categories` | Conta só as vinculadas (caso 31) |
| `test_inventory_public.py:139` (auditoria do produzido) | Ganha os registros `create` do grupo Produção e `update` do vínculo |
| `tests/test_inventory_imports.py` (15 testes) | `_Session` com grupos e vínculos; coluna "Grupo"; `category_action` sai |

### 10.1. Cadastro e edição — `test_items_create.py`, `test_items_update.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 01 | `POST /items` com `group_id` e sem `category_id` | `201`; `category = null`, `group = {id, name, is_system}`; auditoria `create` com `group_id` e `category_id: null` |
| 02 | `POST` com `group_id` e categoria vinculada | `201` com os dois |
| 03 | `POST` sem `group_id`; com `group_id: null` | `422` |
| 04 | `POST` com grupo de B; inexistente | `404 GROUP_NOT_FOUND`, `field = "group_id"` |
| 05 | `POST` com categoria ativa não vinculada ao grupo | `422 CATEGORY_NOT_IN_GROUP`, `field = "category_id"` |
| 06 | `POST` com categoria inativa vinculada | `422 CATEGORY_INACTIVE` |
| 07 | `POST` no grupo de sistema (comprado) | `201` (D3) |
| 08 | `POST` pelo estoquista; pelo cozinheiro | `201`; `403` |
| 09 | `PATCH` `group_id` para G2 com a categoria atual vinculada a G2 | `200`; auditoria `update` com o diff de `group_id` |
| 10 | `PATCH` `group_id` para G2 com a categoria atual fora de G2 | `422 CATEGORY_NOT_IN_GROUP`; nada muda |
| 11 | `PATCH` `group_id` e `category_id: null` juntos | `200`, sem categoria |
| 12 | `PATCH` `category_id` para categoria fora do grupo atual | `422 CATEGORY_NOT_IN_GROUP` |
| 13 | `PATCH` `category_id: null` | `200`; categoria limpa; diff de `category_id` |
| 14 | `PATCH` `group_id: null` | `422` |
| 15 | `PATCH` `group_id` de B | `404 GROUP_NOT_FOUND` |
| 16 | `PATCH` de insumo produzido: `group_id` novo; `category_id` novo; os mesmos valores atuais | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` com `field` `group_id`; com `category_id`; `200` sem auditoria |
| 17 | Corrida: vínculo apagado por outra transação entre a checagem e o `commit` (commits reais; a outra sessão desvincula enquanto o cadastro segura o `FOR SHARE`) | O desvincular espera e responde `409 CATEGORY_IN_USE_IN_GROUP`; o insumo fica coerente |
| 18 | Corrida: grupo excluído entre a checagem e o `INSERT` (`monkeypatch` em `get_group`) | `404 GROUP_NOT_FOUND` pela FK |

### 10.2. Saídas — `test_items_list.py`, `test_items_create.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 19 | `GET /items/{id}`, `GET /items` e a versão do cozinheiro de um insumo sem categoria | `category = null` e `group` nos três |
| 20 | Livro-razão (`GET /movements`), lotes e etiquetas de um insumo sem categoria | `category_name` = nome do grupo; o insumo aparece |
| 21 | `public.get_stock_items` de insumo sem categoria | `category` = nome do grupo (decisão 8) |
| 22 | Opções de venda (`sales`) com item de revenda sem categoria | `category` = nome do grupo (D9) |
| 23 | Contagem: `list_countable_item_ids` e `list_active_item_ids` com insumos com e sem categoria | Todos presentes; o sem categoria na posição do nome do grupo; filtro por categoria não o inclui |
| 24 | Histórico depois de trocar o grupo | Entrada `update` com `group_id` de/para |

### 10.3. Filtro e resumo — `test_items_list.py`, `test_items_summary.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 25 | `GET /items?group_id=G1` | Só os de G1 |
| 26 | `GET /items?group_id=G1&group_id=G2` | Os de G1 e G2 |
| 27 | `group_id` de B; inexistente | Lista vazia, `200` |
| 28 | `group_id` com 101 valores; valor que não é UUID | `422` |
| 29 | `group_id=G1` com `category_id` e `kind` | Interseção dos três |
| 30 | `GET /items/summary?group_id=G1`: valor, ativos, abaixo do mínimo e pendentes | Só dos insumos de G1 (valor do cozinheiro continua `null`) |
| 31 | `active_categories` sem filtro, com G1, com G1 e G2 (categoria vinculada aos dois), com categoria ativa sem grupo e uma inativa vinculada | Distintas, só ativas e vinculadas: a sem grupo não conta; a compartilhada conta uma vez |
| 32 | `summary` com `group_id` e `kind` | Os dois filtros juntos |

### 10.4. Produzido — `test_inventory_public.py`, `test_semi_prepared_rules.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 33 | `create_semi_prepared` numa empresa sem grupo de sistema | Cria "Produção" (`is_system`), vincula "Semi-preparados" e põe o insumo nos dois; auditoria `create` do grupo e `update` do vínculo |
| 34 | Segundo `create_semi_prepared` | Reaproveita grupo e vínculo; nenhuma auditoria de grupo nova |
| 35 | `create_semi_prepared` com a empresa já em 10 grupos | Cria o grupo de sistema (11) |
| 36 | Duas fichas de produção criadas ao mesmo tempo numa empresa sem grupo de sistema (commits reais) | Um grupo de sistema só; os dois insumos nele |
| 37 | Grupo de sistema com 15 categorias e "Semi-preparados" fora | O vínculo do sistema entra (16) (D4) |

### 10.5. Importação — `tests/test_inventory_imports.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 38 | Modelo | Começa por `Nome;SKU;Grupo;Categoria;` |
| 39 | Planilha sem a coluna "Grupo" | `missing = ["group"]` |
| 40 | Linha sem categoria, grupo válido | `valid`; payload com `category_id = None` |
| 41 | Grupo "Hortifruti" com "Hortifrúti" cadastrado; "Carne" com "Carnes" | Resolve; `original_group` quando o texto difere |
| 42 | Grupo vazio; inexistente | `invalid` com os textos da §6.7 |
| 43 | Categoria inexistente; fora do grupo; inativa | `invalid` com os textos da §6.7 |
| 44 | Linha bloqueada para o estoquista | Texto com "Peça a um administrador. " |
| 45 | Categoria vinculada a outro grupo e também ao da linha | `valid` |
| 46 | Confirmar quando o vínculo saiu entre a prévia e a confirmação | `422 CATEGORY_NOT_IN_GROUP` (pela revalidação), nada criado |
| 47 | Nenhuma linha traz `category_action` nem `can_manage_category` | Ausentes |

### 10.6. Isolamento e papéis — `test_items_create.py`

| # | Cenário | Esperado |
|---|---------|----------|
| 48 | Admin de A cadastra com grupo de A e categoria de B vinculada a um grupo de B | `404 CATEGORY_NOT_FOUND` |
| 49 | Admin de A edita insumo de B com grupo de A | `404 ITEM_NOT_FOUND` |
| 50 | Filtro com grupo de A pelo admin de B | Lista vazia |
| 51 | Cozinheiro com `group_id` na lista | `200`, saída do cozinheiro com `group` |

### 10.7. Migração — `test_item_group_required_migration.py` (só `TEST_DB=local`)

`PREVIOUS` = revisão da 46; `MIGRATION` = a desta spec; banco `ristoapp_migration_groups47_test`.

| # | Cenário | Esperado |
|---|---------|----------|
| 52 | Semente na revisão da 46 com um insumo comprado sem grupo (categoria "Bebidas" sem grupo), um com grupo, e um produzido sem grupo numa empresa sem grupo de sistema; `upgrade` | O sem grupo vai para o grupo "Bebidas" (criado) com vínculo; o produzido para "Produção" (criado); `group_id NOT NULL`; `category_id` aceita nulo |
| 53 | `upgrade`, um insumo comprado sem categoria no grupo "Mercearia" e um produzido sem categoria; `downgrade` | Categoria "Mercearia" criada e vinculada; o produzido em "Semi-preparados"; `category_id NOT NULL`; `group_id` aceita nulo |
| 54 | `upgrade` com o grupo "Mercearia" e uma categoria "mercearia" já existente; `downgrade` | Reaproveita a categoria existente; nenhuma duplicada |
