# Inventory 60 — Leituras públicas dos insumos contáveis por grupo de insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 50](./SPEC-50-GROUP-CMV-FLAG-INVENTORY.md) (concluída: `list_countable_item_ids` com `cmv_only`) |
| Bloqueia     | [Stock-Count 52](../../stock-count/completed/SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) (escopo `item_groups`) |
| Referência   | [Acordo da remodelagem da contagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisão **186** (parcial por grupo de insumo, com todos os insumos do grupo); Stock-Count 52 §6.1 e P1 (aprovada em 2026-12-20). Sem frame |

---

## 1. Objetivo

Dar à contagem duas leituras do `inventory`, pelo `public.py`, para a parcial por grupo de insumo da Stock-Count 52:

1. `get_group_refs`: id e nome dos grupos de insumo pedidos que existem na empresa. Serve para a contagem recusar grupo desconhecido ou de outra empresa.
2. `list_countable_item_ids_of_groups`: os insumos **contáveis** dos grupos pedidos, contem ou não no CMV. Contável é ativo, ou inativo com saldo (decisões 115 e 150 do acordo da contagem e da etiqueta), a mesma regra da contagem completa.

## 2. Escopo

**Dentro do escopo**
- Parâmetro `group_ids` em `repository.list_countable_item_ids`.
- Repositório `get_group_refs`.
- As duas funções em `services/count_reads.py`, reexportadas no `public.py` e no `__all__`.

**Fora do escopo**
- Rota HTTP: nenhuma. A tela lê os grupos pela lista que já existe (`GET /inventory/groups`).
- Uso pela contagem: Stock-Count 52.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_countable_item_ids(..., group_ids=None)`; `get_group_refs` (§6.1) |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `get_group_refs`, `list_countable_item_ids_of_groups` (§6.2) |
| `backend/src/modules/inventory/public.py` | alterar | Import e `__all__` das duas funções |
| `backend/tests/test_architecture.py` | alterar | `INVENTORY_PUBLIC_API` com os dois nomes |
| `backend/tests/modules/inventory/test_count_reads.py` | alterar | Casos 01 a 07 |
| `backend/src/modules/inventory/README.md` | alterar | Só se a tabela de arquivos citar as leituras da contagem (nenhum arquivo novo) |

**Sem mudança:** models, migração, routers, schemas, `list_countable_item_ids` e `list_cmv_countable_item_ids` (mesmo comportamento sem `group_ids`).

## 4. Contrato da API

Sem rota nova nem mudança de rota. O contrato é o `public.py` (§6.2).

## 5. Schemas

Nenhum schema HTTP. `get_group_refs` devolve o `ItemGroupRef(id, name)` que já existe (`count_reads.py`, Stock-Count 38).

## 6. Especificação técnica

### 6.1. `database/repository.py`

```python
async def list_countable_item_ids(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    limit: int,
    cmv_only: bool = False,
    group_ids: Collection[uuid.UUID] | None = None,
) -> list[uuid.UUID]:
    """Active items, and the inactive ones with a balance, by category name, item name and id.
    With `cmv_only`, only the items of the groups that count in the CMV (Inventory 50 §6.3); with
    `group_ids`, only the items of those groups, CMV or not (Inventory 60)."""
    ...
    if group_ids is not None:  # the group is already joined by _with_category_and_group, scoped to the company
        stmt = stmt.where(InventoryItem.group_id.in_(list(group_ids)))
```

Com `group_ids` vazio a resposta é `[]` (o `IN ()` vazio do SQLAlchemy não devolve linha). A função de serviço evita a consulta nesse caso.

```python
async def get_group_refs(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """{group: name} of the company's groups among the given ids; another company's or unknown ids are absent."""
    if not group_ids:
        return {}
    stmt = select(InventoryGroup.id, InventoryGroup.name).where(
        InventoryGroup.company_id == company_id, InventoryGroup.id.in_(group_ids)
    )
    return {group_id: name for group_id, name in (await session.execute(stmt)).all()}
```

### 6.2. `services/count_reads.py`

```python
async def get_group_refs(
    session: AsyncSession, ctx: TenantContext, group_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ItemGroupRef]:
    """The item groups of the company among the given ids (remodeling decision 186: a partial count
    by item group refuses an unknown one). Reads only; another company's or unknown ids are absent.
    The system group (Produção) is a group like the others."""
    rows = await repository.get_group_refs(session, company_id=ctx.company_id, group_ids=list(set(group_ids)))
    return {group_id: ItemGroupRef(id=group_id, name=name) for group_id, name in rows.items()}


async def list_countable_item_ids_of_groups(
    session: AsyncSession, ctx: TenantContext, group_ids: Collection[uuid.UUID], *, limit: int
) -> list[uuid.UUID]:
    """What a partial count by item group holds (remodeling decision 186): the active items and the
    inactive ones with a balance of the given groups, CMV or not, by category name then item name.
    `limit` bounds the answer: the caller asks for its maximum plus one."""
    if not group_ids:
        return []
    return await repository.list_countable_item_ids(
        session, company_id=ctx.company_id, limit=limit, group_ids=list(set(group_ids))
    )
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Reaproveitar `list_countable_item_ids` com um filtro, em vez de uma consulta nova | A regra de "contável" (ativo, ou inativo com saldo) fica num lugar só, igual para a completa e a parcial |
| D2 | O grupo de sistema Produção entra como os outros | 186: "cada grupo inclui todos os seus insumos". O grupo de sistema é um grupo de insumo (F7 do acordo dos grupos CMV) |
| D3 | `ItemGroupRef` reaproveitado | Já é o tipo público do grupo de insumo para a contagem (Stock-Count 38) |

## 8. Ajustes em outras specs e testes existentes

- `tests/test_architecture.py`: `INVENTORY_PUBLIC_API` ganha `get_group_refs` e `list_countable_item_ids_of_groups`. Sem isso, o teste do contrato público falha.
- Nenhum outro teste muda: o parâmetro novo tem padrão `None`.

## 9. Critérios de aceite

- [x] `get_group_refs` devolve só os grupos da empresa entre os pedidos, com o nome.
- [x] `list_countable_item_ids_of_groups` devolve ativos e inativos com saldo dos grupos pedidos, inclusive de grupo fora do CMV, na ordem categoria → nome → id, respeitando `limit`.
- [x] Nenhum dos dois devolve dado de outra empresa.
- [x] `list_countable_item_ids` e `list_cmv_countable_item_ids` sem mudança de resultado (regressão).
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

**`tests/modules/inventory/test_count_reads.py`**

1. `get_group_refs` com dois grupos da empresa e um id desconhecido: só os dois, com o nome.
2. `get_group_refs` com um grupo da empresa B: ausente na resposta da empresa A.
3. `list_countable_item_ids_of_groups` com um grupo CMV e um grupo fora do CMV: os insumos dos dois.
4. Inativo com saldo entra; inativo sem saldo, não; insumo de outro grupo, não.
5. Ordem por categoria, depois nome; `limit=2` com três insumos devolve dois.
6. Grupo da empresa B passado pela empresa A: nenhum insumo dele.
7. Lista vazia de grupos: `[]`, sem consulta (sem exceção).
