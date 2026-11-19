# Inventory 24 — Insumo de revenda (`is_resale`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Transactions 16 (cabeça das migrações), [Inventory 12](./SPEC-12-PUBLIC-CONTRACT-SEMI-PREPARED-INVENTORY.md) |
| Bloqueia     | Inventory 25, Sales 03, Sales 04 |
| Referência   | [Acordo do `sales`](../../../docs/sales/ACORDO.md) decisões 25, 28 e 29 e fatos F16 e F17; [roteiro](../../sales/ROTEIRO-IMPLEMENTACAO.md) §3.5 |

> **Revisão 1 (2026-11-18) — leitura de `is_resale` pelo contrato (Sales 03):** o `sales` valida o destino do vínculo lendo `StockItemInfo` (`get_stock_items`), que não trazia a marcação. `StockItemInfo` ganha `is_resale: bool` (aditivo; `services/stock_items.py`, §6.8 e caso 19). Os leitores atuais (`recipes`) ignoram o campo.

> **Revisão 2 (2026-11-18) — só unidades (Sales 05):** "1 vendido = 1 baixado" só faz sentido para insumo de base `un`. `ListItemsQuery` ganha o filtro `base_unit` (`g`, `ml` ou `un`; `repository.list_items`, caso 20) para o `sales` listar só os itens de revenda em unidades. A regra "só `un`" é do `sales` (Sales 03, 04 e 05); o `CHECK` e o `mark_resale` desta spec não a aplicam.

> **Revisão 3 (2026-11-18) — mínimo no contrato (Sales 05):** `StockItemInfo` ganha também `min_stock: Decimal` (base, 4 casas; o `sales` converte com `to_display`), para a conferência mostrar "mínimo 2 L". Mesmo ponto do §6.8 e do caso 19.

> **Revisão 4 (2026-11-19) — implementação:** fora da lista, `test_item_resale_api.py` importa `make_device`, `device_cookie` e `API` de `tests/modules/operational/conftest.py` (caso 12); `services/items.py` ganhou `is_resale` também no `ItemListOut`; o README de código do `inventory` cita `resale.py`; nota no `CHANGELOG` do `operational` (§8). O autogenerate não detectou o `CHECK`: entrou à mão na migração.

> **Revisão 5 (2026-11-19) — categoria no contrato (Sales 05):** `StockItemInfo` ganha `category: str` (nome da categoria do insumo), pedido pela conferência e pelo resultado das vendas (Sales 05 revisão 1, Sales 06 revisão 1), que o supunham no contrato sem que nenhuma spec o criasse. Decisão do usuário em 2026-11-19. `get_stock_items` carrega a categoria com `selectinload` (`repository.get_items_by_ids(with_category=True)`), uma consulta a mais por chamada, nunca por insumo. Teste em `test_item_resale_public.py`. Aditivo: nenhum leitor atual muda.

---

## 1. Objetivo

Marcar quais insumos o restaurante **revende como vêm** (bebida, sobremesa pronta: 1 vendido = 1 baixado) para o `sales` oferecê-los no pareamento e no registro manual (decisões 25 e 29):

1. coluna `is_resale` no insumo, só para `raw` (nunca semi-preparado), padrão `false`;
2. editável no cadastro (`POST /items`) e na edição (`PATCH /items/{id}`), por admin e estoquista, com histórico;
3. filtro `is_resale` na lista (`GET /items`) e o campo na lista e no detalhe;
4. função de escrita no `public.py`, `mark_resale`, para o `sales` oferecer "Marcar como item de revenda e ligar" (decisão 28), com auditoria e sem `commit`.

## 2. Escopo

**Dentro do escopo**
- Model, migração, schemas, serviços, repositório, `mark_resale` e exportação; erro `RESALE_NOT_ALLOWED`; `test_architecture`.

