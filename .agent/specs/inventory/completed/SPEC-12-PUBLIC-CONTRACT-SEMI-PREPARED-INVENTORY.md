# Inventory 12 — Contrato público do estoque e regras do insumo semi-preparado

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-22) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 11 |
| Bloqueia     | Tech-spec 02, Tech-spec 03, Inventory 13 |
| Referência   | [Acordo do `tech-spec`](../../../docs/tech-spec/ACORDO.md) decisões 1, 2, 3, 5, 7, 8, 9, 16 e 36; `rules/backend-architecture.md` §4; PDF de contexto, "Sub-receitas e estoque de sub-produção" (título de seção do PDF) e "Impactos no módulo de estoque" |

> **Revisão 1 (2026-10-21) — busca por ingrediente (lote 2 do `tech-spec`):** o contrato ganha `search_item_ids(session, ctx, search, *, limit)` (§6.2), para a lista de fichas buscar por ingrediente sem ler as tabelas do estoque (Tech-spec 04). Casos 19 e 20 na §10.

> **Revisão 2 (2026-10-22) — nomes dos tipos de insumo (acordo, decisão 41, decisão do usuário): "Matéria-prima" virou **Insumo bruto** e "Sub-produção"/"sub-produto" virou **Insumo semi-preparado**, nos textos e no código (`kind` `raw` · `semi_prepared`; `semi_prepared`/`SemiPrepared`/`SEMI_PREPARED` nos nomes; categoria padrão "Semi-preparados"). Arquivo renomeado de `SPEC-12-PUBLIC-CONTRACT-SUB-PRODUCT-INVENTORY.md`; funções do contrato `create_semi_prepared`, `rename_semi_prepared`, `set_semi_prepared_status`, `SemiPreparedRequest`, `SemiPreparedNameTakenError`, arquivo `services/semi_prepared.py`; códigos `SEMI_PREPARED_MANAGED_BY_RECIPE` e `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`.


> **Revisão 3 (2026-10-22) — implementação:** (1) As duas consultas novas ficam no `database/repository.py` (`get_items_by_ids` e `search_item_ids`), como manda `rules/backend-architecture.md` §2; os serviços da §6.2 só as chamam. (2) `services/categories.py` passa a expor `audit_category` e `category_snapshot` (antes `_audit` e `_snapshot`), que o `semi_prepared.py` reaproveita para auditar a categoria "Semi-preparados". (3) A trava de status, unidade base e embalagens é o helper `refuse_semi_prepared` (`services/items.py`), usado também pelo `packages.py`. (4) Caso 17: o Postgres não deixa uma tabela temporária ter FK para uma tabela comum ("constraints on temporary tables may reference only temporary tables"); o teste cria uma tabela comum (`CREATE TABLE recipe_line_stub ...`), que some com o rollback da transação do teste. (5) Os testes comparam a auditoria sem ordem: o `created_at` empata dentro da transação do teste ([aprendizado](../../../docs/inventory/learn/2026-10-08-history-base-unit-by-time.md)).

> **Revisão 4 (2026-11-19) — Insumo de revenda (Inventory 24):** `is_resale` no cadastro, na edição e na lista (com filtro); semi-preparado nunca (`CHECK resale_only_raw` e `422 RESALE_NOT_ALLOWED`).
---

## 1. Objetivo

Abrir o estoque para o módulo `recipes` sem que o estoque passe a depender dele:

1. criar o `inventory/public.py`, com o que as fichas precisam ler (saldo, custo médio, unidade, FC e tipo dos insumos) e escrever (criar, renomear, inativar e reativar o insumo de uma sub-receita);
2. fazer a API do estoque recusar o que só a ficha pode mudar num insumo semi-preparado (nome, status, embalagens, unidade base e Entrada por compra);
3. recusar com `409 ITEM_IN_USE` a exclusão de um insumo que uma ficha referencia.

## 2. Escopo

**Dentro do escopo**
- `src/modules/inventory/public.py` e as implementações em `services/stock_items.py` e `services/semi_prepared.py`.
- Categoria "Semi-preparados" criada sob demanda (decisão 36).
- Travas do insumo semi-preparado em `update_item` (nome), `set_item_status`, `change_base_unit`, `create_package` e `create_movement` (Entrada).
- Exclusão de insumo referenciado por outra tabela → `409 ITEM_IN_USE`.
- Teste de arquitetura do contrato.

