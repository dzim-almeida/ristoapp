# Inventory 50 — Opção "conta no CMV" no grupo de insumo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-13) |
| Camada       | Backend (FastAPI) |
| Dependências | [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md) (grupos), [Inventory 47](./SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md) (grupo obrigatório no insumo) |
| Bloqueia     | [Stock-Count 35](../../stock-count/completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md), [Stock-Count 36](../../stock-count/completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md); spec de frontend da série (depois do design) |
| Referência   | [Acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) decisões 179 e 182 (Revisão 1) e leves L1 e L2; [ADR-003 do inventory](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) §2.6 ("Entra no CMV" deixado para uma série própria). Sem frame: o design vem depois desta spec |

> **Revisão 1 (2026-12-13) — implementação:** migração `457aa0bc89c4` (encadeada em `ca51f522588d`). O `test_item_groups.py` (Inventory 46, caso 14) conferia o conjunto exato de campos do `GroupOut` e passou a incluir `counts_in_cmv`; é o único teste de hoje ajustado, e só por causa do campo novo. `list_cmv_countable_item_ids` e `has_cmv_group` entraram também na lista `INVENTORY_PUBLIC_API` do `tests/test_architecture.py` (arquivo de apoio). A decisão 182 foi corrigida pela Revisão 1 do acordo (insumo em um só grupo, já garantido por `group_id NOT NULL`): não há migração com recusa nesta spec.

---

## 1. Objetivo

Cada grupo de insumo (`inventory_groups`) ganha a opção **"conta no CMV"** (`counts_in_cmv`), editada pelo admin, mostrada na lista e no detalhe do grupo e usada como filtro da lista. Todos os grupos, os de hoje e os novos, começam **marcados** (L1 corrigida): a contagem e o CMV só mudam quando o admin desmarca um grupo. O `public.py` passa a dar à contagem os insumos contáveis dos grupos marcados.

## 2. Escopo

**Dentro do escopo**
- Coluna `counts_in_cmv` (padrão `true`) e migração.
- Rota própria para mudar a opção, que vale também para o grupo de sistema Produção (D2), com auditoria.
- `counts_in_cmv` no `GroupOut` (lista e detalhe) e filtro `counts_in_cmv` na lista.
- Duas leituras públicas para a contagem: `list_cmv_countable_item_ids` e `has_cmv_group`.

**Fora do escopo**
- Uso da opção na contagem, no fechamento e no CMV: [Stock-Count 35](../../stock-count/completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) e [36](../../stock-count/completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md).
- Telas (opção na lista e no detalhe do grupo, filtro, rótulo da mudança no histórico): spec de frontend, depois do design.
- Grupos das fichas (`recipe_category_groups`): não ganham a opção (Revisão 1, R1).
- Remoção dos grupos de contagem: série seguinte (Revisão 1, R2).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `counts_in_cmv` no `InventoryGroup` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_add_group_cmv_flag.py` | criar | Coluna com padrão `true` (§6.6) |
| `backend/src/modules/inventory/schemas/groups.py` | alterar | `counts_in_cmv` em `ListGroupsQuery` e `GroupOut`; `GroupCmvRequest` (§5) |
| `backend/src/modules/inventory/routers/groups.py` | alterar | `PATCH /groups/{group_id}/cmv` (§4) |
| `backend/src/modules/inventory/services/groups.py` | alterar | `_to_out`, `list_groups` com filtro, `set_counts_in_cmv` (§6.2) |
| `backend/src/modules/inventory/database/repository.py` | alterar | Filtro de `list_groups`; `list_countable_item_ids(..., cmv_only)`; `has_cmv_group` (§6.3) |
| `backend/src/modules/inventory/services/count_reads.py` | alterar | `list_cmv_countable_item_ids`, `has_cmv_group` (§6.4) |
| `backend/src/modules/inventory/public.py` | alterar | Exporta as duas leituras |
| `backend/src/modules/inventory/README.md` | alterar | Linha de `count_reads` (insumos CMV) se o resumo citar as leituras |
| `backend/tests/modules/inventory/test_item_groups_cmv.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/inventory/test_item_groups_cmv_migration.py` | criar | Casos 15 e 16 (Postgres local, padrão de `test_item_groups_migration.py`) |

Conferido no código (2026-12-13):
- `InventoryGroup` tem `name`, `normalized_name` e `is_system`; o grupo de sistema é criado por `production_group` (`services/groups.py:151`) com `insert_system_group`: o `server_default` vale para ele sem mudança nessa função.
- `_get_editable` recusa toda escrita no grupo de sistema com `409 GROUP_SYSTEM_LOCKED` (decisões 10 e 11 do [acordo dos grupos](../../../docs/inventory/ACORDO-GRUPOS.md)). A rota nova não passa por ele (D2).
- `group_snapshot` (só `name`) alimenta a auditoria de criar, renomear e excluir; `test_item_groups.py:225`, `:310` e `:387` conferem esses `changes` exatos. A rota nova grava a própria diferença e não muda `group_snapshot`: nenhum desses testes quebra.
- `list_countable_item_ids` (`database/repository.py:669`) ordena por categoria (`CATEGORY_LABEL_KEY`), nome e id e corta em `limit`; o filtro por grupo entra no SQL, antes do corte.
- Grupo não se inativa e só é excluído sem insumos (decisão 11): não há grupo marcado "inativo" a tratar.

## 4. Contrato da API

Prefixo `/api/v1/inventory`.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /groups` | todos os papéis (como hoje) | `200` | `PaginatedResponse[GroupOut]`; query nova `counts_in_cmv` (`true`/`false`, opcional) |
| `GET /groups/{group_id}` | todos | `200` | `GroupDetailOut` com `counts_in_cmv` |
| `PATCH /groups/{group_id}/cmv` | admin | `200` | `SuccessResponse[GroupOut]` |

