# Stock-Count 52 — "Nova Contagem" por grupo de insumo, com responsável em cada cartão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) (papel cozinheiro em cartão, reatribuição); **Inventory 65** (leitura dos insumos contáveis de grupos escolhidos, a escrever: pergunta P1) |
| Bloqueia     | Stock-Count 53 (arquivo de rotinas e saída das rotas de grupos de contagem) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **186**, **187**, **198**, **199**, D4 e D8; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.2; [acordo dos grupos CMV](../../../docs/stock-count/ACORDO-GRUPOS-CMV.md) 180 e L3. Sem frame |

> **Revisão 1 (2026-12-21) — implementação:** (1) **`test_occurrences_api.py` não foi apagado** (o `AGENT.md` §6.2 pede confirmação do usuário para apagar arquivo que não é da sessão): saíram só os casos das duas rotas removidas, e o arquivo guarda os casos de lista que não dependem delas (50 a 56) mais o caso 19 (`404` das duas rotas). Apagá-lo, ou fundi-lo em `test_executions_api.py`, fica com o usuário. (2) **Casos 15 e 16** (corretiva e tardia) estão em `test_item_group_cards_of_follow_up_counts_api.py`; os demais, em `test_open_by_item_group_api.py`. (3) **"Contagem sem cartão"** (caso 12 da 50, casos 05 e 23 da 51): `make_execution` não grava itens, então o helper novo `start_count_without_cards` (no `conftest.py`) abre a contagem pela API e apaga os cartões no banco. Os helpers `send_cards` e `submit_count` do `conftest.py` mandam os cartões antes da finalização, já que toda contagem agora tem cartões. (4) **Ordem dos cartões** é por nome do grupo de insumo (Stock-Count 38), não a ordem de `item_group_ids`. (5) **Caso 24 da Stock-Count 29** (grupos que deixam de fora um inativo com saldo) muda: o grupo de insumo traz o inativo com saldo (186), então a contagem do grupo que cobre tudo segue sendo fechamento. (6) O corte da validação é o `cut` da execução (a finalização, Stock-Count 51), e não o envio da rodada: os testes de baixa e estorno comparam com ele. (7) `card_responsible_required` fica definido e sem uso, como a §4.3 e o D2 pedem. (8) `test_cmv_closing_api.py` não precisou mudar.

---

## 1. Objetivo

1. **Abrir contagem só por "Nova Contagem"** (187), em três escopos (186, D4):
   - `all`, a contagem **completa**: os insumos dos grupos que contam no CMV (180), como hoje;
   - `item_groups` (novo), a parcial por **grupo de insumo**: todos os insumos contáveis dos grupos escolhidos, inclusive os que não contam no CMV;
   - `items`, a parcial por **insumos escolhidos** ("insumos únicos", D4).
   Saem do corpo os escopos `categories` e `groups` (grupos de contagem).
2. **Todo cartão nasce com responsável** (199): cada contagem nova é dividida em cartões pelos grupos de insumo, inclusive a parcial por insumos e a corretiva. Cada cartão tem um responsável, escolhido na abertura ou, por padrão, o responsável da contagem.
3. **Ocorrências de rotina saem de uso** (187): as rotas `POST /routines/{id}/occurrences` e `POST /routines/{id}/occurrences/cancel` são removidas.

## 2. Escopo

**Dentro do escopo**
- Escopo novo `item_groups` (com migração do CHECK `scope_valid`) e o campo `item_group_ids`.
- Saem do corpo de criação e da prévia os escopos `categories` e `groups`.
- A parcial por insumos e as contagens corretiva e tardia também são divididas em cartões pelo grupo de insumo de cada item.
- Campo `cards` na criação: o responsável de cada cartão, por grupo de insumo.
- Remoção das duas rotas de ocorrência.
- A prévia lista os cartões que a abertura vai criar.

