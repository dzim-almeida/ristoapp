# Stock-Count 02 — Grupos de insumos: cadastro, ordem, inativação e opções

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-25) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 01](SPEC-01-FOUNDATION-STOCK-COUNT.md), [Inventory 27](../../inventory/completed/SPEC-27-STOCK-COUNT-READS-INVENTORY.md) (`sku` no `StockItemInfo`) |
| Bloqueia     | Stock-Count 03, Stock-Count 04 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 13, 15, 16, 18 e 33 (a trilha de eventos é da execução, não do grupo); proposta v2 RF-02 |

> **Revisão 1 (2026-11-25) — sessão de Figma:** (1) **Sem código de grupo** (acordo, decisão 18 revisada): saem o `code` das respostas, a busca por código e o contador `GR-NNN`. (2) **Lista com o que a tela 3 mostra:** filtro `category_id`, busca por nome, descrição **ou insumo**, `status` padrão `all` (a tela abre com ativos e inativos), `routines` (as rotinas ligadas, até 3 na lista) e `routine_count`, e `last_changed_by_name` ("Última alteração por Marcos Silva"). (3) **Insumo inativo bloqueia salvar** (tela 5: "Insumo inativo: remova para salvar"): sempre que `item_ids` vem, qualquer insumo inativo, novo ou já ligado, é recusado com `GROUP_ITEM_INACTIVE`; a decisão D4 original (manter o já ligado) deixa de valer. (4) A mensagem de `GROUP_NAME_TAKEN` passa ao texto da tela. O §1, o §4 a §6, o §7 (D2 e D4), o §9 e os casos 01, 02, 14, 18, 19, 20 e 22 valem com essas mudanças; os casos 31 a 36 são novos.

> **Revisão 2 (2026-11-25) — implementação:** (1) **Casos 25 e 26 sem código:** com a Revisão 1 o grupo não tem código nem contador; o caso 25 passa a conferir que as duas criações simultâneas de nomes diferentes dão `201`, e o caso 26 que, quando o insumo some entre a validação e o insert, nenhum grupo é criado. Nesse caso a violação da chave estrangeira `fk_stock_count_group_items_item_id_inventory_items` vira `422 GROUP_ITEM_NOT_FOUND` (a mesma resposta da validação), não `500`. (2) **`null` explícito no `PATCH`:** `name: null` e `item_ids: null` respondem `422 VALIDATION_ERROR` (nome e lista não se apagam); `description: null` limpa como `""`. (3) Um `PATCH` com corpo vazio não muda nada, nem `last_changed_by_name`. (4) **Fora da lista:** `schemas/common.py` (tipo `SearchText` e `RefOut`, usados por todas as rotas do módulo); no `conftest.py` do módulo, `committed_item` (insumo gravado de verdade, para os testes de concorrência). (5) A busca por descrição usa `ILIKE` no texto digitado (D7); a por nome usa o nome normalizado; a por insumo, `search_item_ids` (até 500).

> **Revisão (2026-12-21) — Stock-Count 53:** as rotas de grupos de contagem (`/stock-count/groups`) saem da API (`404`); as tabelas e os models ficam, só como histórico das contagens antigas (decisão 185). Ver [Stock-Count 53](./SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md).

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
- Busca por insumo e filtro por categoria usam o contrato (Inventory 27): `search_item_ids(session, ctx, search)` (nome, sem acento, até 500 ids) e `list_active_item_ids(session, ctx, category_ids=[id], limit=2000)`; o módulo não consulta tabelas do `inventory`. As rotinas ligadas vêm de `stock_count_routine_groups` e `stock_count_routines`, tabelas do próprio módulo (Stock-Count 01).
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
| `GROUP_NAME_TAKEN` | `409` | Nome normalizado já usado na empresa (`field: name`) | "Já existe um grupo com este nome. Escolha outro nome." |
| `GROUP_LIMIT_REACHED` | `422` | A empresa já tem 200 grupos | "Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente." |
| `GROUP_ITEM_DUPLICATED` | `422` | Mesmo insumo duas vezes em `item_ids` (`field: item_ids`) | "Há insumos repetidos no grupo." |
| `GROUP_ITEM_NOT_FOUND` | `422` | Insumo inexistente ou de outra empresa (`field: item_ids`) | "Algum insumo escolhido não existe mais." |
| `GROUP_ITEM_INACTIVE` | `422` | Algum insumo de `item_ids` está inativo, novo ou já ligado (`field: item_ids`) | "Insumo inativo: remova {nome} para salvar." |
| `VALIDATION_ERROR` | `422` | Corpo ou query fora do schema (lista vazia, nome curto, mais de 500 insumos) | (do `core`) |