`POST /groups` não muda: o grupo novo nasce marcado (D3). `GET /groups/options` não muda.

Erros da rota nova:

| Código | Status | Quando |
|--------|--------|--------|
| `GROUP_NOT_FOUND` | `404` | Id inexistente ou de outra empresa (o de hoje) |
| `FORBIDDEN_ROLE` | `403` | Estoquista ou cozinheiro |
| `VALIDATION_ERROR` | `422` | Corpo sem `counts_in_cmv`, com `null`, texto ou número |

## 5. Schemas (`schemas/groups.py`)

```python
class ListGroupsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: ... = None  # as today
    counts_in_cmv: bool | None = None  # None: every group (L2)


class GroupCmvRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    counts_in_cmv: StrictBool


class GroupOut(BaseModel):
    ...  # fields of today
    counts_in_cmv: bool  # decision 179
```

## 6. Especificação técnica

### 6.1. Model

```python
class InventoryGroup(...):
    ...
    # Decision 179 of the CMV groups agreement; starts marked (L1, Revision 1)
    counts_in_cmv: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
```

### 6.2. `services/groups.py`

```python
async def set_counts_in_cmv(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, payload: GroupCmvRequest
) -> GroupOut:
    """The admin marks or unmarks the group, the system one included (D2). The same value changes
    nothing and writes no audit. Open counts and closed cycles are not touched (L5)."""
    group = await _get(session, ctx, group_id, for_update=True)
    if group.counts_in_cmv != payload.counts_in_cmv:
        before = group.counts_in_cmv
        group.counts_in_cmv = payload.counts_in_cmv
        await audit_group(
            session, ctx, group, AuditAction.UPDATE,
            audit.diff({"counts_in_cmv": before}, {"counts_in_cmv": payload.counts_in_cmv}),
        )  # fmt: skip
        await session.commit()
        await session.refresh(group, ["updated_at"])
        _log("inventory_group_cmv_changed", ctx, group_id=str(group.id), counts_in_cmv=payload.counts_in_cmv)
    (out,) = await _outs(session, ctx, [group])
    return out
```

- `_to_out` inclui `counts_in_cmv`.
- `list_groups` repassa `query.counts_in_cmv` ao repositório.
- `audit.diff` (`services/audit.py:19`) dá `{"counts_in_cmv": {"from": before, "to": after}}`, o formato das outras auditorias.

### 6.3. `database/repository.py`

- `list_groups(..., counts_in_cmv: bool | None)`: `where(InventoryGroup.counts_in_cmv.is_(counts_in_cmv))` quando vier. Ordem igual.
- `list_countable_item_ids(session, *, company_id, limit, cmv_only: bool = False)`: com `cmv_only`, `join(InventoryGroup, InventoryGroup.id == InventoryItem.group_id)` e `InventoryGroup.counts_in_cmv.is_(True)`, sempre com `InventoryGroup.company_id == company_id`. Mesma ordem e mesmo corte.
- `has_cmv_group(session, *, company_id) -> bool`: existe grupo da empresa com a opção marcada.

### 6.4. `services/count_reads.py` e `public.py`

```python
async def list_cmv_countable_item_ids(session: AsyncSession, ctx: TenantContext, *, limit: int) -> list[uuid.UUID]:
    """What a complete count holds since the CMV groups agreement (decisions 150 and 180): the active
    items and the inactive ones with a balance, of the groups that count in the CMV, by category name
    then item name."""


async def has_cmv_group(session: AsyncSession, ctx: TenantContext) -> bool:
    """Whether some group of the company counts in the CMV (L3: a complete count needs one)."""
```

`list_countable_item_ids` continua no `public.py` sem mudança de comportamento (outros usos: nenhum fora da contagem hoje; a Stock-Count 37 e 36 deixam de usá-la).

### 6.5. Grupo de sistema