**Fora do escopo**
- Arquivo de rotinas, saída de rotinas da agenda e da Visão Geral, e remoção das rotas e telas de grupos de contagem (`/stock-count/groups`): **Stock-Count 53** (184, 185). Nesta spec as rotinas continuam listadas, mas não geram mais contagem.
- Os serviços que só as ocorrências usavam (`services/executions/occurrences.py`, `compose_routine`, `_from_groups`) ficam sem chamada e saem na Stock-Count 53, junto com o resto das rotinas. Apagar esses arquivos pede a confirmação do `AGENT.md` §6.2, que a 53 registra.
- Classificação da contagem em fechamento: **não muda**. A contagem é fechamento quando cobre todos os insumos CMV no início (Stock-Count 29 D1; decisão 181). Uma parcial que escolha todos os grupos CMV continua virando fechamento, como uma parcial por insumos que cubra todos hoje. A pergunta P4 trata disso.
- Telas: spec de frontend.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20 (branch `feat/stock-count-remodel`, com as Stock-Count 49 a 51 aprovadas e ainda não implementadas).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model/enums.py` | alterar | `ExecutionScope.ITEM_GROUPS = "item_groups"` (cabe em `String(12)`) |
| `backend/alembic/versions/<rev>_stock_count_add_item_groups_scope.py` | criar | Troca o CHECK `ck_stock_count_executions_scope_valid` para aceitar `item_groups`; `down_revision` = a migração da Stock-Count 49 |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `SelectionBody` com `all`, `item_groups` e `items`; `CardResponsibleIn`; `cards` em `CreateExecutionRequest`; `PreviewGroupOut` com `responsible` (§5) |
| `backend/src/modules/stock_count/services/composition.py` | alterar | `compose` pelos três escopos; todo escopo divide pelos grupos de insumo (§6.1) |
| `backend/src/modules/stock_count/services/executions/ad_hoc.py` | alterar | Valida `cards` e grava o responsável por cartão; a prévia mostra o responsável padrão (§6.2) |
| `backend/src/modules/stock_count/services/executions/writing.py` | alterar | `freeze` recebe o responsável de cada cartão (§6.3) |
| `backend/src/modules/stock_count/routers/executions.py` | alterar | Remove `start_occurrence` e `cancel_occurrence` (§6.4) |
| `backend/src/modules/stock_count/errors.py` | alterar | `card_responsible_required` (§4.3) |
| `backend/src/modules/inventory/...` | — | **Inventory 65**: `list_countable_item_ids_of_groups` e `get_group_refs` no `public.py` (P1) |
| `backend/src/modules/stock_count/README.md` | alterar | Escopos da composição e o fim das ocorrências |
| `backend/tests/modules/stock_count/test_open_by_item_group_api.py` | criar | Casos 01 a 20 |
| `backend/tests/modules/stock_count/test_item_groups_scope_migration.py` | criar | Caso 21 |
| Testes existentes da §8 | alterar ou remover casos | Conforme a tabela |

**Sem mudança:** `services/closings.py` (a tardia já usa `scope="items"` por dentro), `services/validation.py` (`create_correction` também, pelo mesmo motivo), `services/cards.py`, `services/access.py`, model de execução (só o enum muda).

## 4. Contrato da API

### 4.1. `POST /stock-count/executions` e `POST /stock-count/executions/preview`

| Campo | Regra |
|-------|-------|
| `name` | Obrigatório na criação (Stock-Count 49); a prévia não tem |
| `scope` | `"all"`, `"item_groups"` ou `"items"`. `"categories"` e `"groups"`: `422 VALIDATION_ERROR` |
| `item_group_ids` | Só com `item_groups`, 1 ou mais, sem repetição. Grupo desconhecido ou de outra empresa: `422 SELECTION_INVALID`, `field = "item_group_ids"` |
| `item_ids` | Só com `items`, de 1 a 1000 (como hoje) |
| `cards` | Opcional, só na criação: `[{"item_group_id", "responsible_id"}]`. Cartão sem entrada fica com o responsável da contagem (D2) |
| `responsible_id`, `modality`, `instructions`, `start` | Como hoje |

Ordem das recusas (198): campos do corpo (`name`, `scope` e os campos do escopo, pelo schema) → `COUNT_NO_CMV_GROUPS` (só `all`) → `SELECTION_INVALID` → `SELECTION_EMPTY` e `SELECTION_TOO_LARGE` → `cards` (§4.3) → o resto.

**Exemplo:**

```json
{
  "name": "Hortifruti e laticínios — terça",
  "scope": "item_groups",
  "item_group_ids": ["2f1a…", "9c3b…"],
  "cards": [{ "item_group_id": "9c3b…", "responsible_id": "77aa…" }],
  "start": true
}
```

### 4.2. Prévia

`PreviewOut.groups` passa a trazer, em cada cartão, `id` (o grupo de insumo), `name`, `item_count` e `responsible` (o padrão: o responsável da contagem). Sem mudança no resto.

### 4.3. Erros de `cards`

| Situação | Resposta |
|----------|----------|
| `item_group_id` que não vira cartão nesta contagem, ou repetido | `422 SELECTION_INVALID`, `field = "cards"` |
| `responsible_id` que não é admin, estoquista ou cozinheiro ativo da empresa | `422 CARD_RESPONSIBLE_INVALID`, `field = "cards"` (fábrica da Stock-Count 51) |
| Estoquista indica outra pessoa como responsável de cartão | `403 EXECUTION_ACTION_FORBIDDEN` (como para o `responsible_id` da contagem hoje, decisão 13; pergunta P3) |
| Cartão sem responsável | Não acontece: o padrão é o responsável da contagem. `CARD_RESPONSIBLE_REQUIRED` existe para o caso em que o padrão não é admitido (D2), e responde `422` com os nomes dos cartões |

```python
def card_responsible_required(names: list[str]) -> AppError:
    return _unprocessable(
        "CARD_RESPONSIBLE_REQUIRED",
        "Escolha um responsável para cada cartão.",
        details=[ErrorDetail(field="cards", message=name) for name in names],
    )
