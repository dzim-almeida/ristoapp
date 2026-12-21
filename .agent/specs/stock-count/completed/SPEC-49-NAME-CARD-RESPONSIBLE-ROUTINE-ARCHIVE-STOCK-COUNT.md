# Stock-Count 49 — Nome da contagem, responsável por cartão e rotina arquivada (dados)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-21) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Stock-Count 38](./SPEC-38-CMV-COMPLETE-COUNT-BY-GROUP-STOCK-COUNT.md) (concluída: o cartão pode vir de um grupo de insumo) |
| Bloqueia     | Stock-Count 50 (cozinheiro e envio por cartão), 51 (finalização, recontagem e reatribuição por cartão), 52 (abertura por grupo de insumo), 53 (arquivo de rotinas) |
| Referência   | [Acordo da remodelagem](../../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) decisões **184**, **188**, **189**, **201** e **202**, Pr3 e Pr4, §4 e §5 (ordem 1); [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.1, §2.3 (itens 1 e 5), §2.5 e §5.3. Sem frame (design dispensado, decisão 203) |

> **Revisão (2026-12-21) — Stock-Count 51:** a D4 (`reassign` leva os cartões não enviados) sai: cada cartão tem a própria reatribuição e a recontagem reatribui só o cartão do item. Ver [Stock-Count 51](./SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md).

---

## 1. Objetivo

Preparar os dados da remodelagem sem mudar ainda quem faz o quê na contagem:

1. **Nome da contagem** (188): coluna `name` na execução, exigida pela API em toda contagem nova aberta por pedido (avulsa, corretiva e tardia), e exibida com a regra "nome, senão `CT-NNNN`" montada no servidor (ADR-004 §2.5).
2. **Responsável por cartão** (189): o cartão (`StockCountExecutionGroup`) ganha responsável e as colunas de envio. Nesta spec o responsável do cartão só é **gravado e mostrado**. Quem mede, envia e finaliza continua como hoje até as Stock-Count 50 e 51.
3. **Rotina arquivada** (184): coluna `archived_at` anulável na rotina, com `status` ainda `active` ou `paused` (ADR-004 §2.1, mecanismo aprovado pelo usuário). Só a coluna. O uso (rota de arquivo, sair da agenda e dos menus) é da Stock-Count 53.

Uma migração aditiva entrega as três colunas juntas (ADR-004 §5.2: nenhuma apaga ou reescreve dado).

## 2. Escopo

**Dentro do escopo**
- Colunas novas: `stock_count_executions.name`; `stock_count_execution_groups.responsible_id`, `responsible_name`, `submitted_at`, `submitted_by`, `submitted_by_name`; `stock_count_routines.archived_at`. CHECKs de coerência.
- Migração Alembic (skill `migration`) com o preenchimento do responsável nos cartões das contagens **abertas** (§6.8, pergunta P2).
- `name` obrigatório em `POST /stock-count/executions`, `POST /stock-count/executions/{id}/corrections` e `POST /stock-count/executions/{id}/late-counts`.
- `name` e `display_name` na saída da execução (lista e detalhe); a busca da lista passa a procurar também no nome.
- O cartão novo nasce com o responsável da execução. Reatribuir a execução (rota `assign` e recontagem com outro responsável) leva junto o responsável dos cartões ainda não enviados (§6.6, provisório até a Stock-Count 51).
- Cada cartão no detalhe da execução mostra o responsável e o envio.

**Fora do escopo**
- Cozinheiro no módulo, acesso por cartão no serviço, respostas por papel e envio por cartão: **Stock-Count 50** (190 a 192, 194). Nesta spec o cartão é sempre de um admin ou estoquista, como o responsável da execução hoje (`RESPONSIBLE_ROLES`).
- Finalização pelo admin, recontagem e reatribuição por cartão (rota `cards/{id}/assign`): **Stock-Count 51** (193, 195, 196). O corte na finalização (204) entra junto com a finalização.
- Escolha do responsável de cada cartão na abertura (199), parcial por grupo de insumo e item único, e contagem sem cartão: **Stock-Count 52** (186, 187, 198, 199). Até lá, contagem por itens ou categorias continua sem cartão, como hoje (`composition.py`, `_from_ids`).
- Uso de `archived_at` (rota de arquivo, sair da agenda, da geração de ocorrências, dos menus) e remoção das rotas de grupos de contagem: **Stock-Count 53** (184, 185).
- Ocorrência de rotina (`POST /routines/{id}/occurrences` e o dia cancelado) **não** pede nome: a rota sai de uso na Stock-Count 52 (187). A execução que ela cria fica com `name` nulo e mostra `CT-NNNN`, como as antigas.
- Telas: o frontend atual não envia `name` e para de criar contagem depois desta spec. A tela "Nova Contagem" com o nome é da spec de frontend da série (§7, D7).
- Mensagens de limitação (decisão 8 do acordo da remodelagem): spec de frontend.

## 3. Arquivos afetados

Conferidos no código em 2026-12-20 (branch `feat/stock-count-remodel`, cabeça do Alembic `7d6ec646cf40`).

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/constants.py` | alterar | `COUNT_NAME_MAX_LENGTH = 80` (§6.1) |
| `backend/src/modules/stock_count/database/model/executions.py` | alterar | `StockCountExecution.name` e `display_name`; colunas e CHECKs do cartão em `StockCountExecutionGroup` (§6.2) |
| `backend/src/modules/stock_count/database/model/routines.py` | alterar | `StockCountRoutine.archived_at` (§6.3) |
| `backend/alembic/versions/<rev>_stock_count_add_name_card_responsible_archive.py` | criar | Migração aditiva com o preenchimento da §6.8; `down_revision = "7d6ec646cf40"` |
| `backend/src/modules/stock_count/schemas/executions.py` | alterar | `CountName`; `name` em `CreateExecutionRequest`; `name` e `display_name` em `ExecutionListOut`; `responsible`, `submitted_at` e `submitted_by_name` em `GroupProgressOut` (§5) |
| `backend/src/modules/stock_count/schemas/results.py` | alterar | `name` em `CorrectionRequest` e `LateCountRequest` (§5) |
| `backend/src/modules/stock_count/services/executions/ad_hoc.py` | alterar | Grava `name` (§6.4) |
| `backend/src/modules/stock_count/services/executions/writing.py` | alterar | `freeze` grava o responsável no cartão (§6.5) |
| `backend/src/modules/stock_count/services/executions/life_cycle.py` | alterar | `reassign` leva o responsável aos cartões não enviados (§6.6) |
| `backend/src/modules/stock_count/services/executions/reading.py` | alterar | `name`, `display_name` e os campos do cartão na saída (§6.7) |
| `backend/src/modules/stock_count/services/validation.py` | alterar | `create_correction` repassa `name` (§6.4) |
| `backend/src/modules/stock_count/services/closings.py` | alterar | `create_late_count` repassa `name` (§6.4) |
| `backend/src/modules/stock_count/database/repository/executions.py` | alterar | Busca da lista inclui `name`; `cards_of_execution` para o `reassign` (§6.6 e §6.7) |
| `backend/src/modules/stock_count/README.md` | alterar | Frase do propósito: nome da contagem e responsável por cartão (sem arquivo novo no primeiro nível) |
| `backend/tests/modules/stock_count/conftest.py` | alterar | `start_count` envia `name` por padrão; `make_execution` aceita `name` |
| `backend/tests/modules/stock_count/cycle_world.py` | alterar | Os atalhos que abrem contagem pela API enviam `name` (`close_at`, `partial_at`, `late_at_book`) |
| `backend/tests/modules/stock_count/test_count_name_card_responsible_api.py` | criar | Casos 01 a 14 |
| `backend/tests/modules/stock_count/test_stock_count_models.py` | alterar | Casos 15 a 17 |
| `backend/tests/modules/stock_count/test_remodel_migration.py` | criar | Casos 18 e 19 |
| Testes que abrem contagem pela API sem `name` (§8) | alterar | Acrescentar `"name"` ao corpo |

**Sem mudança:** `routers/` (as rotas e os `response_model` são os mesmos), `dependencies.py`, `services/access.py`, `services/measurements.py`, `services/recount.py` (chama `reassign`, que muda por dentro), `services/executions/occurrences.py`, `public.py`, `alembic/env.py` (nenhum model novo), `docker-compose.yml`.

## 4. Contrato da API

Só mudanças aditivas, mais o campo obrigatório na criação.

| Rota | Mudança | Quem (sem mudança) |
|------|---------|--------------------|
| `POST /stock-count/executions` | Corpo exige `name` (§5). Sem ele, ou vazio depois de aparar, ou com mais de 80 caracteres: `422 VALIDATION_ERROR` com um item em `details` de `field = "name"` | Admin e estoquista |
| `POST /stock-count/executions/{id}/corrections` | Corpo exige `name`. Mesmo erro | Admin |
| `POST /stock-count/executions/{id}/late-counts` | Corpo exige `name`. Mesmo erro | Admin |
| `GET /stock-count/executions` | Cada linha ganha `name` (nulo nas antigas e nas de ocorrência) e `display_name` (`name` ou `CT-NNNN`). `search` também procura no nome | Admin e estoquista |
| `GET /stock-count/executions/{id}` e toda rota que devolve `ExecutionOut` | Os mesmos dois campos; cada item de `groups` ganha `responsible` (`{id, name}` ou nulo), `submitted_at` e `submitted_by_name` (nulos nesta spec) | Admin e estoquista |
| `POST /stock-count/executions/preview` | Sem mudança: a prévia não grava nada e não pede nome | — |
| `POST /stock-count/routines/{id}/occurrences` | Sem mudança no corpo; a execução nasce com `name` nulo | — |

**Exemplo** (`POST /stock-count/executions`):

```json
{ "name": "Câmara fria — sexta", "scope": "all", "start": true }
```

Resposta (trecho):

```json
{
  "data": {
    "id": "8b0c…",
    "code": "CT-0042",
    "name": "Câmara fria — sexta",
    "display_name": "Câmara fria — sexta",
    "groups": [
      { "id": "c1d2…", "name": "Hortifruti", "position": 0, "total": 12, "counted": 0, "excluded": 0,
        "responsible": { "id": "5e6f…", "name": "Estoquista Exemplo" }, "submitted_at": null, "submitted_by_name": null }
    ]
  }
}
```

**Códigos de erro.** Os códigos preliminares `COUNT_NAME_REQUIRED` e `COUNT_NAME_TOO_LONG` do acordo §4 **não** são criados: o nome é validado pelo schema e responde `VALIDATION_ERROR`, como o nome da rotina (`RoutineName`) e do grupo (`GroupName`), conforme `rules/api-contract.md` §5 ("O FastAPI gera `VALIDATION_ERROR` sozinho"). Pergunta P3. Nenhum erro novo nesta spec; `CARD_NOT_YOURS`, `CARD_NOT_SUBMITTED`, `COUNT_NOT_ALL_CARDS_SENT` e `CARD_RESPONSIBLE_REQUIRED` entram nas specs 50 a 52.

## 5. Schemas

```python
# schemas/executions.py
CountName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=COUNT_NAME_MAX_LENGTH)
]  # decision 188: free text, not unique, no default