**Fora do escopo**
- Telas: Inventory 25. Pareamento e busca do registro manual: Sales 03 e 04 (usam `list_items` com o filtro novo e `mark_resale`).
- Desmarcar muda só o filtro: os vínculos do `sales` continuam (decisão 28), sem regra aqui.
- `operational`: não muda. O endpoint do aparelho `GET /operational/inventory/items` reaproveita `ListItemsQuery` e `ItemListOut` (`operational/routers/reading.py:140-144`), então **aceita o filtro e devolve o campo novo** sem nenhuma alteração de código; o frontend do aparelho ignora campos extras (schemas zod não estritos).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `InventoryItem.is_resale` e o `CHECK` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_add_item_is_resale.py` | criar | Coluna e `CHECK`; `down_revision` é a migração da Transactions 16 (§6.2) |
| `backend/src/modules/inventory/schemas/items.py` | alterar | `CreateItemRequest`, `UpdateItemRequest`, `ItemOut`, `ItemListOut`, `ListItemsQuery` (§5) |
| `backend/src/modules/inventory/services/items.py` | alterar | Snapshot, criação, edição, saídas (§6.3) |
| `backend/src/modules/inventory/services/resale.py` | criar | `mark_resale` e `ResaleMark` (§6.4) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Filtro `is_resale` em `list_items` (§6.5) |
| `backend/src/modules/inventory/services/stock_items.py` | alterar | `StockItemInfo.is_resale` (§6.8) |
| `backend/src/modules/inventory/errors.py` | alterar | `resale_not_allowed` (§6.6) |
| `backend/src/modules/inventory/public.py` | alterar | Reexporta `ResaleMark` e `mark_resale` (§6.7) |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os dois nomes (caso 18) |
| `backend/tests/modules/inventory/test_items_create.py` | alterar | Resposta esperada e conjunto de campos do histórico ganham `is_resale` (§8) |
| `backend/tests/modules/inventory/test_items_list.py` | alterar | Item esperado da lista ganha `is_resale` (§8) |
| `backend/tests/modules/inventory/test_item_models.py` | alterar | Caso 14 (`CHECK`) |
| `backend/tests/modules/inventory/test_item_resale_api.py` | criar | Casos 01 a 13 e 20 |
| `backend/tests/modules/inventory/test_item_resale_public.py` | criar | Casos 15 a 17 e 19 |

Conferido no código (2026-11-18):
- `InventoryItem` não tem a coluna; a lista de `CHECK`s está em `model.py:115-127` (`kind_valid` na linha 125; o `CHECK` novo entra ao lado). A convenção gera `ck_inventory_items_<nome>`.
- `item_snapshot` (`services/items.py:102-107`) lista os campos que o histórico de criação e de exclusão guardam; `update_item` (`:520-566`) monta `proposed` e `audit.diff` sobre `_UPDATE_FIELDS` (`:497`); o `ItemOut` é montado em `:335-349` e o `ItemListOut` em `:440-449`; a lista filtra em `repository.list_items` (`:695-753`).
- `UpdateItemRequest` valida "campo não pode ficar vazio" para `name`, `category_id` e `correction_factor` (`schemas/items.py:216-218`); `is_resale` entra nessa lista.
- A edição de insumo e a criação usam `InventoryWriterContext` (admin e estoquista) nas rotas (`routers/items.py:62,81`); a leitura, `CurrentContext`.
- `semi_prepared.create_semi_prepared` (`services/semi_prepared.py:147`) cria o insumo `semi_prepared` sem a coluna: o padrão do banco (`false`) vale.
- Fixtures de teste inserem `InventoryItem` pelo model (`make_item`): sem `is_resale` no construtor, o padrão do servidor se aplica.
- Quem lista itens para outros módulos: `public.list_items` e `ListItemsQuery`/`ItemListOut` (`public.py:78,92`); o `recipes` não os usa.
- Cabeça atual do Alembic: `20954fe6c0e1`. A migração desta spec sai **depois** da Transactions 16 (roteiro §2: ordem 1, 5…): gerar com `alembic revision --autogenerate` com o banco já na migração da Transactions 16, para o `down_revision` ser a dela.

## 4. Contrato da API

Prefixo `/api/v1/inventory`.

| Rota | Mudança |
|------|---------|
| `POST /items` | Corpo aceita `is_resale: bool` (padrão `false`). Papéis como hoje (admin e estoquista) |
| `PATCH /items/{id}` | Corpo aceita `is_resale: bool`. `null` → `422` "Este campo não pode ficar vazio." Marcar um semi-preparado → `422 RESALE_NOT_ALLOWED` (campo `is_resale`) |
| `GET /items/{id}`, `POST /items`, `PATCH /items/{id}` | `ItemOut.is_resale` |
| `GET /items` | `ItemListOut.is_resale`; filtro `is_resale=true|false` (sem o parâmetro, traz todos) |
| `GET /items/{id}/history` | A mudança de `is_resale` aparece em `changes` (`{"is_resale": {"from": false, "to": true}}`); o texto é da Inventory 25 |

| Código | Status | Mensagem |
|--------|--------|----------|
| `RESALE_NOT_ALLOWED` | 422 | "Só insumos brutos podem ser itens de revenda." (campo `is_resale`) |

## 5. Schemas

```python
class CreateItemRequest(UnitDependentRequest):
    ...  # unchanged
    is_resale: bool = False

class UpdateItemRequest(BaseModel):
    ...  # unchanged
    is_resale: bool | None = None
    # partial_rules: "is_resale" joins the ("name", "category_id", "correction_factor") loop

class ItemOut(BaseModel):
    ...  # unchanged
    is_resale: bool  # sold as it comes; raw items only (sales decision 28)

class ItemListOut(BaseModel):
    ...  # unchanged
    is_resale: bool