```

### 4.4. Rotas removidas

`POST /stock-count/routines/{routine_id}/occurrences` e `POST /stock-count/routines/{routine_id}/occurrences/cancel`: `404` (rota inexistente). As contagens já abertas por elas continuam como estão (201).

## 5. Schemas

```python
SELECTION_FIELDS = {"item_groups": "item_group_ids", "items": "item_ids"}


class SelectionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Literal["all", "item_groups", "items"]  # remodeling decision 186 and D4
    item_group_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None

    # only_the_scope_field: unchanged; item_group_ids must not repeat (ValueError -> 422)


class CardResponsibleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_group_id: uuid.UUID
    responsible_id: uuid.UUID


class CreateExecutionRequest(SelectionBody):
    name: CountName
    responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    instructions: Instructions = None
    cards: Annotated[list[CardResponsibleIn], Field(max_length=INVENTORY_GROUPS_MAX)] | None = None  # decision 199
    start: bool = False


class PreviewGroupOut(BaseModel):
    id: uuid.UUID  # the item group
    name: str
    item_count: int
    responsible: RefOut  # the default: the responsible of the count (decision 199)
```

`INVENTORY_GROUPS_MAX = 20` em `constants.py`: teto do corpo, folgado sobre o limite do inventory (`GROUPS_PER_COMPANY_MAX = 10`, que o grupo de sistema pode passar em um, `inventory/constants.py`). `ExecutionScope` mantém `categories` e `groups` no enum e no CHECK: as contagens antigas têm esses valores (201).

## 6. Especificação técnica

### 6.1. `composition.compose`

```python
async def compose(session: AsyncSession, ctx: SecurityContext, body: SelectionBody) -> Composition:
    """The composition of a new count (remodeling decision 186): every scope is divided by the item
    groups, one card per group that has a countable item, by group name (Stock-Count 38)."""
    if body.scope == "all":
        return await _of_all(session, ctx)  # COUNT_NO_CMV_GROUPS without a CMV group (L3, 198)
    if body.scope == "item_groups":
        return await _of_item_groups(session, ctx, body.item_group_ids)
    composition = await _from_ids(session, ctx, body.item_ids, unknown_is_invalid=True)
    composition.groups = await _by_item_group(session, ctx, [info.id for info in composition.items])
    return composition
```

- `_of_item_groups`: confere os grupos com `get_group_refs` (Inventory 65). Algum desconhecido: `selection_invalid("item_group_ids")`. Lê os insumos com `list_countable_item_ids_of_groups(group_ids, limit=EXECUTION_ITEMS_MAX + 1)` (ativos e inativos com saldo, decisões 115 e 150, de todos os grupos escolhidos, contem ou não no CMV, 186) e divide com `_by_item_group`. Grupo escolhido sem insumo contável não gera cartão (198); nenhum insumo: `selection_empty` (em `check_size`, como hoje).
- `items`: o `_from_ids` de hoje (inativo é pulado), e depois a divisão por grupo.
- O ramo `categories` e o ramo de grupos de contagem saem de `compose`. `_categories_exist` sai (sem outro uso). `_from_groups` fica até a 53 (só `compose_routine` o chama, e ela fica sem chamada).

### 6.2. `ad_hoc.create_ad_hoc` e `preview`

Depois de `compose` e `check_size`:

```python
    defaults = {group.inventory_group_id: (responsible_id, name) for group in composition.groups}
    chosen = await _card_responsibles(session, ctx, body.cards or [], composition)  # §4.3
    responsibles = defaults | chosen