class CreateExecutionRequest(SelectionBody):
    name: CountName
    responsible_id: uuid.UUID | None = None  # admin only; default: the caller
    modality: Modality | None = None
    instructions: Instructions = None
    start: bool = False


class ExecutionListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str | None  # null for counts created before Stock-Count 49 and for routine occurrences
    display_name: str  # the name, else the code (ADR-004 §2.5)
    ...  # the other fields stay as they are


class GroupProgressOut(BaseModel):  # the card (decision 189)
    id: uuid.UUID
    name: str
    position: int
    total: int
    counted: int
    excluded: int
    responsible: RefOut | None  # null on cards frozen before Stock-Count 49 (decision 201)
    submitted_at: datetime | None  # written by the card submission (Stock-Count 50)
    submitted_by_name: str | None
```

```python
# schemas/results.py: CorrectionRequest and LateCountRequest
    name: CountName  # first field; the rest stays as it is
```

`CountName` é importado de `schemas/executions.py` em `schemas/results.py` (já importa `Instructions` de lá).

## 6. Especificação técnica

### 6.1. `constants.py`

```python
COUNT_NAME_MAX_LENGTH = 80  # the name of a count (remodeling decision 188); routines and groups keep 120
```

### 6.2. `database/model/executions.py`

`StockCountExecution`:

```python
    # Required by the API on every new count (decision 188); null on older counts and routine occurrences
    name: Mapped[str | None] = mapped_column(String(COUNT_NAME_MAX_LENGTH))

    @property
    def display_name(self) -> str:
        """The name, else the code (ADR-004 §2.5): the one rule every response uses."""
        return self.name or self.code