class ListItemsQuery(PaginationParams):
    ...  # unchanged
    is_resale: bool | None = None
    base_unit: BaseUnit | None = None  # revision 2: the sales module lists only items in `un`
```

## 6. Especificação técnica

### 6.1. Model

```python
        CheckConstraint("kind = 'raw' OR is_resale = false", name="resale_only_raw"),
    ...
    # Sales decision 28: sold as it comes (drinks, ready desserts); never a semi-prepared item
    is_resale: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
```

### 6.2. Migração

Skill `migration`. `upgrade`: `add_column("inventory_items", Column("is_resale", Boolean, nullable=False, server_default=sa.text("false")))` e `create_check_constraint("resale_only_raw", "inventory_items", "kind = 'raw' OR is_resale = false")`. `downgrade`: `drop_constraint(op.f("ck_inventory_items_resale_only_raw"))` e `drop_column`. A marcação é configuração, não história, então o `downgrade` a apaga sem recusar (o `downgrade` de qualquer forma pede confirmação, `AGENT.md` §6.2). Validar `upgrade` → `downgrade -1` → `upgrade` no banco local e `uv run alembic check` limpo.

### 6.3. `services/items.py`

- `item_snapshot`: acrescenta `"is_resale"` à tupla de campos (o histórico de criação e a exclusão passam a guardá-lo).
- `create_item`: `is_resale=payload.is_resale` ao montar o `InventoryItem` (todo item criado pela rota é `raw`).
- `_UPDATE_FIELDS` ganha `"is_resale"`; em `update_item`, `proposed["is_resale"] = payload.is_resale if payload.is_resale is not None else item.is_resale`. Antes de aplicar, **depois** do `if not changes`: `if item.kind == ItemKind.SEMI_PREPARED and proposed["is_resale"]: raise errors.resale_not_allowed()` (enviar `false` para um semi-preparado é um "sem mudança").
- `ItemOut` e `ItemListOut`: `is_resale=item.is_resale`.

### 6.4. `services/resale.py`

```python
@dataclass(frozen=True, slots=True)
class ResaleMark:
    item_id: uuid.UUID
    name: str
    changed: bool  # False when the item was already marked


async def mark_resale(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ResaleMark:
    """Marks an active raw item as a resale item (sales decision 28) in the caller's transaction.
    Idempotent; never commits."""
```

1. `lock_item`-equivalente: `repository.get_item(for_update=True)`; inexistente ou de outra empresa → `InventoryContractError("unknown item")`.
2. `kind != raw` ou `is_active` falso → `InventoryContractError` (o `sales` só oferece insumos brutos ativos).
3. Já marcado → `ResaleMark(changed=False)`, sem auditoria.
4. Senão: `item.is_resale = True`, `flush` e `audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff({"is_resale": False}, {"is_resale": True}))`; log `inventory_item_resale_marked` (`company_id`, `item_id`, `actor_id`).

### 6.5. `repository.list_items`

`if query.is_resale is not None: stmt = stmt.where(InventoryItem.is_resale.is_(query.is_resale))`, junto do filtro de `kind`; `if query.base_unit is not None: stmt = stmt.where(InventoryItem.base_unit == query.base_unit)`.

### 6.6. `errors.py`

```python
def resale_not_allowed() -> AppError:
    """Only raw items are resale items (sales decision 28)."""
    return _unprocessable("RESALE_NOT_ALLOWED", "Só insumos brutos podem ser itens de revenda.", "is_resale")
