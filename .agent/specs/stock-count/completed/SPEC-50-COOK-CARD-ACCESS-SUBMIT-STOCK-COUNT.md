# Stock-Count 50 — Cozinheiro no módulo, acesso por cartão e envio do cartão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) |
| Dependências | [Stock-Count 49](./SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) (colunas do cartão e nome) |
| Bloqueia     | Stock-Count 51 (finalização, recontagem e reatribuição por cartão), 52 (abertura com responsável em cada cartão) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **189** (regra por cartão), **190**, **191**, **192**, **194**, **200**, Pr2; [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.3 (itens 2 e 3) e §2.4; aprendizado [campo omitido por papel](../../../docs/stock-count/learn/2026-11-25-role-schemas-by-union.md). Sem frame |

> **Revisão (2026-12-31):** nos textos de tela, "cartão" passa a ser "grupo" (a parte da contagem que alguém mede e envia). Identificadores, códigos `CARD_*`, rotas e contrato não mudam.

---

## 1. Objetivo

1. **Quem mede passa a ser o responsável do cartão** (189), e não mais o responsável da execução. A regra fica na camada de serviço (`services/access.py`), testável sem tela.
2. **O cozinheiro entra no módulo** (190), pela sessão do app e sem PIN (Pr2, 200). Ele lê só as contagens em que tem cartão e mede e envia só o próprio cartão. As respostas que ele recebe vêm de schemas próprios, sem nenhum campo de valor nem dados de outros cartões ou de outras contagens.
3. **Envio por cartão** (194): rota nova `POST /executions/{id}/cards/{card_id}/submit`. Ela fecha as rodadas dos itens do cartão e grava o envio no cartão. A execução continua em andamento.

O estoquista continua vendo todos os cartões, sem valores e sem validar (191).

## 2. Escopo

**Dentro do escopo**
- `access.py`: o cartão de cada item, `require_card_responsible`, `require_can_submit_card`, a visibilidade do cozinheiro e os erros `CARD_NOT_YOURS` e `CARD_NOT_FOUND`.
- `dependencies.py`: papéis de leitura do cartão (admin, estoquista e cozinheiro), separados de `MEMBER_ROLES`.
- Routers de execuções e de itens: a dependência do router passa a aceitar o cozinheiro. Cada rota de membro continua barrando o cozinheiro pelo próprio contexto (§6.3).
- Rotas abertas ao cozinheiro, cada uma com resposta própria por papel: lista e detalhe da execução, itens (listar, ler, medir) e etiquetas (listar, ler, desfazer) dos itens do próprio cartão, e o envio do cartão.
- Envio do cartão (§6.6).

**Fora do escopo**
- **Atribuir cartão a um cozinheiro.** A reatribuição por cartão (`POST .../cards/{card_id}/assign`) é da Stock-Count 51, e a escolha na abertura é da 52. Nesta spec `RESPONSIBLE_ROLES` continua admin e estoquista. Os testes põem o cozinheiro como responsável de um cartão gravando a coluna direto no banco (§10).
- **Finalização, recontagem por cartão e corte (193, 195, 204): Stock-Count 51.** Até lá, `POST /executions/{id}/submit` continua como hoje: fecha as rodadas ainda abertas, grava o corte e passa a execução para aguardando validação, sem olhar se os cartões foram enviados. Os cartões não enviados ficam com `submitted_at` nulo.
- **O admin enviar o cartão no lugar do responsável (196)** entra aqui, no envio (§6.6). **Assumir** o cartão para medir é da Stock-Count 51.
- Rotas de grupos de contagem e de rotinas: continuam só para admin e estoquista (`member_dependency`) e saem ou mudam nas Stock-Count 52 e 53.
- Telas e mensagens de limitação: spec de frontend.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20 (branch `feat/stock-count-remodel`, com a Stock-Count 49 aprovada e ainda não implementada).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/dependencies.py` | alterar | `CARD_ROLES`, `StockCountCardContext`, `card_dependency` (§6.2) |
| `backend/src/modules/stock_count/routers/executions.py` | alterar | Dependência do router `card_dependency`; lista e detalhe com `StockCountCardContext` e `response_model` em união (§6.3) |
| `backend/src/modules/stock_count/routers/items.py` | alterar | Dependência do router `card_dependency`; itens e etiquetas com `StockCountCardContext`; rota nova do envio do cartão (§6.3) |
| `backend/src/modules/stock_count/services/access.py` | alterar | Regras por cartão (§6.4) |
| `backend/src/modules/stock_count/services/cards.py` | criar | O cartão de cada item, os cartões do usuário e o envio do cartão (§6.5 e §6.6) |
| `backend/src/modules/stock_count/services/measurements.py` | alterar | `measurable` usa a regra do cartão; `item_outs`, `list_items` e `get_item` montam `CookItemOut` para o cozinheiro (§6.7) |
| `backend/src/modules/stock_count/services/count_labels.py` | alterar | `list_labels` confere o cartão do item (ler e desfazer já passam por `measurable`) (§6.7) |
| `backend/src/modules/stock_count/services/executions/reading.py` | alterar | `list_executions` e `get_execution` com o recorte e o schema do cozinheiro (§6.8) |
| `backend/src/modules/stock_count/database/repository/executions.py` | alterar | Filtro "execuções em que o usuário tem cartão" na lista (§6.8) |
| `backend/src/modules/stock_count/database/repository/items.py` | alterar | `home_cards` (cartão de cada item) e filtro `count_item_ids` em `list_items` (§6.5 e §6.7) |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `CardOut`, `CookExecutionListOut`, `CookExecutionOut` (§5) |
| `backend/src/modules/stock_count/schemas/items.py` | alterar | `CookItemOut`; `ItemOut` herda dele (§5) |
| `backend/src/modules/stock_count/errors.py` | alterar | `card_not_yours`, `card_not_found` (§4) |
| `backend/src/modules/stock_count/README.md` | alterar | `services/` ganha `cards`; `dependencies.py` descreve os dois conjuntos de papéis; o propósito deixa de dizer "o cozinheiro fica de fora" |
| `backend/tests/modules/stock_count/conftest.py` | alterar | Fixture `card_of(execution, responsible)` que grava o responsável do cartão direto no banco |
| `backend/tests/modules/stock_count/test_card_access_api.py` | criar | Casos 01 a 16 |
| `backend/tests/modules/stock_count/test_card_submit_api.py` | criar | Casos 17 a 27 |
| `backend/tests/modules/stock_count/test_cook_responses.py` | criar | Casos 28 a 32 |
| `backend/tests/modules/stock_count/test_executions_api.py`, `test_measurements_api.py`, `test_count_labels_api.py` | alterar | Os três testes do cozinheiro da §8 |

**Sem mudança:** `routers/groups.py` e `routers/routines.py` (continuam com `member_dependency`), `services/review.py`, `services/validation.py`, `services/recount.py`, `services/executions/life_cycle.py`, `services/executions/ad_hoc.py`, model e migração (nenhuma coluna nova: o evento reaproveita `submitted`, D3), `public.py`, `auth`.

## 4. Contrato da API

### 4.1. Quem entra em cada rota

As rotas que não aparecem na tabela continuam como estão, para admin e estoquista ou só admin. O cozinheiro recebe `403 FORBIDDEN_ROLE` nelas, pelo `require_roles`, como hoje.

**Contagem que o cozinheiro não vê** (sem cartão dele, ou fora de em andamento e aguardando validação, §6.8): toda rota de itens, etiquetas e cartão dessa contagem responde `404 EXECUTION_NOT_FOUND`, como o detalhe.

| Rota | Admin | Estoquista | Cozinheiro |
|------|-------|------------|------------|
| `GET /stock-count/executions` | todas | todas | só as contagens em andamento ou aguardando validação em que tem cartão (§6.8) |
| `GET /stock-count/executions/{id}` | `ExecutionOut` | `ExecutionOut` | `CookExecutionOut`, só com os próprios cartões. Contagem sem cartão dele ou fora desses estados: `404 EXECUTION_NOT_FOUND` |
| `GET .../executions/{id}/items` | todos | todos | só os itens dos próprios cartões. `group_id` de cartão alheio: `403 CARD_NOT_YOURS` |
| `GET .../items/{item_id}` | sim | sim | só item de cartão próprio, senão `403 CARD_NOT_YOURS` |
| `PATCH .../items/{item_id}` (medir) | só se for o responsável do cartão do item | idem | idem |
| `GET`, `POST`, `DELETE .../items/{item_id}/labels...` | ler: sim; gravar: responsável do cartão | idem | só no próprio cartão |
| `POST .../executions/{id}/cards/{card_id}/submit` (nova) | qualquer cartão (196) | só o próprio cartão | só o próprio cartão |

**Item sem cartão** (contagem por itens ou categorias, e as completas anteriores à Stock-Count 38): a regra é a de hoje, pelo responsável da execução (`NOT_RESPONSIBLE`). O cozinheiro nunca é responsável de execução (`RESPONSIBLE_ROLES`), então não alcança esses itens.

### 4.2. `POST /stock-count/executions/{execution_id}/cards/{card_id}/submit`

Sem corpo. Resposta `200` com `SuccessResponse[ExecutionOut | CookExecutionOut]`, conforme o papel.

| Situação | Resposta |
|----------|----------|
| Cartão de outra execução, de outra empresa ou inexistente | `404 CARD_NOT_FOUND` |
| Execução fora de `in_progress` | `409 EXECUTION_STATUS_INVALID` (fábrica atual) |
| Quem chama não é o responsável do cartão nem admin | `403 CARD_NOT_YOURS` |
| Cartão já enviado | `200` com a execução, sem gravar nada (reenvio idempotente) |
| Item do cartão sem medição (nem excluído) | `422 ITEMS_PENDING`, com os nomes em `details` (fábrica atual) |
| Cartão sem item contável (todos excluídos) | `200`: o envio grava o cartão sem fechar rodada |

### 4.3. Erros novos

```python
def card_not_found() -> AppError:
    return NotFoundError(code="CARD_NOT_FOUND", message="Cartão não encontrado nesta contagem.")


def card_not_yours() -> AppError:
    return ForbiddenError(
        code="CARD_NOT_YOURS",
        message="Este cartão é de outra pessoa. Peça ao administrador para atribuí-lo a você.",
    )
```

`COUNT_NOT_ALL_CARDS_SENT` e `CARD_NOT_SUBMITTED` entram na Stock-Count 51, e `CARD_RESPONSIBLE_REQUIRED` na 52.

## 5. Schemas

```python
# schemas/executions.py
class CardOut(BaseModel):
    """A card as the cook sees it (decisions 190 and 192): progress counts only, no value."""

    id: uuid.UUID
    name: str
    position: int
    total: int
    counted: int
    excluded: int
    submitted_at: datetime | None
    submitted_by_name: str | None


class CookExecutionListOut(BaseModel):
    """A count in the cook's list: no responsible of the count, no routine, no accuracy, no other card."""

    id: uuid.UUID
    code: str
    name: str | None
    display_name: str
    status: str
    started_at: datetime | None
    cards: list[CardOut]  # only the caller's cards, in the frozen order


class CookExecutionOut(CookExecutionListOut):
    instructions: str | None
```

`ExecutionListOut` e `ExecutionOut` não mudam além do que a Stock-Count 49 acrescentou. As rotas declaram `ExecutionListOut | CookExecutionListOut` e `ExecutionOut | CookExecutionOut`, com o schema maior primeiro (aprendizado de 2026-11-25).

```python
# schemas/items.py
class CookItemOut(BaseModel):
    """An item for the cook: never `expected` (even in an open count) nor the other open counts."""

    id: uuid.UUID
    position: int
    item: ItemInfoOut
    status: str
    version: int
    groups: list[RefOut]
    measurements: list[MeasurementOut]
    total: Decimal | None
    excluded: ExcludedOut | None
    measured_at: datetime | None
    labels_read: int
    pots_weighed: int
    moved_during_count: bool


class ItemOut(CookItemOut):
    other_executions: list[ExecutionStatusRefOut]
```

`AnyItemOut` passa a ser `ItemOpenOut | ItemOut | CookItemOut`, nessa ordem. `total` é a soma das medições que o próprio cozinheiro digitou, não um saldo. Por isso fica (D5).

## 6. Especificação técnica

### 6.1. Termos

- **Cartão:** `StockCountExecutionGroup` (189).
- **Cartão do item** (*home card*): o cartão de menor `position` que contém o item. Nas contagens por grupos de insumo, cada item está em um só cartão (F7 do acordo dos grupos). Nas contagens antigas por grupos de contagem, um item pode estar em vários, e vale o primeiro, como a composição já faz com o item (decisão 16).
- **Responsável do item:** o responsável do cartão do item. Sem cartão, o responsável da execução.

### 6.2. `dependencies.py`

```python
# Who reads and works in the module (decision 13): admin and stockist
MEMBER_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
StockCountMemberContext = Annotated[SecurityContext, Depends(require_roles(*MEMBER_ROLES))]
member_dependency = Depends(require_roles(*MEMBER_ROLES))

# The card routes also take the cook, limited to his own cards by services/access.py (remodeling decision 190)
CARD_ROLES = (*MEMBER_ROLES, CompanyRole.COOK)
StockCountCardContext = Annotated[SecurityContext, Depends(require_roles(*CARD_ROLES))]
card_dependency = Depends(require_roles(*CARD_ROLES))
```

### 6.3. Routers

- `routers/executions.py` e `routers/items.py`: `APIRouter(..., dependencies=[card_dependency])`.
- **Toda rota que não está na §4.1 mantém o contexto que já declara** (`StockCountMemberContext` ou `AdminContext`), e é ele que barra o cozinheiro. Conferido em 2026-12-20: nenhuma rota desses dois routers depende só da dependência do router. A implementação confere de novo e cobre com o caso 16.
- Passam a `StockCountCardContext`: `list_executions`, `get_execution`, `list_items`, `get_item`, `save_measurements`, `list_item_labels`, `read_label`, `undo_item_label` e a rota nova `submit_card`.
- `list_item_lots` continua `StockCountMemberContext`: o lote traz `balance` e `initial_quantity`, que são valores (190).

```python
@router.post(
    "/{execution_id}/cards/{card_id}/submit",
    response_model=SuccessResponse[ExecutionOut | CookExecutionOut],
)
async def submit_card(
    execution_id: uuid.UUID, card_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut | CookExecutionOut]:
    return SuccessResponse(data=await cards.submit_card(session, ctx, execution_id, card_id))
```

### 6.4. `services/access.py`

```python
def is_cook(ctx: SecurityContext) -> bool:
    return ctx.role == CompanyRole.COOK


def require_card_responsible(card: StockCountExecutionGroup | None, execution: StockCountExecution, ctx: SecurityContext) -> None:
    """Measure (decision 189): only the card's responsible, the admin included (he assumes the card first,
    Stock-Count 51). An item without a card keeps the execution rule (decision 12)."""
    if card is None:
        require_responsible(execution, ctx)
    elif card.responsible_id != ctx.user_id:
        raise errors.card_not_yours()


def require_can_read_card(card: StockCountExecutionGroup | None, ctx: SecurityContext) -> None:
    """Read an item or a card: the cook only his own (decision 190); admin and stockist every one (191)."""
    if is_cook(ctx) and (card is None or card.responsible_id != ctx.user_id):
        raise errors.card_not_yours()


def require_can_submit_card(card: StockCountExecutionGroup, ctx: SecurityContext) -> None:
    """Submit a card (decisions 194 and 196): its responsible, or an admin in his place."""
    if not (is_admin(ctx) or card.responsible_id == ctx.user_id):
        raise errors.card_not_yours()
```

`require_responsible` e `require_responsible_or_admin` ficam para os itens sem cartão, o início e o envio da execução, até a Stock-Count 51.

### 6.5. `services/cards.py`: o cartão do item e os do usuário

```python
async def home_cards(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockCountExecutionGroup | None]:
    """The card of each item (§6.1), in one query."""


async def cards_of_user(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID
) -> list[StockCountExecutionGroup]:
    """The caller's cards in the execution, in the frozen order."""


async def visible_to_cook(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> None:
    """The cook reaches a count only in progress or awaiting validation and only with a card of his (D1, D2):
    anything else is EXECUTION_NOT_FOUND. A no-op for admin and stockist."""
```

`repository.home_cards(session, *, company_id, execution_id, count_item_ids)` usa `DISTINCT ON (count_item_id)` ordenado por `position`, filtrado por `company_id` e `execution_id`.

### 6.6. Envio do cartão (`services/cards.py`, `submit_card`)

Mesmo desenho do envio da execução (`measurements.submit`), restrito aos itens do cartão:

```python
async def submit_card(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, card_id: uuid.UUID
) -> ExecutionOut | CookExecutionOut:
    """Close the open rounds of the card's items with the marker of now and record the submission
    (decision 194). The execution stays in progress; the cut is the admin's finalization (Stock-Count 51)."""
```

Passos, nesta ordem:

1. Trava a execução (`for_update`). Ela serializa com o envio da execução e com a exclusão de item, que travam a mesma linha.
2. Lê o cartão com trava. Se não existe nessa execução e empresa: `card_not_found`. Para o cozinheiro, cartão alheio também é `card_not_yours` (o id do cartão vem da tela dele, e o 403 não revela mais que o 404 dentro de uma contagem em que ele já tem cartão).
3. `access.require_can_submit_card(card, ctx)`.
4. Execução fora de `in_progress`: `execution_status_invalid`.
5. Cartão já enviado: devolve a execução, sem gravar nada.
6. Itens do cartão: os de que ele é o cartão do item (§6.1), sem os excluídos. Algum `pending`: `items_pending(nomes)`.
7. Rodadas vivas desses itens, com trava. As abertas fecham com `movement_check.check` (marcador do fim e `moved_during_count`), `status = submitted` e `submitted_at = now`, como em `measurements.submit`. Tudo dentro de um `begin_nested`.
8. Grava no cartão `submitted_at = now`, `submitted_by = ctx.user_id` e `submitted_by_name = ctx.name`.
9. Evento `submitted` (tipo existente), com `details = {"card": card.group_name, "items": n}`. A trilha distingue o envio do cartão pelo `card` nos detalhes (D3).
10. `commit`, log `stock_count_card_submitted` (com `execution_id` e `card_id`, sem nomes), e a resposta pelo papel (§6.8).

A execução **não** muda de status, e `submitted_at` e `cut_at` da execução não são tocados (204: o corte é a finalização, Stock-Count 51).

### 6.7. Itens e etiquetas (`measurements.py`, `count_labels.py`, `repository/items.py`)

- `measurable`: troca `access.require_responsible(execution, ctx)` por `access.require_card_responsible(home_card, execution, ctx)`, com o cartão do item lido por `cards.home_cards`. O resto da função não muda. Como ler e desfazer etiqueta passam por `measurable`, herdam a regra.
- Para o cozinheiro, toda função de item e de etiqueta começa por `cards.visible_to_cook(execution, ctx)`: contagem fora de em andamento e aguardando validação, ou sem cartão dele, responde `execution_not_found` (§4.1).
- `get_item` e `list_labels`: `access.require_can_read_card(home_card, ctx)` depois de achar o item.
- `list_items`:
  - admin e estoquista: como hoje;
  - cozinheiro: `group_id` informado e que não seja um cartão dele → `card_not_yours`. A consulta recebe `count_item_ids` = itens cujo cartão do item é um cartão dele. O filtro novo de `repository.list_items` é `StockCountItem.id.in_(count_item_ids)`.
- `item_outs` recebe `ctx` e monta `CookItemOut` para o cozinheiro (nunca `ItemOpenOut`, mesmo na contagem aberta). Para o cozinheiro, a consulta `other_open_executions` não é feita.

### 6.8. Execuções (`reading.py`, `repository/executions.py`)

- **Lista do cozinheiro** (D1): `list_executions` com `cook_user_id=ctx.user_id` acrescenta à consulta
  `status IN ('in_progress', 'awaiting_validation') AND EXISTS (cartão da execução com responsible_id = :user)`.
  Os outros filtros da query se somam (não ampliam). Cada linha é `CookExecutionListOut`, com os cartões dele (uma consulta para a página toda, `cards_of_users_in(execution_ids, user_id)`).
- **Detalhe do cozinheiro:** execução fora desses estados, ou sem cartão dele → `execution_not_found` (404, para não revelar a contagem). Resposta `CookExecutionOut`.
- **Admin e estoquista:** sem mudança (`ExecutionListOut`, `ExecutionOut`, todos os cartões com responsável e envio, Stock-Count 49).
- `execution_out_for(session, ctx, execution)` escolhe o schema pelo papel e é usada pelo detalhe e pelo envio do cartão.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O cozinheiro vê só contagens **em andamento ou aguardando validação** em que tem cartão. Rascunho, concluída e cancelada não aparecem para ele | Em rascunho não há o que medir; depois da validação ele não vê resultado (192). "Aguardando validação" mantém o "Enviado por [nome] às HH:MM" visível até o admin validar. Pergunta P1 |
| D2 | Contagem sem cartão dele: `404 EXECUTION_NOT_FOUND`. Cartão ou item alheio dentro de uma contagem em que ele tem cartão: `403 CARD_NOT_YOURS` | O 404 não revela que a contagem existe (190: ele não vê a lista com outros nomes). O 403 é o da decisão 190 e da ADR-004 §2.4 |
| D3 | O envio do cartão grava o evento `submitted` existente, com `card` nos detalhes | O tipo de evento tem CHECK no banco (`event_type_valid`). Um tipo novo exigiria migração só por um rótulo. Pergunta P2 |
| D4 | O cartão do item é o de menor `position` | Mesma regra da composição para o item em vários grupos (decisão 16). Nas contagens novas não há empate |
| D5 | `CookItemOut` mantém `measurements` e `total` | São as medições que o próprio cozinheiro digitou, não saldo, esperado, diferença nem custo (190). Sem elas, ele não consegue conferir o que lançou |
| D6 | O admin envia qualquer cartão, mas mede só o cartão de que é responsável | 196: o admin pode enviar no lugar do responsável; medir continua só com o responsável, admin incluído (189). Assumir para medir é a reatribuição da Stock-Count 51 |
| D7 | Até a Stock-Count 51, o envio da execução continua como hoje | A finalização (193) e o corte (204) mudam juntos na 51. Separar os dois deixaria um corte sem regra entre uma spec e outra |
| D8 | Lotes do item (`/lots`) continuam fora do alcance do cozinheiro | `LotListOut` traz `balance` e `initial_quantity` (valores, 190) |

## 8. Ajustes em outras specs e testes existentes

**Testes existentes que a mudança quebra** (conferido com `grep -rn "as_cook"` em 2026-12-20):

| Teste | Hoje | Depois |
|-------|------|--------|
| `test_executions_api.py::test_the_cook_is_kept_out` | `403 FORBIDDEN_ROLE` em todas as chamadas | A lista responde `200` vazia e o detalhe `404 EXECUTION_NOT_FOUND` (a contagem do teste não tem cartão dele). `preview`, criar, `start`, `cancel` e ocorrência continuam `403 FORBIDDEN_ROLE`. Separar as duas listas no teste |
| `test_measurements_api.py::test_the_cook` | `403 FORBIDDEN_ROLE` | Listar, ler e medir item respondem `404 EXECUTION_NOT_FOUND` (contagem por itens, sem cartão); `exclude` e `submit` da execução continuam `403 FORBIDDEN_ROLE` |
| `test_count_labels_api.py::test_who_reads_and_when` (a chamada do cozinheiro) | `403 FORBIDDEN_ROLE` | `404 EXECUTION_NOT_FOUND` |

Os demais testes com `as_cook` miram rotas que continuam fechadas (revisão, relatório, CMV, grupos, rotinas) ou leituras de etiqueta no aparelho, e não mudam. Os testes de medição abrem contagem por itens (`start_count`), sem cartão, e seguem a regra da execução. Testes que contam as chaves de `ItemOut` não mudam: `ItemOut` mantém todos os campos.

**Notas de revisão a aplicar ao concluir:**
- [ACORDO](../../../docs/stock-count/ACORDO.md), decisões 12 e 13: medição por cartão; cozinheiro entra só pelo próprio cartão (ADR-004 §9).
- [Stock-Count 01](./SPEC-01-FOUNDATION-STOCK-COUNT.md) (o `MEMBER_ROLES`) e [Stock-Count 05](./SPEC-05-MEASUREMENT-STOCK-COUNT.md) (`require_responsible` na medição): revisão com a regra por cartão.

## 9. Critérios de aceite

- [x] O cozinheiro lista só as contagens em andamento ou aguardando validação em que tem cartão, e cada uma traz só os cartões dele.
- [x] Nenhuma resposta ao cozinheiro tem as chaves `expected`, `other_executions`, `responsible`, `accuracy`, `routine` nem cartão de outra pessoa (verificado pela coleta de todas as chaves do JSON, `keys_of`).
- [x] O cozinheiro mede e envia o próprio cartão; cartão ou item alheio responde `403 CARD_NOT_YOURS`; contagem sem cartão dele, `404`.
- [x] O estoquista e o admin medem só os itens dos cartões de que são responsáveis (`CARD_NOT_YOURS` nos outros); os itens sem cartão seguem o responsável da execução.
- [x] O estoquista lê todos os cartões e todos os itens, como hoje.
- [x] O envio do cartão fecha só as rodadas dos itens do cartão, grava `submitted_at`, `submitted_by` e `submitted_by_name`, grava um evento `submitted` com `card`, e não muda status nem corte da execução.
- [x] O envio com item pendente responde `422 ITEMS_PENDING`; o reenvio não grava nada; o admin envia cartão alheio; o estoquista não.
- [x] Rotas fora da §4.1 continuam respondendo `403 FORBIDDEN_ROLE` ao cozinheiro.
- [x] Isolamento: cartão, item e contagem de outra empresa respondem `404`.
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

Base comum: uma contagem completa com dois grupos de insumo (cartões A e B). A fixture `card_of` grava o cozinheiro como responsável do cartão A e o estoquista como responsável do cartão B, direto no banco.

**`tests/modules/stock_count/test_card_access_api.py`**

1. Cozinheiro: `GET /executions` traz a contagem com `cards` só com o cartão A, e não traz a contagem em que ele não tem cartão.
2. Cozinheiro: contagem em rascunho, concluída ou cancelada com cartão dele não aparece na lista; o detalhe responde `404`.
3. Cozinheiro: `GET /executions/{id}` de contagem sem cartão dele: `404 EXECUTION_NOT_FOUND`.
4. Cozinheiro: `GET /items` sem `group_id` traz só os itens do cartão A; com `group_id` do cartão B, `403 CARD_NOT_YOURS`.
5. Cozinheiro: `GET /items/{id}` de item do cartão B: `403 CARD_NOT_YOURS`.
6. Cozinheiro: `PATCH` de item do cartão A grava a medição; `PATCH` de item do cartão B, `403 CARD_NOT_YOURS`.
7. Cozinheiro: ler e desfazer etiqueta em item semipronto do cartão A funciona; no cartão B, `403`.
8. Cozinheiro: `GET /items/{id}/lots`, `/events`, `/result`, `/pendings`, `/report`, `POST /executions`, `/start`, `/cancel` e `/submit` da execução: `403 FORBIDDEN_ROLE`.
9. Estoquista: `PATCH` de item do cartão A (do cozinheiro): `403 CARD_NOT_YOURS`; do cartão B, grava.
10. Admin não responsável de cartão: `PATCH` de item do cartão A: `403 CARD_NOT_YOURS`.
11. Estoquista: `GET /executions/{id}` traz os dois cartões com `responsible`; `GET /items` traz os itens dos dois.
12. Contagem por itens (sem cartão): o responsável da execução mede; outro estoquista recebe `403 NOT_RESPONSIBLE` (regra de hoje); o cozinheiro recebe `404` no detalhe.
13. Item em dois cartões (contagem antiga por grupos de contagem com item compartilhado): só o responsável do primeiro cartão mede.
14. Isolamento: o cozinheiro da empresa B com cartão em contagem da empresa B não vê nem alcança a da empresa A (`404`).
15. Contagem aberta (`modality = open`): o cozinheiro recebe o item sem `expected`; o estoquista responsável recebe com `expected` (regra de hoje).
16. Rotas de grupos de contagem e de rotinas respondem `403` ao cozinheiro (guarda do router não mudou).

**`tests/modules/stock_count/test_card_submit_api.py`**

17. Cozinheiro envia o cartão A com todos os itens medidos: `200`, `submitted_at` e `submitted_by_name` gravados, rodadas dos itens de A em `submitted`, rodadas de B ainda abertas.
18. A execução continua `in_progress`, com `submitted_at` e `cut_at` nulos.
19. Envio com um item pendente: `422 ITEMS_PENDING` com o nome do item; nada gravado.
20. Item excluído não conta como pendente; cartão com todos os itens excluídos é enviado sem fechar rodada.
21. Reenvio do mesmo cartão: `200`, sem segundo evento e sem mudar `submitted_at`.
22. Estoquista tenta enviar o cartão A: `403 CARD_NOT_YOURS`.
23. Admin envia o cartão A no lugar do cozinheiro: `200`, `submitted_by_name` com o nome do admin.
24. Depois do envio, o cozinheiro não mede mais item do cartão A (`409 ITEM_NOT_EDITABLE`, rodada fechada) e ainda lê o cartão com `submitted_by_name`.
25. Cartão de outra execução ou de outra empresa: `404 CARD_NOT_FOUND`. Execução fora de `in_progress`: `409 EXECUTION_STATUS_INVALID`.
26. Movimento do livro entre a medição e o envio do cartão marca `moved_during_count` no item, como no envio da execução.
27. A trilha (`/events`, como admin) tem um evento `submitted` com `details.card` igual ao nome do cartão A.

**`tests/modules/stock_count/test_cook_responses.py`** (coleta todas as chaves do JSON, `keys_of`)

28. Lista do cozinheiro: nenhuma chave `responsible`, `routine`, `accuracy`, `progress`, `moved_count` nem `closing`.
29. Detalhe do cozinheiro: chaves de `CookExecutionOut` só; nenhum cartão com `id` do cartão B.
30. Itens do cozinheiro: nenhuma chave `expected` nem `other_executions`, mesmo com outra contagem aberta do mesmo insumo.
31. Resposta do envio do cartão ao cozinheiro: `CookExecutionOut`; ao admin, `ExecutionOut`.
32. Estoquista: `ExecutionOut` e `ItemOut` sem mudança de chaves (regressão).