```

`__table_args__` ganha `CheckConstraint("name IS NULL OR btrim(name) <> ''", name="name_not_blank")`. O nome continua sem unicidade e sem índice (188). A busca usa o padrão `contains` que a lista já usa em `routine_name`.

`StockCountExecutionGroup` (o cartão):

```python
    # The card's responsible (decision 189): only they measure it from Stock-Count 50 on.
    # Null on cards frozen before Stock-Count 49 that were closed by then (decision 201)
    responsible_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    responsible_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    # The card submission (decision 194), written from Stock-Count 50 on
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    submitted_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
```

CHECKs novos:

```python
        CheckConstraint("(responsible_id IS NULL) = (responsible_name IS NULL)", name="responsible_pair"),
        CheckConstraint(
            "(submitted_at IS NULL) = (submitted_by IS NULL) AND (submitted_at IS NULL) = (submitted_by_name IS NULL)",
            name="submitted_triple",
        ),
        CheckConstraint("submitted_at IS NULL OR responsible_id IS NOT NULL", name="submitted_has_responsible"),
```

`submitted_by` acompanha `validated_by`, `cancelled_by` e `reversed_by` da execução (o id para auditoria, o nome copiado para exibição). A ADR-004 §2.3 lista só `submitted_at` e `submitted_by_name`; o id é a decisão D3 desta spec. O docstring da classe passa a dizer "the card".

### 6.3. `database/model/routines.py`

```python
    # Archived and forgotten (remodeling decision 184; ADR-004 §2.1): the status stays active or paused.
    # Read from Stock-Count 53 on; reverting is `archived_at = NULL`, with no planned restore
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