O grupo Produção aceita só a rota nova; renomear e excluir seguem recusados (`GROUP_SYSTEM_LOCKED`). Desmarcar o Produção tira os insumos produzidos do CMV, a escolha é do admin (D2).

### 6.6. Migração (`inventory: add group cmv flag`)

- `upgrade()`: `add_column("inventory_groups", counts_in_cmv BOOLEAN NOT NULL server_default true)`. Todos os grupos de hoje ficam marcados (L1 corrigida).
- `downgrade()`: `drop_column`. A auditoria das mudanças da opção fica no log (somente inserção), sem efeito.
- Head atual: `ca51f522588d` (conferido com `uv run alembic heads`). Se outra migração entrar antes, encadear no head do momento.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota própria `PATCH /groups/{group_id}/cmv`, e não um campo no `PATCH` de renomear | O `PATCH` de hoje exige `name` e recusa o grupo de sistema; a opção vale para todos |
| D2 | O grupo de sistema Produção aceita mudar a opção | A Revisão 1 (R1) inclui o Produção; renomear e excluir continuam travados. Confirmada pelo usuário em 2026-12-13 (Q2) |
| D3 | `POST /groups` não recebe a opção: o grupo nasce marcado | Coerente com a L1 corrigida; desmarcar é um passo explícito e auditado |
| D4 | A mudança da opção grava auditoria `UPDATE` do grupo, só com `counts_in_cmv` | O log do inventory registra toda escrita de grupo (Inventory 46) |
| D5 | As leituras públicas novas ficam no `count_reads`, ao lado de `list_countable_item_ids` | Mesmo contrato, mesma ordem; a contagem não consulta tabelas do inventory |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Inventory 46](./SPEC-46-ITEM-GROUPS-INVENTORY.md): revisão — `counts_in_cmv` no `GroupOut`, filtro e rota `/cmv`.
- [ADR-003 do inventory](../../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) §2.6: nota de que a opção "Entra no CMV" entrou por esta spec.
- `docs/inventory/SUMMARY.md` e `CHANGELOG.md`.

## 9. Critérios de aceite

- [ ] Grupos existentes e novos (inclusive o Produção criado pelo sistema) com `counts_in_cmv=true` (casos 01, 02 e 15).
- [ ] Admin marca e desmarca qualquer grupo, inclusive o Produção, com auditoria; outros papéis recebem `403` (casos 03 a 09).
- [ ] Lista filtra pela opção (casos 10 e 11).
- [ ] `list_cmv_countable_item_ids` e `has_cmv_group` seguem a opção, o saldo e a empresa (casos 12 a 14).
- [ ] Migração sobe e desce (casos 15 e 16); `uv run alembic check` sem operações pendentes.
- [ ] Suíte completa do backend verde (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

### `test_item_groups_cmv.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `POST /groups` | `201`, `counts_in_cmv=true` |
| 02 | Criar insumo produzido (cria o grupo Produção) | Grupo Produção com `counts_in_cmv=true` |
| 03 | `PATCH /groups/{id}/cmv` com `false` | `200`, `false` no corpo e no `GET` do detalhe; auditoria `update` com `{"counts_in_cmv": {"from": true, "to": false}}` |
| 04 | Mesmo valor de novo | `200`, sem nova linha de auditoria, `updated_at` igual |
| 05 | No grupo Produção | `200` (D2); `PATCH /groups/{id}` (renomear) continua `409 GROUP_SYSTEM_LOCKED` |
| 06 | Estoquista e cozinheiro | `403 FORBIDDEN_ROLE` |
| 07 | Grupo de outra empresa | `404 GROUP_NOT_FOUND` |
| 08 | Corpo `{}`, `null`, `"sim"`, `1` ou campo extra | `422 VALIDATION_ERROR` |
| 09 | Renomear o grupo | A opção não muda |
| 10 | `GET /groups?counts_in_cmv=false` e `=true` | Só os grupos pedidos; `total` certo |
| 11 | `GET /groups` sem o filtro | Todos, com `counts_in_cmv` em cada um |
| 12 | `list_cmv_countable_item_ids`: insumo ativo de grupo marcado, ativo de grupo desmarcado, inativo com saldo e inativo sem saldo de grupo marcado | Só o primeiro e o terceiro, na ordem de categoria e nome |
| 13 | `has_cmv_group` com todos desmarcados e com um marcado | `false`; `true` |
| 14 | Isolamento: grupo marcado e insumos da empresa B | Fora das leituras da empresa A |

### `test_item_groups_cmv_migration.py` (Postgres local, `skipif TEST_DB != "local"`)

| # | Caso | Esperado |
|---|------|----------|
| 15 | Banco na revisão anterior com grupos (inclusive o de sistema); `upgrade` | Coluna criada, `true` em todos |
| 16 | `downgrade` | Coluna removida; grupos e insumos intactos |
