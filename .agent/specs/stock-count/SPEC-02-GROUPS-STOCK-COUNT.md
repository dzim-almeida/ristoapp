# Stock-Count 02 — Grupos de insumos: cadastro, ordem, inativação e opções

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 01](./SPEC-01-FOUNDATION-STOCK-COUNT.md), [Inventory 27](../inventory/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) (`sku` no `StockItemInfo`) |
| Bloqueia     | Stock-Count 03, Stock-Count 04 |
| Referência   | [Acordo](../../docs/stock-count/ACORDO.md) decisões 13, 15, 16, 18 e 33 (a trilha de eventos é da execução, não do grupo); proposta v2 RF-02 |

---

## 1. Objetivo

Dar ao admin o cadastro de **grupos**: lista operacional ordenada e reutilizável de insumos, que não é categoria nem local físico. O estoquista só lê. Cinco rotas em `/api/v1/stock-count/groups`: lista, opções, detalhe, criar/editar e ativar/inativar.

## 2. Escopo

**Dentro do escopo**
- Rotas, schemas, serviço, repositório e erros dos grupos; registro do router no `main.py`; testes.

**Fora do escopo**
- Apagar grupo (grupo se inativa, nunca se apaga: o histórico das execuções aponta para ele); usar o grupo numa rotina (Stock-Count 03) ou numa execução (Stock-Count 04); tela (Stock-Count 08); trilha de auditoria própria do grupo (a decisão 33 cobre só execuções; `created_by` e `updated_at` bastam).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/groups.py` | criar | Rotas (§4, §6.1) |
| `backend/src/modules/stock_count/schemas/groups.py` | criar | Requests, query e `*Out` (§5) |
| `backend/src/modules/stock_count/services/groups.py` | criar | Casos de uso (§6.2) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Consultas e escritas de grupos (§6.3) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas `group_*` (§6.4) |
| `backend/src/modules/stock_count/constants.py` | alterar | Nada novo: usa `NAME_MAX_LENGTH`, `TEXT_MAX_LENGTH`, `GROUP_ITEMS_MAX` e `GROUPS_PER_COMPANY_MAX` da Stock-Count 01 |
| `backend/src/main.py` | alterar | `include_router(stock_count_groups_router)` |
| `backend/src/modules/stock_count/README.md` | alterar | Linhas de `routers/`, `schemas/` e `services/` se o resumo mudar |
| `backend/tests/modules/stock_count/test_groups_api.py` | criar | Casos 01 a 30 |

Conferido no código (2026-11-24):
- `normalize_name` e `clean_name` saem de `inventory.public` (`public.py:14`); `get_stock_items` devolve `StockItemInfo` com nome, tipo, unidade, `is_active`, categoria e (com a Inventory 27) `sku`; ids de outra empresa ficam de fora (`stock_items.py:41-65`).
- Padrão de rota: um router por recurso, `APIRouter(prefix=..., tags=[...], dependencies=[...])`, rotas estáticas antes das com `/{id}` (`api-contract.md` §1.4), `SuccessResponse`/`PaginatedResponse.build` em `core/schemas.py`, query herdando `PaginationParams` (`core/schemas.py:32-38`).
- Nome duplicado vira erro de campo pelo nome da constraint (padrão do `inventory`: `categories.constraint_name`, `inventory/services/categories.py`); o `stock_count` usa `uq_stock_count_groups_company_name`.
- O `inventory` recusa texto vazio e normaliza espaços com `clean_name`; o grupo faz o mesmo.

## 4. Contrato da API

Prefixo `/api/v1/stock-count/groups`, `Cache-Control: no-store`. Leitura: admin e estoquista. Escrita: só admin (`AdminContext`). Cozinheiro: `403 FORBIDDEN_ROLE`.

| Método e rota | Quem | Sucesso | Corpo |
|---------------|------|---------|-------|
| `GET /groups` | admin, estoquista | `200` | `PaginatedResponse[GroupListOut]` |
| `GET /groups/options` | admin, estoquista | `200` | `SuccessResponse[list[GroupOptionOut]]` (só ativos, até 200) |
| `GET /groups/{group_id}` | admin, estoquista | `200` | `SuccessResponse[GroupOut]` |
| `POST /groups` | admin | `201` | `SuccessResponse[GroupOut]` |
| `PATCH /groups/{group_id}` | admin | `200` | `SuccessResponse[GroupOut]` |
| `PATCH /groups/{group_id}/status` | admin | `200` | `SuccessResponse[GroupOut]` |

**Erros** (código estável; mensagem em PT-BR):

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `GROUP_NOT_FOUND` | `404` | Id inexistente ou de outra empresa | "Grupo não encontrado." |
| `GROUP_NAME_TAKEN` | `409` | Nome normalizado já usado na empresa (`field: name`) | "Já existe um grupo com este nome." |
| `GROUP_LIMIT_REACHED` | `422` | A empresa já tem 200 grupos | "Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente." |
| `GROUP_ITEM_DUPLICATED` | `422` | Mesmo insumo duas vezes em `item_ids` (`field: item_ids`) | "Há insumos repetidos no grupo." |
| `GROUP_ITEM_NOT_FOUND` | `422` | Insumo inexistente ou de outra empresa (`field: item_ids`) | "Algum insumo escolhido não existe mais." |
| `GROUP_ITEM_INACTIVE` | `422` | Insumo **novo** no grupo está inativo (`field: item_ids`) | "Não é possível incluir insumo inativo: {nome}." |
| `VALIDATION_ERROR` | `422` | Corpo ou query fora do schema (lista vazia, nome curto, mais de 500 insumos) | (do `core`) |

## 5. Schemas (`schemas/groups.py`, `extra="forbid"`)

```python
class ListGroupsQuery(PaginationParams):
    search: SearchText | None = None            # name (no accents) or code ("GR-003", "3"), max 120
    status: Literal["active", "inactive", "all"] = "active"

class CreateGroupRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=NAME_MAX_LENGTH)]
    description: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] = None
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=GROUP_ITEMS_MAX)]  # the order is the group's order

class UpdateGroupRequest(BaseModel):            # PATCH: only what changes
    name: ... | None = None
    description: ... | None = None               # "" clears it
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=GROUP_ITEMS_MAX)] | None = None

class GroupStatusRequest(BaseModel):
    is_active: bool
```

Saídas (`*Out`):

| Schema | Campos |
|--------|--------|
| `GroupListOut` | `id`, `code` ("GR-003"), `name`, `description`, `is_active`, `item_count` (insumos ligados, de qualquer situação), `created_at`, `updated_at` |
| `GroupItemOut` | `item_id`, `position`, `name`, `sku`, `category`, `kind` (`raw`·`semi_prepared`), `unit`, `is_active` |
| `GroupOut` | `GroupListOut` + `active_item_count` e `items: list[GroupItemOut]` |
| `GroupOptionOut` | `id`, `code`, `name`, `item_count` |

Sem `company_id`, sem `created_by`. Texto em branco vira `None` por validator, como as queries do `inventory`.

## 6. Especificação técnica

### 6.1. `routers/groups.py`

`APIRouter(prefix="/api/v1/stock-count/groups", tags=["stock-count"], dependencies=[member_dependency])`; `GET /options` antes de `GET /{group_id}`; as quatro rotas de escrita recebem `ctx: AdminContext`, abrem a transação (`get_db`), chamam o serviço e embrulham em `SuccessResponse`. `POST` com `status_code=201`.

### 6.2. `services/groups.py`

- `list_groups(session, ctx, query)`: filtros e ordem no SQL do repositório; `status=all` ordena ativos primeiro; sempre `normalized_name`, `id` no fim. Devolve `(itens, total)`.
- `list_options(session, ctx)`: grupos ativos da empresa (até 200), por nome, com `item_count`.
- `get_group(session, ctx, group_id)`: grupo + vínculos em ordem; `get_stock_items` para os dados atuais dos insumos. Um vínculo cujo insumo não volta de `get_stock_items` (não deveria acontecer: `RESTRICT`) é omitido e registrado em log de aviso.
- `create_group`: confere o teto de 200 grupos; `clean_name`/`normalize_name`; `_check_items(session, ctx, item_ids, already=set())`; `next_code_number(kind="group")`; insere grupo e vínculos (`position` 0..n-1); `commit`; log `stock_count_group_created` com ids.
- `update_group`: trava o grupo (`SELECT ... FOR UPDATE`); aplica só os campos enviados; se `item_ids` veio, `_check_items` valida **só os ids que ainda não estavam no grupo** (um insumo já ligado que foi inativado depois pode ficar), apaga os vínculos que saíram, regrava `position` 0..n-1 na ordem recebida; `commit`.
- `set_status`: trava o grupo; idempotente (mesmo valor devolve `200` sem erro); `commit`.
- `_check_items`: `GROUP_ITEM_DUPLICATED` se `len(set(ids)) != len(ids)`; `get_stock_items`; `GROUP_ITEM_NOT_FOUND` para ids ausentes; `GROUP_ITEM_INACTIVE` para os **novos** inativos (primeiro da lista na mensagem).
- Nome duplicado: o `IntegrityError` com a constraint `uq_stock_count_groups_company_name` vira `GROUP_NAME_TAKEN` (`field: name`), depois de `rollback`.

### 6.3. `database/repository.py`

`list_groups(session, *, company_id, search, status, offset, limit)` com `item_count` por `LEFT JOIN` agregado em `stock_count_group_items`; `count_groups`; `get_group(..., for_update=False)`; `add_group`; `get_group_item_links`; `replace_group_items`; `list_group_options`. Toda função filtra por `company_id` e nenhuma faz `commit`.

### 6.4. `errors.py`

Fábricas: `group_not_found()` (`NotFoundError`), `group_name_taken()` (`ConflictError`, `field="name"`), `group_limit_reached()`, `group_item_duplicated()`, `group_item_not_found()`, `group_item_inactive(name)` (os três em `_unprocessable`, `field="item_ids"`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Nome único por empresa em **todos** os grupos, ativos ou não | Reativar não pode gerar duplicata; o acordo (RF-02) fala em nome normalizado único por empresa |
| D2 | `item_count` das listas conta todos os vínculos; o detalhe traz `active_item_count` | Contar ativos exigiria ler o estoque para cada grupo da página; o módulo não consulta tabelas de outro módulo |
| D3 | PATCH de `item_ids` troca o conjunto inteiro, na ordem recebida | A tela reordena e adiciona em lote; um corpo só evita rotas de mover item. `PATCH` e não `PUT` por causa do `api-contract` §2 (revisão do acordo §4) |
| D4 | Insumo já ligado e depois inativado pode permanecer; só os novos são validados | "Sem adicionar inativos" é regra de entrada (RF-02); remover à força quebraria o grupo de quem não mexeu nele |
| D5 | Limite de 500 insumos por grupo e 200 por empresa | `GROUP_ITEMS_MAX` e `GROUPS_PER_COMPANY_MAX` da Stock-Count 01; as opções são uma lista sem paginação e precisam de teto (`api-contract` §4.7) |
| D6 | `PATCH /status` idempotente e sem bloqueio por rotina que use o grupo | Inativar com rotina ativa é permitido (decisão 16); a rotina avisa e a execução ignora grupo inativo (Stock-Count 03 e 04) |

## 8. Ajustes em outras specs e regras

- **Revisão do acordo §4:** o acordo listava `PUT` nas medições; a regra `api-contract.md` §2 proíbe `PUT` fora do PIN. As specs usam `PATCH`; o acordo recebe a nota de revisão ao fim desta rodada (ver Stock-Count 05).
- **Testes existentes:** nenhum quebra.
- Sem alteração em regras ou em outros módulos além do `main.py`.

## 9. Critérios de aceite

- [ ] Admin cria, edita, reordena, inativa e reativa grupos; estoquista lê; cozinheiro recebe `403`.
- [ ] Nome normalizado único por empresa; código `GR-NNN` sequencial por empresa.
- [ ] Grupo exige ao menos um insumo ativo na entrada; insumos repetidos, inexistentes e inativos novos são recusados com o código certo.
- [ ] A ordem dos insumos é a recebida e persiste.
- [ ] Nenhum dado de outra empresa aparece ou é aceito.
- [ ] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_groups_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin cria grupo com 3 insumos | `201`, código `GR-001`, `items` na ordem enviada, `item_count` 3 |
| 02 | Segundo grupo da mesma empresa; primeiro de outra empresa | `GR-002`; `GR-001` na outra |
| 03 | Nome igual ao existente, só com caixa e acento diferentes | `409 GROUP_NAME_TAKEN`, `field: name` |
| 04 | Mesmo nome em outra empresa | `201` |
| 05 | Nome de grupo inativo reaproveitado | `409 GROUP_NAME_TAKEN` |
| 06 | `item_ids` vazio ou com 501 ids | `422 VALIDATION_ERROR` |
| 07 | Insumo repetido em `item_ids` | `422 GROUP_ITEM_DUPLICATED` |
| 08 | Insumo inexistente; insumo de outra empresa | `422 GROUP_ITEM_NOT_FOUND` (igual nos dois) |
| 09 | Insumo inativo na criação | `422 GROUP_ITEM_INACTIVE` com o nome |
| 10 | Quando a empresa já tem 200 grupos | `422 GROUP_LIMIT_REACHED` |
| 11 | Estoquista cria; cozinheiro lista | `403 FORBIDDEN_ROLE` nos dois; estoquista lista com `200` |
| 12 | PATCH só do nome | `200`; itens e ordem intactos |
| 13 | PATCH `item_ids` reordenado e com um insumo a menos | Posições 0..n-1 na nova ordem; vínculo removido; o insumo continua no estoque |
| 14 | PATCH com insumo que já estava no grupo e foi inativado depois | `200`, permanece; um **novo** inativo é recusado |
| 15 | PATCH `description: ""` | Descrição vira `null` |
| 16 | PATCH de grupo de outra empresa | `404 GROUP_NOT_FOUND` |
| 17 | `PATCH /status` inativa; repete; reativa | `200` nas três; idempotente |
| 18 | `GET /groups` padrão | Só ativos, por nome, com `meta` |
| 19 | `status=all` | Ativos primeiro, depois inativos |
| 20 | `search=piz` (sem acento); `search=GR-002`; `search=2` | Acha por nome e por código |
| 21 | `page_size=1` | `meta.total_pages` correto |
| 22 | `GET /groups/{id}` | `active_item_count` desconta insumo inativado depois; `sku` e categoria presentes |
| 23 | `GET /groups/options` com 3 ativos e 1 inativo | Três opções, por nome, sem o inativo |
| 24 | Duas criações simultâneas do mesmo nome (duas sessões) | Uma `201`, a outra `409 GROUP_NAME_TAKEN` |
| 25 | Duas criações simultâneas de nomes diferentes | Códigos distintos e sequenciais |
| 26 | Falha ao gravar o último vínculo (insumo apagado entre a validação e o insert, simulada com `begin_nested`) | Nenhum grupo criado, contador não avança |
| 27 | Resposta sem `company_id` e sem `created_by` | Campos ausentes |
| 28 | Cabeçalho `Cache-Control` das respostas e de um `404` | `no-store` |
| 29 | Rota estática `/options` não é lida como `group_id` | `200` |
| 30 | Isolamento: empresa B não vê, edita nem inativa grupos da A | `404` em tudo |