O CHECK `status_valid` e o enum `RoutineStatus` não mudam. `RoutineOut` não ganha o campo nesta spec (Stock-Count 53 decide a saída junto com a rota).

### 6.4. Criação com nome (`ad_hoc.py`, `validation.py`, `closings.py`)

- `create_ad_hoc` grava `name=body.name` no `StockCountExecution(...)`. O resto não muda.
- `create_correction` e `create_late_count` montam o `CreateExecutionRequest` com `name=body.name`.
- `start_occurrence` e `cancel_occurrence` não mudam (`name` fica nulo, §2).
- O log `stock_count_execution_created` não leva o nome (texto livre do usuário fora dos logs).

### 6.5. Cartão com responsável (`writing.py`, `freeze`)

Cada `StockCountExecutionGroup` nasce com `responsible_id=execution.responsible_id` e `responsible_name=execution.responsible_name`. Vale para todas as origens que congelam grupos (avulsa por grupos, completa, ocorrência de rotina). A escolha por cartão na abertura é da Stock-Count 52 (199).

### 6.6. Reatribuição leva os cartões (`life_cycle.py`, `reassign`)

Provisório até a Stock-Count 51, que troca a reatribuição da execução pela do cartão (195, 196). Hoje o responsável da execução decide a medição (`access.require_responsible`). Sem levar os cartões juntos, o detalhe mostraria um responsável de cartão que não pode medir.