```

(`_unprocessable(code, message, field)` é o auxiliar de `errors.py` que `unit_not_allowed` e `initial_cost_required` já usam, linhas 97-102.)

### 6.7. `public.py`

Entram no `__all__`: `ResaleMark`, `mark_resale`.

### 6.8. `services/stock_items.py`

`StockItemInfo` ganha `is_resale: bool` (depois de `is_active`) e `min_stock: Decimal` (base, depois de `stock_level`); `get_stock_items` os preenche com `item.is_resale` e `item.min_stock`. Nenhum teste monta `StockItemInfo` à mão (`grep -rn "StockItemInfo(" backend/tests`, 2026-11-18).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `CHECK` no banco, além do erro de API | Decisão 28: "nunca no semi-preparado, por `CHECK`"; a rota e o `mark_resale` mantêm a mesma regra |
| D2 | `mark_resale` só marca (não desmarca) e recusa insumo inativo | A única necessidade do `sales` é o "marcar na hora"; desmarcar é pela edição do insumo (decisão 28) |
| D3 | `mark_resale` não faz `commit` | O `sales` marca e liga o vínculo na mesma transação |
| D4 | `is_resale` no snapshot e no histórico | A mudança é auditada como qualquer campo do insumo; o texto do histórico vem na Inventory 25 |
| D5 | O aparelho da cozinha recebe o campo e o filtro sem mudança de código | Reaproveitamento de `ItemListOut` e `ListItemsQuery`; aditivo, sem efeito na tela do aparelho |

## 8. Ajustes em outras specs e regras

- **Testes existentes que quebram:**
  - `test_items_create.py` caso "returns the item with the initial balance" (`data == {...}`, linhas ~46-80): acrescentar `"is_resale": False` ao dicionário esperado.
  - `test_items_create.py` (linhas 137-139): o conjunto de campos do histórico de criação ganha `"is_resale"`.
  - `test_items_list.py` (linha ~67): o item esperado da lista ganha `"is_resale": False`.
  - `test_items_delete.py` não muda (lê campos pontuais do snapshot).
- **Inventory 02, 04 e 12:** notas de revisão: "`is_resale` no cadastro, na edição e na lista; semi-preparado nunca (Inventory 24)."
- **Operacional:** `docs/operational/` ganha uma nota de que `GET /operational/inventory/items` agora traz `is_resale` (sem mudança de código nem de tela).
- `rules/backend-architecture.md` §4: acrescentar "**Insumo de revenda (Inventory 24):** `ResaleMark`, `mark_resale`."
- Aprendizado do módulo: campo novo no `changes` aparece como "{campo} alterado" no histórico até o frontend ganhar o texto: tratado na Inventory 25.

## 9. Critérios de aceite

- [x] Coluna `is_resale` com padrão `false` e `CHECK` de só-bruto; `alembic check` limpo; `upgrade`/`downgrade -1`/`upgrade` validados no banco local.
- [x] `POST /items` e `PATCH /items/{id}` aceitam, gravam e auditam `is_resale`; semi-preparado marcado → `422 RESALE_NOT_ALLOWED`.
- [x] `GET /items` filtra por `is_resale`; `ItemOut` e `ItemListOut` trazem o campo; cozinheiro continua sem poder editar (`403`).
- [x] `mark_resale` marca e audita, é idempotente, não faz `commit` e recusa semi-preparado, inativo e insumo de outra empresa.
- [x] Casos da §10, `test_architecture` e a suíte completa do backend verdes.

## 10. Casos de teste

**`test_item_resale_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `POST /items` sem `is_resale` | `201`, `is_resale` false |
| 02 | `POST /items` com `is_resale: true` | `201`, `is_resale` true; o histórico de criação traz `is_resale` `{from: None, to: true}` |
| 03 | `PATCH` `{"is_resale": true}` (admin) e depois `false` | `200`; o histórico tem duas entradas `update` com `{"is_resale": {"from": false, "to": true}}` e o inverso |
| 04 | `PATCH` com o mesmo valor | `200`, sem entrada nova no histórico |
| 05 | `PATCH` `{"is_resale": null}` | `422`, campo `is_resale`, "Este campo não pode ficar vazio." |
| 06 | `PATCH` `{"is_resale": true}` em semi-preparado | `422 RESALE_NOT_ALLOWED`, campo `is_resale`; `{"is_resale": false}` nele: `200` sem mudança |
| 07 | Estoquista edita `is_resale`; cozinheiro tenta | `200`; `403 FORBIDDEN_ROLE` |
| 08 | `GET /items?is_resale=true`, `=false` e sem o filtro | Só as marcadas; só as não marcadas; todas |
| 09 | `ItemListOut` e `ItemOut` | Trazem `is_resale` |
| 10 | Insumo da empresa B | `PATCH` pela empresa A: `404 ITEM_NOT_FOUND`; lista da A não traz o da B |
| 11 | Excluir insumo recém-criado marcado | O histórico de exclusão guarda `is_resale` |
| 12 | `GET /operational/inventory/items?is_resale=true` com o aparelho | Aceita o filtro e traz o campo |
| 13 | Insumo semi-preparado criado pela receita | `is_resale` false |

**`test_item_models.py`**

| # | Caso | Esperado |
|---|------|----------|
| 14 | Inserir `semi_prepared` com `is_resale = true` | `IntegrityError` `ck_inventory_items_resale_only_raw` |

**`test_item_resale_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 15 | `mark_resale` de um bruto ativo | `changed` True; `is_resale` true; uma entrada de auditoria `update` com o autor; sem `commit` |
| 16 | Segunda chamada | `changed` False; nenhuma entrada nova |
| 17 | Semi-preparado; inativo; inexistente; da empresa B | `InventoryContractError`; nada gravado |
| 20 | `GET /items?base_unit=un` com insumos em g, ml e un | Só os de `un`; `base_unit=kg` → `422` |
| 19 | `get_stock_items` de um insumo marcado e de outro não | `StockItemInfo.is_resale` true e false; `min_stock` = o do cadastro (base) |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | `src.modules.inventory.public.__all__` | `INVENTORY_PUBLIC_API` com `ResaleMark` e `mark_resale`, além dos existentes |