**Fora do escopo**
- Tabelas e rotas do `recipes`: Tech-spec 01 a 04. As FKs que vão referenciar `inventory_items` nascem na Tech-spec 02; aqui a regra do `ITEM_IN_USE` é testada com uma tabela temporária (§10, caso 17).
- Telas: Inventory 13.
- Custo teórico: calculado pelo `recipes` (decisão 2). O estoque continua só com o custo médio.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/public.py` | criar | Contrato público (§6.1) |
| `backend/src/modules/inventory/services/stock_items.py` | criar | `StockItemInfo` e `get_stock_items` (§6.2) |
| `backend/src/modules/inventory/services/semi_prepared.py` | criar | `SemiPreparedRequest`, erros do contrato, `create_semi_prepared`, `rename_semi_prepared`, `set_semi_prepared_status` (§6.3) |
| `backend/src/modules/inventory/constants.py` | alterar | `SEMI_PREPARED_CATEGORY_NAME = "Semi-preparados"` |
| `backend/src/modules/inventory/errors.py` | alterar | `semi_prepared_managed_by_recipe`, `semi_prepared_purchase_not_allowed`, `item_in_use` (§6.4) |
| `backend/src/modules/inventory/services/items.py` | alterar | Travas em `update_item`, `set_item_status`, `change_base_unit`; `delete_item` com `ITEM_IN_USE` (§6.5, §6.6) |
| `backend/src/modules/inventory/services/packages.py` | alterar | Trava em `create_package` (§6.5) |
| `backend/src/modules/inventory/services/movements.py` | alterar | Trava da Entrada em `create_movement` (§6.5) |
| `backend/tests/test_architecture.py` | alterar | Contrato do `inventory` (§10, caso 18) |
| `backend/tests/modules/inventory/test_inventory_public.py` | criar | Casos 01 a 10 |
| `backend/tests/modules/inventory/test_semi_prepared_rules.py` | criar | Casos 11 a 17 |

Conferido no código: nenhum módulo importa o `inventory` hoje (`grep -rn "modules.inventory" src/modules/auth src/modules/team` vazio). Os nomes dos arquivos de teste novos não repetem nenhum de `tests/` ([aprendizado](../../../docs/_shared/learn/2026-10-07-pytest-unique-test-basenames.md)). Nenhum teste existente muda: as travas só valem para `kind = 'semi_prepared'`, que nenhum teste atual usa.

## 4. Contrato da API

Prefixo `/api/v1/inventory`. Só mudam respostas de erro.

| Rota | Quando | Resposta |
|------|--------|----------|
| `PATCH /items/{item_id}` | Insumo semi-preparado com `name` diferente do atual | `409 SEMI_PREPARED_MANAGED_BY_RECIPE`, campo `name`. Os outros campos (SKU, categoria, descrição, unidade de exibição, mínimo, máximo, FC padrão) continuam editáveis |
| `PATCH /items/{item_id}/status` | Insumo semi-preparado, qualquer status | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| `POST /items/{item_id}/base-unit-change` | Insumo semi-preparado | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| `POST /items/{item_id}/packages` | Insumo semi-preparado | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| `POST /movements` | `movement_type = "purchase"` de um insumo semi-preparado | `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`. Saída, Perda e Ajuste seguem as regras atuais (decisão 9) |
| `DELETE /items/{item_id}` | Insumo recém-criado referenciado por outra tabela (linha de ficha, ficha da sub-receita) | `409 ITEM_IN_USE`; nada é apagado nem auditado |

Mensagens (texto de tela, PT-BR):

| Código | Mensagem |
|--------|----------|
| `SEMI_PREPARED_MANAGED_BY_RECIPE` | "Este insumo é de uma sub-receita. Altere-o pela ficha técnica." |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | "Insumos semi-preparados não recebem entrada por compra." |
| `ITEM_IN_USE` | "Este insumo é usado em fichas técnicas e não pode ser excluído." |

## 5. Schemas

Sem schema Pydantic novo. Os tipos do contrato público são `dataclass` (`rules/backend-architecture.md`: o `public.py` devolve DTOs, nunca models do ORM):

```python
@dataclass(frozen=True, slots=True)
class StockItemInfo:
    """What a recipe needs of an item. Quantities and costs in the base unit."""

    id: uuid.UUID
    name: str
    kind: ItemKind
    unit: Unit  # display unit
    base_unit: BaseUnit
    is_active: bool
    correction_factor: Decimal  # default FC, 2 places
    balance: Decimal  # base unit
    stock_level: StockLevel
    average_cost: Decimal | None  # per base unit, 8 places; None without any cost entry