```

- `_card_responsibles`: `item_group_id` fora de `defaults` ou repetido → `selection_invalid("cards")`; estoquista com `responsible_id` diferente do próprio → `execution_action_forbidden()`; o nome com `card_responsible_name(..., invalid=lambda: errors.card_responsible_invalid(field="cards"))`. (A fábrica da Stock-Count 51 ganha o parâmetro `field`, padrão `"responsible_id"`.)
- `preview` acrescenta `responsible=RefOut(id=ctx.user_id, name=ctx.name)` em cada grupo (a prévia não recebe `responsible_id`; o padrão mostrado é quem chama).

### 6.3. `writing.freeze`

Recebe `responsibles: dict[uuid.UUID, tuple[uuid.UUID, str]]` (grupo de insumo → id e nome) e grava cada cartão com o par. Substitui a cópia do responsável da execução da Stock-Count 49 (§6.5 dela). As contagens corretiva e tardia chamam `create_ad_hoc` com `scope="items"` e sem `cards`, então todos os cartões delas ficam com o responsável da contagem.

### 6.4. Rotas de ocorrência

Remover de `routers/executions.py` as funções `start_occurrence` e `cancel_occurrence` e os imports que ficarem sem uso (`OccurrenceRequest`, `OccurrenceCancelRequest`, `occurrences`). Os schemas e o serviço ficam até a 53 (§2).

### 6.5. Migração

Gerada com a skill `migration` e revisada à mão. `upgrade`: `DROP CONSTRAINT ck_stock_count_executions_scope_valid` e `ADD CONSTRAINT` com `routine, all, categories, groups, items, item_groups`. `downgrade`: volta o CHECK anterior. Com alguma contagem já em `item_groups`, o `downgrade` falha. É o comportamento certo (não apaga dado), e a skill `migration` registra isso no docstring.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Insumos únicos" (D4) é o escopo `items` de hoje, com 1 a 1000 insumos | A resposta do usuário foi "Pode manter apenas grupos e insumos únicos", no plural. Manter `items` preserva a contagem corretiva e a tardia, que já o usam, e o atalho de teste `start_count`. Leitura A confirmada pelo usuário em 2026-12-20 (P2) |
| D2 | Cartão sem escolha recebe o responsável da contagem | 199: nenhum cartão sem responsável. O padrão evita recusar a abertura por um campo que a tela já mostra preenchido |
| D3 | Todo escopo novo é dividido em cartões pelos grupos de insumo, inclusive `items`, corretiva e tardia | 199 e 189: a medição é por cartão. Contagem sem cartão passa a existir só no histórico |
| D4 | Escopo novo `item_groups`, com migração do CHECK, em vez de reaproveitar `groups` | `groups` nas contagens antigas significa grupos de contagem (201). Reaproveitar o valor misturaria os dois no histórico e nos filtros da lista |
| D5 | Rotas de ocorrência removidas aqui; o resto das rotinas, na 53 | 187 tira a geração de contagem. A 53 cuida do arquivo e das telas (184) |

## 8. Ajustes em outras specs e testes existentes

| Teste | Hoje | Depois |
|-------|------|--------|
| `test_executions_api.py` (16 usos de escopo) | Casos com `categories` e `groups` | Os casos de `categories` e `groups` mudam para `item_groups` ou passam a esperar `422 VALIDATION_ERROR` |
| `test_occurrences_api.py` | Ocorrências | Removido inteiro, com um caso novo (caso 19) que confere o `404` das duas rotas. Apagar o arquivo pede a confirmação do `AGENT.md` §6.2 na implementação |
| `test_all_items_routines_api.py`, `test_cmv_complete_count_api.py`, `test_closings_api.py`, `test_cmv_closing_api.py` (os casos que abrem contagem por ocorrência) | Abrem por ocorrência | Abrem por `POST /executions` com `scope="all"`, ou o caso sai se só testava a ocorrência |
| `test_cmv_complete_count_groups_api.py:109` | Contagem por itens com `groups == []` | Um cartão por grupo de insumo dos itens |
| Testes da Stock-Count 50 e 51 que usam contagem por itens como "sem cartão" (caso 12 da 50, casos 5 e 23 da 51) | Sem cartão | A contagem sem cartão só existe no histórico: o caso usa `make_execution` (gravada direto no banco, sem cartão) |
| `conftest.py` (`start_count`) | `scope="items"` | Sem mudança: agora cria cartões com o responsável da contagem |

`grep -rn "occurrences\|\"categories\"\|\"groups\"" backend/tests/modules/stock_count/` de novo antes de implementar.

**Notas de revisão a aplicar ao concluir:** [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md) (escopos), [Stock-Count 03](./SPEC-03-ROUTINES-SCHEDULE-STOCK-COUNT.md) (ocorrências), [Stock-Count 25](./SPEC-25-ALL-ITEMS-ROUTINE-STOCK-COUNT.md) (rotina "Todos os insumos"); acordo da contagem e da etiqueta, decisões 115 e 136 (no que tratam de grupos de contagem e rotina, 186).

## 9. Critérios de aceite

- [x] `all`, `item_groups` e `items` abrem contagem dividida em cartões pelos grupos de insumo; `categories` e `groups` respondem `422`.
- [x] `item_groups` traz todos os insumos contáveis dos grupos escolhidos, inclusive de grupo que não conta no CMV; grupo sem insumo contável não gera cartão.
- [x] `all` sem grupo CMV responde `COUNT_NO_CMV_GROUPS` depois da validação do corpo (198).
- [x] Todo cartão novo tem responsável: o escolhido em `cards` ou o da contagem; `cards` inválido responde conforme a §4.3.
- [x] O admin põe um cozinheiro como responsável de cartão na abertura, e o cozinheiro mede e envia (Stock-Count 50).
- [x] Corretiva e tardia nascem com cartões pelos grupos de insumo, todos com o responsável da contagem.
- [x] As rotas de ocorrência respondem `404`.
- [x] Migração sobe e desce sem contagem `item_groups`; `alembic check` sem diferença.
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

**`tests/modules/stock_count/test_open_by_item_group_api.py`**

1. `scope="all"`: um cartão por grupo CMV com insumo, todos com o responsável da contagem.
2. `scope="item_groups"` com um grupo CMV e um grupo fora do CMV: os insumos dos dois, dois cartões.
3. `item_groups`: inativo com saldo entra; inativo sem saldo, não.
4. `item_groups` com um grupo sem insumo contável e outro com: um cartão só. Só grupos vazios: `422 SELECTION_EMPTY`.
5. `item_groups` com grupo de outra empresa ou desconhecido: `422 SELECTION_INVALID`, `field = "item_group_ids"`.
6. `item_groups` com grupo repetido: `422 VALIDATION_ERROR`.
7. `scope="items"` com insumos de dois grupos: dois cartões, cada um com os seus.
8. `scope="categories"` e `scope="groups"`: `422 VALIDATION_ERROR`.
9. `all` sem grupo CMV e sem `name`: o erro é o do corpo (`name`), não `COUNT_NO_CMV_GROUPS` (198). Com `name`: `COUNT_NO_CMV_GROUPS`.
10. `cards` com um cozinheiro num dos cartões: esse cartão fica com o cozinheiro; o outro, com o responsável da contagem.
11. `cards` com `item_group_id` que não vira cartão: `422 SELECTION_INVALID`, `field = "cards"`. Repetido: idem.
12. `cards` com responsável inativo ou de outra empresa: `422 CARD_RESPONSIBLE_INVALID`, `field = "cards"`.
13. Estoquista com `cards` apontando para outra pessoa: `403 EXECUTION_ACTION_FORBIDDEN`. Apontando para si: aceito.
14. Prévia de `item_groups`: `groups` com `id` do grupo de insumo, `name`, `item_count` e `responsible` de quem chama; nada gravado.
15. Corretiva (`POST .../corrections`): cartões pelos grupos de insumo dos itens, com o responsável da corretiva.
16. Tardia (`POST .../late-counts`): idem.
17. Fluxo: admin abre `item_groups` com o cozinheiro num cartão; o cozinheiro mede e envia; o estoquista mede e envia o outro; o admin finaliza.
18. Classificação: `items` que cobre todos os insumos CMV no início vira fechamento, como hoje (regressão da Stock-Count 29).
19. `POST /routines/{id}/occurrences` e `/occurrences/cancel`: `404`.
20. Isolamento: `item_groups` e `cards` com ids da empresa B, vistos da empresa A, respondem `422 SELECTION_INVALID`.

**`tests/modules/stock_count/test_item_groups_scope_migration.py`** (banco de rascunho, `TEST_DB=local`)

21. Depois do `upgrade`, uma execução com `scope = 'item_groups'` é aceita; contagens antigas com `categories` e `groups` continuam válidas.
