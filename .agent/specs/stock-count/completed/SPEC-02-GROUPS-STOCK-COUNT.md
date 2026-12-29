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

**Dentro:** rotas, schemas, serviço, repositório e erros dos grupos; registro do router no `main.py`; testes.

**Fora:** apagar grupo (só se inativa: o histórico das execuções aponta para ele); usar o grupo numa rotina (Stock-Count 03) ou execução (Stock-Count 04); tela (Stock-Count 08); trilha de auditoria própria do grupo (decisão 33 cobre só execuções; `created_by` e `updated_at` bastam).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/routers/groups.py` | criar | Rotas (§4, §6.1) |
| `backend/src/modules/stock_count/schemas/groups.py` | criar | Requests, query e `*Out` (§5) |
| `backend/src/modules/stock_count/services/groups.py` | criar | Casos de uso (§6.2) |
| `backend/src/modules/stock_count/database/repository.py` | alterar | Consultas e escritas de grupos (§6.3) |
| `backend/src/modules/stock_count/errors.py` | alterar | Fábricas `group_*` (§6.4) |
| `backend/src/modules/stock_count/constants.py` | alterar | Nada novo: usa `NAME_MAX_LENGTH`, `TEXT_MAX_LENGTH`, `GROUP_ITEMS_MAX`, `GROUPS_PER_COMPANY_MAX` |
| `backend/src/main.py` | alterar | `include_router(stock_count_groups_router)` |
| `backend/src/modules/stock_count/README.md` | alterar | Linhas de `routers/`, `schemas/` e `services/` se o resumo mudar |
| `backend/tests/modules/stock_count/test_groups_api.py` | criar | Casos 01 a 36 |

Contratos reaproveitados (Inventory 27): `search_item_ids(session, ctx, search)` (nome sem acento, até 500 ids), `list_active_item_ids(session, ctx, category_ids=[id], limit=2000)`, `get_stock_items` (`StockItemInfo` com nome, tipo, unidade, `is_active`, categoria e `sku`; ids de outra empresa ficam de fora), `normalize_name` e `clean_name`; o módulo não consulta tabelas do `inventory`. Nome duplicado vira erro de campo pelo nome da constraint `uq_stock_count_groups_company_name`. Rotas estáticas antes das com `/{id}` (`api-contract` §1.4).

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

**Erros:**

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `GROUP_NOT_FOUND` | `404` | Id inexistente ou de outra empresa | "Grupo não encontrado." |
| `GROUP_NAME_TAKEN` | `409` | Nome normalizado já usado na empresa (`field: name`) | "Já existe um grupo com este nome. Escolha outro nome." |
| `GROUP_LIMIT_REACHED` | `422` | A empresa já tem 200 grupos | "Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente." |
| `GROUP_ITEM_DUPLICATED` | `422` | Insumo repetido em `item_ids` (`field: item_ids`) | "Há insumos repetidos no grupo." |
| `GROUP_ITEM_NOT_FOUND` | `422` | Insumo inexistente ou de outra empresa (`field: item_ids`) | "Algum insumo escolhido não existe mais." |
| `GROUP_ITEM_INACTIVE` | `422` | Algum insumo de `item_ids` inativo, novo ou já ligado (`field: item_ids`) | "Insumo inativo: remova {nome} para salvar." |
| `VALIDATION_ERROR` | `422` | Corpo ou query fora do schema (lista vazia, nome curto, mais de 500 insumos) | (do `core`) |

## 5. Schemas (`schemas/groups.py`, `extra="forbid"`)

- `ListGroupsQuery(PaginationParams)`: `search` (`SearchText`, máx. 120: nome sem acento, descrição ou nome de insumo), `category_id` (grupos com ao menos um insumo **ativo** da categoria), `status` (`active`·`inactive`·`all`, padrão `all`).
- `CreateGroupRequest`: `name` (strip, 2 a `NAME_MAX_LENGTH`), `description` (strip, até `TEXT_MAX_LENGTH`, opcional), `item_ids` (1 a `GROUP_ITEMS_MAX`; a ordem é a do grupo).
- `UpdateGroupRequest` (`PATCH`, só o que muda): `name`, `description` (`""` limpa), `item_ids` (1 a 500).
- `GroupStatusRequest`: `is_active: bool`.

| Saída | Campos |
|-------|--------|
| `RoutineRefOut` | `id`, `name` |
| `GroupListOut` | `id`, `name`, `description`, `is_active`, `item_count` (vínculos de qualquer situação), `routines` (`list[RoutineRefOut]`, qualquer situação, por nome, **até 3**), `routine_count` (todas), `last_changed_by_name`, `created_at`, `updated_at` |
| `GroupItemOut` | `item_id`, `position`, `name`, `sku`, `category`, `kind` (`raw`·`semi_prepared`), `unit`, `is_active` |
| `GroupOut` | `GroupListOut` (com `routines` **completa**) + `active_item_count` e `items: list[GroupItemOut]` |
| `GroupOptionOut` | `id`, `name`, `description`, `item_count` |

Sem `company_id` e sem `created_by`. Texto em branco vira `None` por validator.

## 6. Especificação técnica

### 6.1. `routers/groups.py`

`APIRouter(prefix="/api/v1/stock-count/groups", tags=["stock-count"], dependencies=[member_dependency])`; `GET /options` antes de `GET /{group_id}`; as quatro rotas de escrita recebem `ctx: AdminContext`; `POST` com `201`.

### 6.2. `services/groups.py`

- `list_groups`: filtros e ordem no SQL; `status=all` ordena ativos primeiro; sempre `normalized_name`, `id`. A busca casa nome normalizado, descrição (`ILIKE`, com acento, D7) e grupos que contêm os ids de `search_item_ids`; `category_id` filtra pelos grupos com algum id de `list_active_item_ids`. `routines` das linhas em consulta em lote.
- `list_options`: grupos ativos (até 200), por nome, com `item_count` e `description`.
- `get_group`: grupo + vínculos em ordem; `get_stock_items` para os dados atuais. Vínculo cujo insumo não volta é omitido e registrado em log de aviso.
- `create_group`: confere o teto de 200; `clean_name`/`normalize_name`; `_check_items`; grava `last_changed_by_name = ctx.name`; insere grupo e vínculos (`position` 0..n-1); `commit`; log `stock_count_group_created`.
- `update_group`: trava o grupo (`FOR UPDATE`); aplica só os campos enviados; se `item_ids` veio, `_check_items` valida **todos** os ids (inclusive os já ligados e inativados depois, D4), apaga os vínculos que saíram, regrava `position` na ordem recebida; qualquer mudança regrava `last_changed_by_name`. `PATCH` sem `item_ids` não valida os insumos.
- `set_status`: trava o grupo; idempotente (mesmo valor: `200` sem tocar `last_changed_by_name`); ao mudar, grava o nome de quem mudou.
- `_check_items`: `GROUP_ITEM_DUPLICATED` se `len(set(ids)) != len(ids)`; `get_stock_items`; `GROUP_ITEM_NOT_FOUND` para ausentes; `GROUP_ITEM_INACTIVE` para qualquer inativo (o primeiro pela ordem recebida na mensagem).
- `IntegrityError` com `uq_stock_count_groups_company_name` vira `GROUP_NAME_TAKEN` depois de `rollback`.

### 6.3. `database/repository.py`

`list_groups(session, *, company_id, search, search_item_ids, category_item_ids, status, offset, limit)` (`item_count` por `LEFT JOIN` agregado); `routines_of_groups(group_ids)`; `count_groups`; `get_group(..., for_update=False)`; `add_group`; `get_group_item_links`; `replace_group_items`; `list_group_options`. Toda função filtra por `company_id`; nenhuma faz `commit`.

### 6.4. `errors.py`

`group_not_found()` (`NotFoundError`), `group_name_taken()` (`ConflictError`, `field="name"`), `group_limit_reached()`, `group_item_duplicated()`, `group_item_not_found()`, `group_item_inactive(name)` (os três em `_unprocessable`, `field="item_ids"`).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Nome único por empresa em **todos** os grupos, ativos ou não | Reativar não gera duplicata (RF-02) |
| D2 | `item_count` das listas conta todos os vínculos; o detalhe traz `active_item_count` | Contar ativos exigiria ler o estoque por grupo da página |
| D3 | `PATCH` de `item_ids` troca o conjunto inteiro, na ordem recebida | A tela reordena e adiciona em lote; `PATCH` e não `PUT` (`api-contract` §2) |
| D4 | **(revisada)** Com `item_ids`, qualquer insumo inativo é recusado | A tela 5 exige remover o inativo; `PATCH` só de nome ou descrição não é afetado |
| D5 | Limite de 500 insumos por grupo e 200 por empresa | `GROUP_ITEMS_MAX` e `GROUPS_PER_COMPANY_MAX`; as opções não paginam (`api-contract` §4.7) |
| D6 | `PATCH /status` idempotente e sem bloqueio por rotina que use o grupo | Inativar com rotina ativa é permitido (decisão 16); a rotina avisa e a execução ignora grupo inativo |
| D7 | A busca por descrição não ignora acento | Não há coluna normalizada para ela; nome e insumo ignoram acento |
| D8 | Filtro de categoria considera só insumos **ativos** | Usa `list_active_item_ids`; grupo cujos insumos da categoria estão inativos não aparece |

## 8. Ajustes em outras specs e regras

- O acordo §4 listava `PUT` nas medições; `api-contract.md` §2 proíbe `PUT` fora do PIN: as specs usam `PATCH` (ver Stock-Count 05). Nenhum teste existente quebra; sem alteração em regras ou outros módulos além do `main.py`.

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