```python
async def reassign(...):
    name = await responsible_name(session, ctx, responsible_id, invalid=invalid)
    if responsible_id == execution.responsible_id:
        return
    previous = execution.responsible_name
    execution.responsible_id, execution.responsible_name = responsible_id, name
    for card in await repository.cards_of_execution(session, company_id=ctx.company_id, execution_id=execution.id):
        if card.submitted_at is None:  # a submitted card keeps who sent it (always true until Stock-Count 50)
            card.responsible_id, card.responsible_name = responsible_id, name
    await record_event(...)  # one `assigned` event, as today
```

`repository.cards_of_execution(session, *, company_id, execution_id) -> list[StockCountExecutionGroup]`, em ordem de `position`, filtrado por `company_id`. A recontagem com outro responsável (`recount.py`) passa por `reassign` e herda o comportamento sem mudança no arquivo.

### 6.7. Saída (`reading.py`, `repository/executions.py`)

- `_fields` (o dicionário da linha) ganha `"name": execution.name` e `"display_name": execution.display_name`.
- `execution_out` monta cada `GroupProgressOut` com `responsible=RefOut(id=group.responsible_id, name=group.responsible_name) if group.responsible_id else None`, `submitted_at=group.submitted_at` e `submitted_by_name=group.submitted_by_name`.
- A busca da lista (`search`) procura também em `StockCountExecution.name`, com o mesmo `plain(...).ilike(pattern)` de `routine_name`. O comentário de `ListExecutionsQuery.search` passa a "code, name, routine name, group name or item name".

### 6.8. Migração

Gerada com `uv run alembic revision --autogenerate -m "stock_count add name card responsible archive"` e revisada à mão (skill `migration`). `down_revision = "7d6ec646cf40"`.

`upgrade`:
1. `stock_count_executions`: coluna `name VARCHAR(80) NULL` e o CHECK `ck_stock_count_executions_name_not_blank`.
2. `stock_count_execution_groups`: as cinco colunas anuláveis, as duas FKs para `users.id` (`RESTRICT`) e os três CHECKs.
3. `stock_count_routines`: coluna `archived_at TIMESTAMPTZ NULL`.
4. **Preenchimento dos cartões das contagens abertas** (pergunta P2): um `UPDATE` com `WHERE`, sem apagar nada:

```sql
UPDATE stock_count_execution_groups AS card
SET responsible_id = execution.responsible_id, responsible_name = execution.responsible_name
FROM stock_count_executions AS execution
WHERE card.execution_id = execution.id
  AND execution.status IN ('draft', 'in_progress', 'awaiting_validation')
```

Contagens concluídas e canceladas ficam com o cartão sem responsável (201). Nenhum `name` é preenchido (Pr3).