## 5. Schemas (`schemas/groups.py`, `extra="forbid"`)

```python
class ListGroupsQuery(PaginationParams):
    search: SearchText | None = None            # name (no accents), description or an item's name, max 120
    category_id: uuid.UUID | None = None        # groups with at least one ACTIVE item of this category
    status: Literal["active", "inactive", "all"] = "all"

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
| `RoutineRefOut` | `id`, `name` |
| `GroupListOut` | `id`, `name`, `description`, `is_active`, `item_count` (insumos ligados, de qualquer situação), `routines` (`list[RoutineRefOut]`: as rotinas, de qualquer situação, que usam o grupo, por nome, **até 3**), `routine_count` (todas), `last_changed_by_name`, `created_at`, `updated_at` |
| `GroupItemOut` | `item_id`, `position`, `name`, `sku`, `category`, `kind` (`raw`·`semi_prepared`), `unit`, `is_active` |
| `GroupOut` | `GroupListOut` (com `routines` **completa**) + `active_item_count` e `items: list[GroupItemOut]` |
| `GroupOptionOut` | `id`, `name`, `description`, `item_count` |

Sem `company_id`, sem `created_by`. Texto em branco vira `None` por validator, como as queries do `inventory`.

## 6. Especificação técnica

### 6.1. `routers/groups.py`

`APIRouter(prefix="/api/v1/stock-count/groups", tags=["stock-count"], dependencies=[member_dependency])`; `GET /options` antes de `GET /{group_id}`; as quatro rotas de escrita recebem `ctx: AdminContext`, abrem a transação (`get_db`), chamam o serviço e embrulham em `SuccessResponse`. `POST` com `status_code=201`.

### 6.2. `services/groups.py`

- `list_groups(session, ctx, query)`: filtros e ordem no SQL do repositório; `status=all` (padrão) ordena ativos primeiro; sempre `normalized_name`, `id` no fim. A busca casa o nome normalizado, a descrição (sem normalização: `ILIKE`, com acento, D7) e os grupos que contêm os ids de `search_item_ids`; `category_id` filtra pelos grupos que contêm algum dos ids de `list_active_item_ids`. As `routines` de cada linha vêm de uma consulta em lote para os ids da página. Devolve `(itens, total)`.
- `list_options(session, ctx)`: grupos ativos da empresa (até 200), por nome, com `item_count` e `description` (o seletor da rotina mostra as duas).
- `get_group(session, ctx, group_id)`: grupo + vínculos em ordem; `get_stock_items` para os dados atuais dos insumos. Um vínculo cujo insumo não volta de `get_stock_items` (não deveria acontecer: `RESTRICT`) é omitido e registrado em log de aviso.
- `create_group`: confere o teto de 200 grupos; `clean_name`/`normalize_name`; `_check_items(session, ctx, item_ids)`; grava `last_changed_by_name = ctx.name`; insere grupo e vínculos (`position` 0..n-1); `commit`; log `stock_count_group_created` com ids.
- `update_group`: trava o grupo (`SELECT ... FOR UPDATE`); aplica só os campos enviados; se `item_ids` veio, `_check_items` valida **todos** os ids (inclusive os que já estavam no grupo e foram inativados depois: a tela os mostra e exige remover, D4), apaga os vínculos que saíram, regrava `position` 0..n-1 na ordem recebida; qualquer mudança regrava `last_changed_by_name = ctx.name`; `commit`. Um `PATCH` que **não** envia `item_ids` (só nome ou descrição) não valida os insumos.
- `set_status`: trava o grupo; idempotente (mesmo valor devolve `200` sem erro e sem tocar `last_changed_by_name`); quando muda, grava o nome de quem mudou; `commit`.
- `_check_items`: `GROUP_ITEM_DUPLICATED` se `len(set(ids)) != len(ids)`; `get_stock_items`; `GROUP_ITEM_NOT_FOUND` para ids ausentes; `GROUP_ITEM_INACTIVE` para qualquer inativo (o primeiro da lista, pela ordem recebida, na mensagem).
- Nome duplicado: o `IntegrityError` com a constraint `uq_stock_count_groups_company_name` vira `GROUP_NAME_TAKEN` (`field: name`), depois de `rollback`.

### 6.3. `database/repository.py`

`list_groups(session, *, company_id, search, search_item_ids, category_item_ids, status, offset, limit)` com `item_count` por `LEFT JOIN` agregado em `stock_count_group_items`; `routines_of_groups(group_ids)` (nomes e total por grupo, em lote); `count_groups`; `get_group(..., for_update=False)`; `add_group`; `get_group_item_links`; `replace_group_items`; `list_group_options`. Toda função filtra por `company_id` e nenhuma faz `commit`.

### 6.4. `errors.py`

Fábricas: `group_not_found()` (`NotFoundError`), `group_name_taken()` (`ConflictError`, `field="name"`), `group_limit_reached()`, `group_item_duplicated()`, `group_item_not_found()`, `group_item_inactive(name)` (os três em `_unprocessable`, `field="item_ids"`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Nome único por empresa em **todos** os grupos, ativos ou não | Reativar não pode gerar duplicata; o acordo (RF-02) fala em nome normalizado único por empresa |
| D2 | `item_count` das listas conta todos os vínculos; o detalhe traz `active_item_count` | Contar ativos exigiria ler o estoque para cada grupo da página; o módulo não consulta tabelas de outro módulo |
| D3 | PATCH de `item_ids` troca o conjunto inteiro, na ordem recebida | A tela reordena e adiciona em lote; um corpo só evita rotas de mover item. `PATCH` e não `PUT` por causa do `api-contract` §2 (revisão do acordo §4) |
| D4 | **(revisada)** Quando `item_ids` vem, qualquer insumo inativo é recusado | A tela 5 mostra o insumo inativo e exige removê-lo para salvar; servidor e tela aplicam a mesma regra. Um `PATCH` só de nome ou descrição não é afetado |
| D5 | Limite de 500 insumos por grupo e 200 por empresa | `GROUP_ITEMS_MAX` e `GROUPS_PER_COMPANY_MAX` da Stock-Count 01; as opções são uma lista sem paginação e precisam de teto (`api-contract` §4.7) |
| D7 | A busca por descrição não ignora acento | A descrição não tem coluna normalizada; criar uma só para isso não compensa. Nome e insumo ignoram acento |
| D8 | Filtro de categoria considera só insumos **ativos** da categoria | Usa `list_active_item_ids` (Inventory 27); um grupo cujos insumos da categoria estão todos inativos não aparece |
| D6 | `PATCH /status` idempotente e sem bloqueio por rotina que use o grupo | Inativar com rotina ativa é permitido (decisão 16); a rotina avisa e a execução ignora grupo inativo (Stock-Count 03 e 04) |

## 8. Ajustes em outras specs e regras

- **Revisão do acordo §4:** o acordo listava `PUT` nas medições; a regra `api-contract.md` §2 proíbe `PUT` fora do PIN. As specs usam `PATCH`; o acordo recebe a nota de revisão ao fim desta rodada (ver Stock-Count 05).
- **Testes existentes:** nenhum quebra.
- Sem alteração em regras ou em outros módulos além do `main.py`.

## 9. Critérios de aceite

- [x] Admin cria, edita, reordena, inativa e reativa grupos; estoquista lê; cozinheiro recebe `403`.
- [x] Nome normalizado único por empresa; o grupo não tem código.
- [x] Grupo exige ao menos um insumo ativo; insumos repetidos, inexistentes e inativos (novos ou já ligados) são recusados com o código certo.
- [x] A lista filtra por categoria, busca por nome, descrição e insumo, e mostra as rotinas ligadas e quem alterou por último.
- [x] A ordem dos insumos é a recebida e persiste.
- [x] Nenhum dado de outra empresa aparece ou é aceito.
- [x] Casos da §10 e suíte completa do backend verdes.

## 10. Casos de teste

**`test_groups_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Admin cria grupo com 3 insumos | `201`, sem campo `code`, `items` na ordem enviada, `item_count` 3, `last_changed_by_name` do admin |
| 02 | Segundo grupo da mesma empresa; primeiro de outra empresa | Ambos `201`; a resposta nunca traz código |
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
| 14 | PATCH `item_ids` que mantém um insumo inativado depois; a mesma lista sem ele; PATCH só do nome com o insumo inativo no grupo | `422 GROUP_ITEM_INACTIVE`; `200`; `200` |
| 15 | PATCH `description: ""` | Descrição vira `null` |
| 16 | PATCH de grupo de outra empresa | `404 GROUP_NOT_FOUND` |
| 17 | `PATCH /status` inativa; repete; reativa | `200` nas três; idempotente |
| 18 | `GET /groups` padrão (`status=all`) | Ativos primeiro, depois inativos, cada bloco por nome, com `meta` |
| 19 | `status=active`; `status=inactive` | Só os ativos; só os inativos |
| 20 | `search=piz` (sem acento); uma palavra da descrição; o nome de um insumo do grupo | Acha o grupo nos três |
| 21 | `page_size=1` | `meta.total_pages` correto |
| 22 | `GET /groups/{id}` | `active_item_count` desconta insumo inativado depois; `sku`, categoria e `is_active` de cada insumo; `routines` completa e `last_changed_by_name` |
| 23 | `GET /groups/options` com 3 ativos e 1 inativo | Três opções, por nome, sem o inativo |
| 24 | Duas criações simultâneas do mesmo nome (duas sessões) | Uma `201`, a outra `409 GROUP_NAME_TAKEN` |
| 25 | Duas criações simultâneas de nomes diferentes | Códigos distintos e sequenciais |
| 26 | Falha ao gravar o último vínculo (insumo apagado entre a validação e o insert, simulada com `begin_nested`) | Nenhum grupo criado, contador não avança |
| 27 | Resposta sem `company_id` e sem `created_by` | Campos ausentes |
| 28 | Cabeçalho `Cache-Control` das respostas e de um `404` | `no-store` |
| 29 | Rota estática `/options` não é lida como `group_id` | `200` |
| 30 | Isolamento: empresa B não vê, edita nem inativa grupos da A | `404` em tudo |
| 31 | `category_id` de uma categoria com insumo ativo em dois grupos; de uma categoria sem nenhum; de outra empresa | Só os dois grupos; lista vazia; lista vazia |
| 32 | Grupo em duas rotinas (uma pausada), grupo sem rotina e grupo em quatro rotinas | `routine_count` 2 com os nomes; `0` e `[]`; `routine_count` 4 com só 3 nomes na lista e os 4 no detalhe |
| 33 | Criar; `PATCH` do nome por outro admin; `PATCH /status` que muda; `PATCH /status` repetido | `last_changed_by_name` do criador; do outro admin; de quem inativou; sem mudança no repetido |
| 34 | `search` com 121 caracteres | `422 VALIDATION_ERROR` |
| 35 | Texto de `GROUP_NAME_TAKEN` e de `GROUP_ITEM_INACTIVE` | "Já existe um grupo com este nome. Escolha outro nome."; "Insumo inativo: remova {nome} para salvar." |
| 36 | `GET /groups/options` traz `description` e `item_count` e nenhum campo `code` | Campos certos |