@dataclass(frozen=True, slots=True)
class SemiPreparedRequest:
    """The item of a sub-recipe (tech-spec decisions 7 and 8). Quantities in `unit`."""

    name: str  # already cleaned (clean_name)
    unit: Unit  # unit of control: kg, l or un
    min_stock: Decimal
    max_stock: Decimal
    initial_quantity: Decimal  # 0 = no initial balance
    unit_cost: Decimal | None  # theoretical cost per BASE unit; required when initial_quantity > 0


class InventoryContractError(Exception):
    """Misuse of the contract (unknown item, wrong kind, invalid quantities): a bug of the caller."""


class SemiPreparedNameTakenError(InventoryContractError):
    def __init__(self, *, inactive: bool) -> None:
        super().__init__("an item with this name already exists")
        self.inactive = inactive
```

## 6. Especificação técnica

### 6.1. `public.py`

```python
"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).
"""

from src.modules.inventory.normalization import clean_name, normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items, search_item_ids
from src.modules.inventory.services.semi_prepared import (
    InventoryContractError,
    SemiPreparedNameTakenError,
    SemiPreparedRequest,
    create_semi_prepared,
    rename_semi_prepared,
    set_semi_prepared_status,
)
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible, to_base, to_display

__all__ = [...]  # every name above
```

`clean_name` e `normalize_name` entram no contrato para o nome da ficha ser normalizado igual ao do insumo (decisão 13). As funções de unidade, para a linha da composição converter para a base com as mesmas regras do estoque (decisão 11).

### 6.2. `services/stock_items.py`

```python
async def get_stock_items(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockItemInfo]:
    """Items of the caller's company, in one query plus the batch snapshot. Ids of another
    company or unknown ones are simply absent: the caller decides what that means."""
```

- Uma consulta `select(InventoryItem).where(company_id == ctx.company_id, id.in_(item_ids))` mais `repository.get_stock_snapshots` (lote, F3 do acordo). Nunca uma consulta por insumo.
- `stock_level` por `valuation.stock_level(balance, min_stock, max_stock)`.
- `average_cost` é o `average_cost_after` da última linha, **por unidade base**, sem arredondar para exibição: o `recipes` multiplica pela quantidade na base (decisão 2). Esconder R$ do cozinheiro é papel de quem exibe.
- `ids` vazio → `{}` sem consulta.

```python
async def search_item_ids(
    session: AsyncSession, ctx: SecurityContext, search: str, *, limit: int = 500
) -> set[uuid.UUID]:
    """Ids of the company's items (any kind, active or not) whose normalized name contains
    the normalized search, as GET /items does (Revision 1). Bounded: the caller turns them
    into recipes through its own where-used query."""
```

- Mesmo padrão de busca de `repository.list_items`: `normalized_name ILIKE '%…%'` com `escape_like(normalize_name(search))`. Sem SKU (a lista de fichas busca por nome de ingrediente).
- Texto vazio depois de limpar → conjunto vazio sem consulta. Até `limit` ids, por `normalized_name`.

### 6.3. `services/semi_prepared.py`

**`create_semi_prepared(session, ctx, request) -> StockItemInfo`**, sem `commit`:

1. `request.unit` precisa ser `kg`, `l` ou `un` (unidade de controle, PDF); `max_stock > min_stock`; `initial_quantity ≥ 0`; `unit_cost` presente e `≥ 0` quando `initial_quantity > 0`. Violação → `InventoryContractError` (o `recipes` valida antes e devolve o erro de campo).
2. Nome: `normalize_name(request.name)`; insumo com o mesmo nome → `SemiPreparedNameTakenError(inactive=not existing.is_active)`.
3. Categoria "Semi-preparados" (decisão 36): `find_category_by_normalized_name(normalize_name(SEMI_PREPARED_CATEGORY_NAME))`. Não existe → `insert_categories_skipping_existing` (seguro em concorrência) e nova busca; auditoria `create` da categoria. Existe inativa → reativa com auditoria `reactivate`, como `set_category_status`. O limite de 200 categorias não se aplica a esta criação (D3).
4. `InventoryItem` com `kind = semi_prepared`, `correction_factor = 1.00`, `base_unit = base_unit_of(unit)`, `unit`, mínimo e máximo convertidos para a base (`to_base`), `sku = None`, `description = None`. `IntegrityError` no nome único (corrida) → `SemiPreparedNameTakenError(inactive=False)`. Auditoria `create` do insumo (`audit_item`).
5. `initial_quantity > 0` → `add_initial_balance(input_quantity=initial_quantity, input_unit=unit, package=None, applied_factor=factor_to_base(unit), total_value=round_half_up(to_base(initial_quantity, factor) × unit_cost, MONEY_PLACES))`. O `unit_cost` vem do `recipes` (custo teórico por unidade base, decisão 8). Custo zero gera `total_value = 0.00` e custo médio zero (P2 do acordo: a Tech-spec 03 decide se chama com zero ou recusa antes).
6. Devolve `get_stock_items(...)[item.id]`. Log `inventory_semi_prepared_created` (sem valores em R$, como os outros logs do módulo).

**`rename_semi_prepared(session, ctx, item_id, name) -> None`**, sem `commit`: trava com `repository.get_item(..., for_update=True)` (o `lock_item` levantaria o `404` da API); insumo de outra empresa ou inexistente → `InventoryContractError`; `kind != semi_prepared` → `InventoryContractError`; nome igual (normalizado e exibido) → nada; nome de outro insumo → `SemiPreparedNameTakenError`; grava `name` e `normalized_name`, auditoria `update` com `{"name": {...}}`.

**`set_semi_prepared_status(session, ctx, item_id, *, is_active) -> None`**, sem `commit`: mesma trava; mesmas checagens de empresa e tipo; mesmo status → nada; senão grava e audita `deactivate` ou `reactivate`, como `set_item_status`.

As três funções reaproveitam `audit_item`, `item_snapshot` e `add_initial_balance` de `services/items.py` e as funções do repositório (`get_item`, `find_item_by_normalized_name`, `add_item`). `lock_item` e `check_item_uniqueness` **não** servem aqui: levantam os erros HTTP da API (`404`, `409`), e o contrato levanta as próprias exceções (§5), que o `recipes` traduz para o campo da tela dele.

### 6.4. `errors.py`

```python
def semi_prepared_managed_by_recipe(field: str | None = None) -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_MANAGED_BY_RECIPE",
        message="Este insumo é de uma sub-receita. Altere-o pela ficha técnica.",
        field=field,
    )


def semi_prepared_purchase_not_allowed() -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_PURCHASE_NOT_ALLOWED", message="Insumos semi-preparados não recebem entrada por compra."
    )


def item_in_use() -> AppError:
    return ConflictError(
        code="ITEM_IN_USE", message="Este insumo é usado em fichas técnicas e não pode ser excluído."
    )
```

### 6.5. Travas do insumo semi-preparado

Sempre depois do `lock_item` (decisão 20 do `inventory`) e antes de qualquer escrita:

| Onde | Regra |
|------|-------|
| `update_item` | `item.kind == "semi_prepared"` e `"name" in changes` → `semi_prepared_managed_by_recipe("name")`. A checagem vem depois do `diff`, para um `PATCH` que manda o mesmo nome passar |
| `set_item_status` | `item.kind == "semi_prepared"` → `semi_prepared_managed_by_recipe()`, mesmo quando o status pedido é o atual |
| `change_base_unit` | `item.kind == "semi_prepared"` → `semi_prepared_managed_by_recipe()`, antes da checagem de "recém-criado" |
| `packages.create_package` | `item.kind == "semi_prepared"` → `semi_prepared_managed_by_recipe()`. As outras rotas de embalagem não precisam de trava: um insumo semi-preparado nunca tem embalagem |
| `movements.create_movement` | `isinstance(payload, PurchaseRequest)` e `item.kind == "semi_prepared"` → `semi_prepared_purchase_not_allowed()`, logo depois da checagem de insumo inativo |

### 6.6. `delete_item` e `ITEM_IN_USE`

Mesmo padrão do `delete_category` (Inventory 01): auditoria e `DELETE` dentro de um savepoint, para a auditoria sumir junto com a exclusão que falhou:

```python
snapshot = ...  # unchanged, built before the delete
try:
    async with session.begin_nested():
        # Snapshot first: the entry outlives the rows (no foreign key on entity_id)
        await audit_item(session, ctx, item, AuditAction.DELETE, {...})
        await repository.delete_item(session, item)
except IntegrityError as exc:
    if _is_foreign_key_violation(exc):  # SQLSTATE 23503: a recipe still points to the item
        raise errors.item_in_use() from None
    raise
await session.commit()
```

- `_is_foreign_key_violation(exc)`: `getattr(exc.orig, "sqlstate", None) == "23503"`. O estoque não conhece o nome das FKs do `recipes` (decisão 5); qualquer FK com `RESTRICT` que aponte para o insumo produz o mesmo erro.
- As FKs do próprio estoque (embalagens e livro-razão) são `CASCADE` e não disparam o erro.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `average_cost` do contrato por unidade base, 8 casas | O custo da ficha multiplica quantidade na base por custo na base; arredondar para a unidade de exibição antes somaria erros em cada nível da árvore |
| D2 | O contrato recebe o `SecurityContext` (empresa, usuário e nome para a auditoria) | Mesmo padrão dos serviços do estoque; a auditoria precisa de quem fez |
| D3 | A categoria "Semi-preparados" não respeita o limite de 200 | É criada pelo sistema uma vez por empresa; recusar o cadastro da sub-receita por causa do limite de categorias seria um erro sem saída na tela da ficha |
| D4 | `ITEM_IN_USE` pelo código de erro do banco (`23503`), não por nome de constraint | O estoque não pode conhecer as tabelas do `recipes` (decisão 5) |
| D5 | O nome do insumo semi-preparado pode ser igual ao de um insumo inativo? Não: `SemiPreparedNameTakenError(inactive=True)` | Mesma regra do cadastro de insumo (Inventory 02); o `recipes` mostra "Já existe um insumo inativo com este nome" |
| D6 | A trava de status do insumo semi-preparado vale mesmo quando o status pedido é o atual | Resposta previsível para a tela: a rota não serve para insumos semi-preparados |

## 8. Ajustes em outras specs

Notas de revisão a acrescentar ao concluir:
- **Inventory 04:** "Revisão N (data) — Fichas técnicas: nome, status, troca de unidade base e embalagens de insumo semi-preparado recusados com `409 SEMI_PREPARED_MANAGED_BY_RECIPE`; exclusão de insumo referenciado por uma ficha recusada com `409 ITEM_IN_USE`; a auditoria da exclusão e o `DELETE` passam a ficar no mesmo savepoint (Inventory 12)."
- **Transactions 02:** "Revisão N — Entrada por compra de insumo semi-preparado recusada com `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED` (Inventory 12)."
- `rules/backend-architecture.md` §4: acrescentar o contrato atual do `inventory` (lista do §6.1), como já existe para o `auth`.
- `docs/inventory/SUMMARY.md` "Como usar": "Outros módulos usam o estoque só pelo `inventory/public.py`".

## 9. Critérios de aceite

- [x] `inventory/public.py` expõe exatamente a lista do §6.1, sem model do ORM; o teste de arquitetura confere.
- [x] `create_semi_prepared` cria o insumo, a categoria "Semi-preparados" (quando falta) e o saldo inicial, sem `commit`, com auditoria.
- [x] `rename_semi_prepared` e `set_semi_prepared_status` sincronizam e auditam; recusam insumo bruto e insumo de outra empresa.
- [x] As cinco travas da §6.5 respondem os códigos da §4; insumo bruto não muda de comportamento.
- [x] Exclusão de insumo referenciado → `409 ITEM_IN_USE`, sem apagar nem auditar.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Os insumos semi-preparados dos testes de API são inseridos pelo `make_item(kind="semi_prepared")` (sem fixture nova).

**`test_inventory_public.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `get_stock_items` com dois insumos da empresa A (um com saldo e custo, outro sem linhas), um da empresa B e um id inexistente | Só os dois da A; saldo e `average_cost` na base (`None` no sem linhas), `stock_level`, `kind`, `correction_factor` |
| 02 | `create_semi_prepared` "Molho Pomodoro" em kg, mínimo 2, máximo 10, sem estoque inicial | Insumo `semi_prepared`, base `g`, `min_stock` 2000, `max_stock` 10000, FC 1.00, na categoria "Semi-preparados" criada agora; auditorias `create` da categoria e do insumo; nenhuma linha no livro; a sessão continua com a transação aberta (sem `commit`) |
| 03 | Com estoque inicial 5 kg e `unit_cost` 0.01236 por g | Uma linha `initial_balance`: `input_quantity` 5.000, `input_unit` kg, `quantity` 5000, `total_value` 61.80, `average_cost_after` 0.01236 |
| 04 | Segunda sub-receita na mesma empresa; depois, categoria "Semi-preparados" inativada e terceira sub-receita | Reaproveita a categoria; na terceira, a categoria volta a ativa com auditoria `reactivate` |
| 05 | Nome igual ao de um insumo ativo; ao de um inativo; "molho  pomodoro" contra "Molho Pomodoro" | `SemiPreparedNameTakenError` com `inactive` False, True e False |
| 06 | Unidade `l` e `un`; unidade `g` | Bases `ml` e `un`; `g` → `InventoryContractError` |
| 07 | `rename_semi_prepared` para "Molho Pomodoro Rústico"; para o nome de outro insumo; com o id de um insumo bruto | Nome e `normalized_name` gravados, auditoria `update`; `SemiPreparedNameTakenError`; `InventoryContractError` |
| 08 | `set_semi_prepared_status` inativar, inativar de novo, reativar | Auditorias `deactivate` e `reactivate`; a segunda chamada não audita |
| 09 | `rename_semi_prepared` e `set_semi_prepared_status` com id da empresa B | `InventoryContractError` |
| 10 | `create_semi_prepared` com estoque inicial e `unit_cost` 0 | `total_value` 0.00 e custo médio 0 |

**`test_semi_prepared_rules.py`**

| # | Caso | Esperado |
|---|------|----------|
| 11 | `PATCH` de insumo semi-preparado com `name` novo; com o mesmo nome e `min_stock`/`max_stock`; com `description`, `sku`, `category_id`, `unit` (kg → g) e `correction_factor` | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` campo `name`; `200` nos outros |
| 12 | `PATCH .../status` de insumo semi-preparado, para inativo e para o status atual | `409` nos dois |
| 13 | `POST .../base-unit-change` de insumo semi-preparado recém-criado | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| 14 | `POST .../packages` de insumo semi-preparado | `409 SEMI_PREPARED_MANAGED_BY_RECIPE` |
| 15 | `POST /movements` de insumo semi-preparado com saldo: Entrada; Saída; Perda; Ajuste positivo | `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`; `201` nos outros três |
| 16 | As mesmas chamadas dos casos 11 a 14 num insumo bruto | Comportamento atual (sem `409` novo) |
| 17 | Tabela temporária `CREATE TEMP TABLE recipe_line_stub (item_id uuid REFERENCES inventory_items(id) ON DELETE RESTRICT)` com uma linha apontando para um insumo recém-criado; `DELETE /items/{item_id}` | `409 ITEM_IN_USE`; o insumo, as embalagens e o livro continuam; nenhuma auditoria `delete` |

**`tests/test_architecture.py`**

| # | Caso | Esperado |
|---|------|----------|
| 18 | `src.modules.inventory.public.__all__` | Igual ao conjunto do §6.1; nenhum objeto exportado é subclasse de `Base` |

**`test_inventory_public.py`** (Revisão 1)

| # | Caso | Esperado |
|---|------|----------|
| 19 | `search_item_ids` com "tomate" e "TOMATE" numa empresa com "Tomate Pelati" (ativo), "Tomate Cereja" (inativo) e "Cebola"; e a empresa B com "Tomate Seco" | Os dois tomates da empresa A, nos dois casos |
| 20 | `search_item_ids` com `"%"`, com `"   "` e com `limit=1` | Nenhum (curinga literal); conjunto vazio sem consulta; um id |