`downgrade`: remove CHECKs, FKs e colunas na ordem inversa. Apaga os nomes e os responsáveis gravados nos cartões; a pergunta do `AGENT.md` §6.2 vale antes de rodá-lo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma migração para as três colunas, nesta spec | A suíte cria o schema com `alembic upgrade head` (`tests/conftest.py`, skill `migration` §1): model sem migração quebra todos os testes. A ADR-004 §5.2 fala em "três migrações, cada uma numa spec própria"; aqui a série é uma spec só de dados para as três (pergunta P1) |
| D2 | `display_name` calculado no model e devolvido pela API, com `name` cru ao lado | ADR-004 §2.5: a regra mora no servidor, não em cada tela. `name` cru deixa a tela saber se a contagem é antiga |
| D3 | `submitted_by` (id) além de `submitted_by_name` | Padrão do módulo (`validated_by`, `cancelled_by`, `reversed_by`); permite auditoria sem depender do nome copiado |
| D4 | O cartão nasce com o responsável da execução, e `reassign` leva junto os cartões não enviados | Mantém o cartão coerente com quem mede hoje até as Stock-Count 50 a 52. Cada cartão novo tem responsável desde já |
| D5 | Ocorrência de rotina fica com `name` nulo | A rota sai de uso na Stock-Count 52 (187). Copiar o nome da rotina (até 120 caracteres) violaria o limite de 80 |
| D6 | `archived_at` só no model e na migração; nenhuma leitura nesta spec | O §5 do acordo põe o arquivo de rotinas na Stock-Count 53. Agrupar a coluna aqui deixa uma migração só para a série de dados |
| D7 | O frontend atual deixa de criar contagem até a spec de frontend da série | Aceito pelo usuário na série (uma branch, um PR no fim, `AGENT.md` §7): a `develop` só recebe o conjunto. Registrado no CHANGELOG ao concluir |
| D8 | Nome validado pelo schema (`VALIDATION_ERROR`), sem `COUNT_NAME_REQUIRED` nem `COUNT_NAME_TOO_LONG` | Mesmo padrão de `RoutineName` e `GroupName`; `api-contract` §5. Pergunta P3 |

## 8. Ajustes em outras specs e testes existentes

**Testes que a mudança quebra** (abrem contagem pela API sem `name`; conferido com `grep` em `backend/tests/` em 2026-12-20). Ação em todos: acrescentar `"name": "Contagem de teste"` (ou um nome que o teste use) ao corpo, ou passar pelo `start_count`, que passa a enviar um nome padrão.

| Arquivo | Chamadas |
|---------|----------|
| `tests/modules/stock_count/conftest.py` (`start_count`) | 1 (o helper; cobre os 28 arquivos que o usam) |
| `tests/modules/stock_count/cycle_world.py` | os atalhos que abrem contagem e a tardia |
| `test_executions_api.py` | 11 |
| `test_closings_api.py` | 11 (inclui `late-counts`) |
| `test_occurrences_api.py` | 5 (só as que chamam `POST /executions`; as ocorrências não mudam) |
| `test_cmv_complete_count_api.py` | 2 |
| `test_measurements_api.py`, `test_review_api.py` (inclui `corrections`), `test_submit_api.py` | 2 cada |
| `test_validation_api/test_validation_result.py` (`corrections` com `json={}`) | 2 |
| `test_all_items_routines_api.py` | 1 |

Nenhum teste fora de `tests/modules/stock_count/` abre contagem pela API. Testes que comparam o dicionário inteiro de `ExecutionOut` ou de um item de `groups` (se houver) ganham os campos novos.

**Notas de revisão a aplicar ao concluir:**
- [ACORDO](../../../docs/stock-count/ACORDO.md), decisão 12: nota "por cartão a partir da Stock-Count 51; nesta spec o cartão acompanha a execução" (ADR-004 §9).
- [Stock-Count 04](./SPEC-04-EXECUTION-LIFECYCLE-STOCK-COUNT.md): revisão com o `name` no corpo de criação e na saída.
- [Stock-Count 29](./SPEC-29-CLOSING-CYCLES-STOCK-COUNT.md) e [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (ou a spec dona de `corrections`): revisão com o `name` em `late-counts` e `corrections`.
- [ADR-004](../../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md) §5.2: "três migrações" vira "uma migração de dados na Stock-Count 49" (se P1 for aprovada); §2.1 e §8 Q1: mecanismo aprovado (`archived_at`); status da ADR.

## 9. Critérios de aceite

- [x] `POST /executions`, `/corrections` e `/late-counts` sem `name`, com `name` só de espaços ou com 81 caracteres respondem `422 VALIDATION_ERROR` com um item em `details` de `field = "name"`, e nada é gravado.
- [x] O nome é gravado aparado; 80 caracteres passam; dois nomes iguais na mesma empresa passam.
- [x] Lista e detalhe trazem `name` e `display_name`; contagem antiga e de ocorrência trazem `name: null` e `display_name: "CT-NNNN"`.
- [x] `search` acha a contagem pelo nome, sem achar a de outra empresa.
- [x] Todo cartão criado depois desta spec tem `responsible` igual ao responsável da execução; `submitted_at` e `submitted_by_name` nulos.
- [x] Reatribuir a execução (rota `assign` ou recontagem com outro responsável) troca o responsável de todos os cartões não enviados, com um só evento `assigned`.
- [x] Os CHECKs recusam par incompleto de responsável, envio incompleto, envio sem responsável e nome em branco.
- [x] `uv run alembic upgrade head` e `uv run alembic check` sem diferença; a migração preenche só os cartões das contagens abertas e não preenche nome.
- [x] Quem mede, inicia, envia, cancela e valida continua igual (nenhum teste de acesso existente muda de resultado).
- [x] Suíte completa do backend (`TEST_DB=local uv run pytest`) verde.

## 10. Casos de teste

**`tests/modules/stock_count/test_count_name_card_responsible_api.py`**

1. `POST /executions` com `name` "  Câmara fria  " grava e devolve "Câmara fria" em `name` e `display_name`.
2. `POST /executions` sem `name`: `422 VALIDATION_ERROR`, com `details[].field = "name"`; nenhuma execução nova e o contador `CT` não avança.
3. `name` só com espaços: `422`, com `details[].field = "name"`.
4. `name` com 80 caracteres passa; com 81, `422`.
5. Dois `POST` com o mesmo nome na mesma empresa: os dois criam (sem unicidade).
6. O estoquista cria a própria contagem com nome (o papel não muda a regra do nome).
7. `POST /executions/{id}/corrections` exige `name` (422 sem ele) e grava o nome na corretiva.
8. `POST /executions/{id}/late-counts` exige `name` (422 sem ele) e grava o nome na tardia.
9. Ocorrência de rotina (`POST /routines/{id}/occurrences`) cria sem nome: `name: null`, `display_name` igual a `code`.
10. Execução antiga (`make_execution` sem `name`): lista e detalhe com `name: null` e `display_name: "CT-NNNN"`.
11. `GET /executions?search=câmara` acha pelo nome (sem acento e sem caixa, como a busca de hoje); a contagem de mesmo nome da empresa B não aparece.
12. Contagem completa com dois grupos de insumo: os dois cartões trazem `responsible` igual ao da execução, `submitted_at` e `submitted_by_name` nulos.
13. `POST /executions/{id}/assign` para outro estoquista troca o responsável dos dois cartões e grava **um** evento `assigned`; reatribuir ao mesmo responsável não muda nada nem grava evento.
14. Recontagem com outro responsável (`request_recount` com `responsible_id`) troca o responsável dos cartões da execução.

**`tests/modules/stock_count/test_stock_count_models.py`**

15. CHECK `name_not_blank`: `name = '   '` é recusado; `NULL` passa.
16. CHECK `responsible_pair`: `responsible_id` sem `responsible_name` (e o inverso) é recusado.
17. CHECKs `submitted_triple` e `submitted_has_responsible`: envio com um dos três campos faltando é recusado; envio em cartão sem responsável é recusado.

**`tests/modules/stock_count/test_remodel_migration.py`** (banco de rascunho próprio, só `TEST_DB=local`, no padrão de `test_cmv_groups_migration.py`)

18. Com uma contagem em andamento e uma concluída, cada uma com um cartão, o `upgrade` preenche o responsável só no cartão da contagem em andamento; nenhum `name` é preenchido; `archived_at` nulo nas rotinas existentes.
19. `downgrade -1` seguido de `upgrade` volta ao mesmo schema, sem erro (o teste roda no banco de rascunho dele; o `downgrade` no banco local de desenvolvimento segue a pergunta do `AGENT.md` §6.2).
