# Sales 27 — Confirmação de período repetido (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Backend (FastAPI) + migração |
| Dependências | [Sales 26](./SPEC-26-CLOSED-DAYS-SALES.md) (cadeia de migração e trava por empresa) |
| Bloqueia     | [Sales 28](./SPEC-28-WINDOW-SUMMARY-SALES.md), [Sales 29](./SPEC-29-FRONT-REVENUE-CLOSED-DAYS-OVERLAP-SALES.md), [Stock-Count 59](../../stock-count/completed/SPEC-59-LAST-SALES-DAY-STOCK-COUNT.md) (cadeia de migração) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) decisões **216** e **217**, 220, 227; fato F7; Vendas 24 do [acordo de vendas](../../../docs/sales/ACORDO.md) |

---

## 1. Objetivo

Guardar que o admin confirmou que dois lançamentos com dias em comum são **vendas diferentes** (salão e delivery, por exemplo). Enquanto o par não é confirmado, ele fica pendente. O bloqueio do CMV % por par pendente é da Sales 28: aqui nasce o dado.

## 2. Escopo

**Dentro do escopo**
- Tabela `sale_overlap_confirmations`, uma linha por par.
- Confirmar pares ao lançar (`POST /postings`) ou depois (`POST /postings/{id}/overlap-confirmation`).
- `pending_overlaps` no detalhe do lançamento e o total de sobreposições na conferência.

**Fora do escopo**
- Impedir o lançamento sobreposto: continua permitido (217).
- Desfazer uma confirmação: não pedido. O caminho é cancelar um dos lançamentos.
- Selo de pendência na lista do histórico: registrado como sugestão.

## 3. Arquivos afetados

Conferidos no código em 2026-12-30. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/database/model.py` | alterar | `SaleOverlapConfirmation` |
| `alembic/versions/<rev>_sales_create_overlap_confirmations.py` | criar | `down_revision` = revisão da Sales 26 |
| `src/modules/sales/database/repository.py` | alterar | §6.2 |
| `src/modules/sales/services/overlaps.py` | criar | §6.3 |
| `src/modules/sales/services/periods.py` | alterar | `overlap_out(posting)` sai de dentro de `find_overlaps`, para as duas telas usarem o mesmo formato |
| `src/modules/sales/services/confirming.py`, `review.py`, `history.py` | alterar | §6.4 e §6.5 |
| `src/modules/sales/schemas/postings.py`, `schemas/history.py` | alterar | §5 |
| `src/modules/sales/errors.py`, `router.py`, `README.md` | alterar | §4 |
| `tests/modules/sales/conftest.py` | alterar | `purge_sales` apaga as confirmações antes dos lançamentos |
| `tests/modules/sales/test_sales_overlap_confirmation_api.py`, `test_sales_overlap_concurrency.py` | criar | §10 |

`history.detail_out` também é usada por `reversing.reverse_posting`: a resposta do cancelamento ganha o campo sem outra mudança.

## 4. Contrato da API

Só admin.

**`POST /sales/postings`** aceita `overlap_confirmations`: ids dos lançamentos que a conferência mostrou e o admin declarou diferentes. Opcional, até 10. Em `/preview` o campo é aceito e ignorado (o corpo é o mesmo).

**`POST /sales/postings/{posting_id}/overlap-confirmation`** com `{"posting_ids": ["<uuid>"]}` (1 a 10). Resposta `200 SuccessResponse[PostingDetailOut]`, já sem os pares confirmados.

| Situação de um id | Resposta nas duas rotas |
|-------------------|-------------------------|
| Confirmado, da empresa, com dia em comum | Grava o par. Já gravado: aceita, sem segunda linha |
| Inexistente ou de outra empresa | `404 POSTING_NOT_FOUND`, nada gravado |
| Da empresa, mas cancelado | Ignorado: o par deixou de existir (D3) |
| Da empresa, confirmado, sem dia em comum; ou o próprio lançamento | `422 OVERLAP_INVALID`, nada gravado |

Na rota própria, `posting_id` cancelado responde `409 POSTING_ALREADY_REVERSED`, e inexistente ou de outra empresa, `404 POSTING_NOT_FOUND`.

**Saídas:**
- `PreviewOut.overlaps_total`: quantos lançamentos confirmados têm dia em comum. `overlaps` continua com no máximo 10.
- `PostingDetailOut.pending_overlaps`: até 10 lançamentos com par não confirmado, do mais novo para o mais velho; `pending_overlaps_total`: quantos são. Lançamento cancelado: lista vazia e zero.

## 5. Schemas

```python
# schemas/postings.py
OverlapIds = Annotated[list[uuid.UUID], Field(max_length=PERIOD_OVERLAPS_SHOWN)]


class PostingRequest(BaseModel):
    ...
    # The postings of the review the admin declared to be other sales (decision 217). A pair he did not see stays pending
    overlap_confirmations: OverlapIds = Field(default_factory=list)


class PreviewOut(BaseModel):
    ...
    overlaps_total: int  # `overlaps` shows up to PERIOD_OVERLAPS_SHOWN


# schemas/history.py
class OverlapConfirmationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    posting_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=PERIOD_OVERLAPS_SHOWN)]


class PostingDetailOut(PostingOut):
    reversal: PostingReversalOut | None
    pending_overlaps: list[OverlapOut]  # newest first, up to PERIOD_OVERLAPS_SHOWN
    pending_overlaps_total: int
```

## 6. Especificação técnica

### 6.1. Model e migração

```python
class SaleOverlapConfirmation(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Two postings with days in common that the admin declared to be different sales (decision 217). Insert only."""

    __tablename__ = "sale_overlap_confirmations"
    __table_args__ = (
        UniqueConstraint("posting_a_id", "posting_b_id", name="uq_sale_overlap_confirmations_pair"),
        CheckConstraint("posting_a_id < posting_b_id", name="pair_ordered"),
        Index("ix_sale_overlap_confirmations_posting_b", "posting_b_id"),
    )

    posting_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False)
    posting_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
```

`min(a, b)` e `max(a, b)` do Python dão a mesma ordem do `uuid` do Postgres (os dois comparam os 16 bytes do maior para o menor); o caso 04 confere.

### 6.2. Repository

```python
async def count_overlapping(session, *, company_id, period_start, period_end) -> int: ...

async def pending_overlaps(session, *, company_id, posting, limit) -> tuple[list[SalePosting], int]:
    """Confirmed postings with a day in common with `posting` and no confirmation of the pair, newest first."""

async def postings_by_ids(session, *, company_id, posting_ids) -> list[SalePosting]: ...

async def confirm_overlaps(session, *, company_id, actor_id, actor_name, pairs: list[tuple[uuid.UUID, uuid.UUID]]) -> None:
    """INSERT ... ON CONFLICT DO NOTHING: two clicks end with one row."""
```

Toda consulta filtra `company_id`, também na tabela de confirmações.

### 6.3. `services/overlaps.py`

```python
async def confirm_pairs(session, ctx, posting: SalePosting, posting_ids: Collection[uuid.UUID]) -> int:
    """Checks every id (§4) and records the pairs. Never commits. Returns how many pairs were asked for."""


async def confirm_overlap(session, ctx, posting_id, payload) -> PostingDetailOut:
    """The route: reads the posting, `confirm_pairs`, commit, log and the detail read again."""
```

- `ids = set(posting_ids)`; o próprio id → `overlap_invalid()`.
- `postings_by_ids`: faltou algum → `posting_not_found()`.
- Cancelados saem; dos que sobram, sem dia em comum → `overlap_invalid()`.
- Log `sales_overlap_confirmed` com `company_id`, `actor_id`, `posting_id`, `pairs`.

Sem trava de linha: a chave estrangeira já segura as duas linhas (`FOR KEY SHARE`). Se um dos lançamentos for cancelado ao mesmo tempo, sobra uma confirmação de um par que não conta mais, sem efeito.

### 6.4. Confirmação do lançamento

Em `confirm_posting`, dentro do `begin_nested` externo, depois de `add_posting`:

```python
        await overlaps.confirm_pairs(session, ctx, posting, request.overlap_confirmations)
```

Um erro desfaz tudo, inclusive o contador e as marcações da Sales 26. **O par que surgiu entre a conferência e a confirmação continua pendente** porque o servidor grava só os ids que vieram no corpo, nunca "todos os que se sobrepõem".

### 6.5. Conferência e detalhe

- `review.preview_posting`: `overlaps_total` por `count_overlapping`.
- `history.detail_out`: `pending_overlaps` só com `status = confirmed`.

Erro novo:

```python
def overlap_invalid() -> AppError:
    return _unprocessable("OVERLAP_INVALID", "Este lançamento não tem dias em comum com o outro.", "posting_ids")
```

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Id não sobreposto é recusado, não ignorado | Aceitar em silêncio gravaria uma declaração sem sentido (217: só pares de fato sobrepostos) |
| D2 | O corpo leva ids, não um "confirmo tudo" | É o que garante que o admin só confirma o que viu |
| D3 | Lançamento cancelado no meio é ignorado | Cancelar resolve o par. Recusar o lançamento por isso só atrapalharia |
| D4 | Limite de 10 por vez, com o total à parte | `PERIOD_OVERLAPS_SHOWN` já é o que a tela mostra. Os demais aparecem no detalhe depois dos primeiros confirmados |
| D5 | `OVERLAP_INVALID` soma-se aos códigos do acordo §4 | O acordo pede que o servidor só aceite pares válidos e não deu o código |
| D6 | Lançar de novo depois de cancelar pede nova confirmação | O par é outro lançamento |

## 8. Ajustes em outras specs

Ao concluir: nota na [Sales 05](./SPEC-05-REVIEW-SALES.md) (`overlaps_total`), na [Sales 06](./SPEC-06-CONFIRM-POSTING-SALES.md) (`overlap_confirmations`) e na [Sales 08](./SPEC-08-REVERSAL-HISTORY-SALES.md) (`pending_overlaps`). A nota na decisão 24 do acordo de vendas fica para a [Stock-Count 62](../../stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md).

## 9. Critérios de aceite

- [x] Lançar sobre período repetido continua permitido, com ou sem confirmação.
- [x] Só os pares enviados são gravados, com autor e data; os outros aparecem em `pending_overlaps` dos dois lançamentos.
- [x] Id de outra empresa responde `404` nas duas rotas e nada é gravado.
- [x] Cancelar um lançamento tira o par de `pending_overlaps` do outro.
- [x] Migração sobe do zero, uma head, `alembic check` limpo.
- [x] `TEST_DB=local uv run pytest` verde.

## 10. Casos de teste

`tests/modules/sales/test_sales_overlap_confirmation_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | A (9 a 15/11) e B (15 a 20/11) sem confirmar | `201`; cada um lista o outro em `pending_overlaps`, total 1 |
| 02 | B lançado com `overlap_confirmations = [A]` | Nenhum pendente nos dois; uma linha com autor |
| 03 | Confirmar depois, a partir de A; e a partir de B | Mesmo resultado, uma linha |
| 04 | 20 pares com ids aleatórios | Todos gravados (a ordem do Python bate com a do `CHECK`) |
| 05 | Repetir a confirmação | `200`, uma linha |
| 06 | Lançamento sem dia em comum; e o próprio id | `422 OVERLAP_INVALID`; ao lançar, nem o lançamento é gravado e o próximo código não pula |
| 07 | Id inexistente, junto com um válido | `404 POSTING_NOT_FOUND`; nem o par válido é gravado |
| 08 | Lançamento A cancelado entre a conferência e a confirmação de B | `201`, sem linha de confirmação |
| 09 | C surge depois da conferência de B, e B confirma só A | B tem C pendente, e C tem B |
| 10 | 12 lançamentos sobrepostos | Conferência com 10 e `overlaps_total = 12`; detalhe com 10 e total 12; depois de confirmar 10, sobram 2 |
| 11 | Lista com 11 ids; lista vazia na rota própria | `422 VALIDATION_ERROR` |
| 12 | Cancelar B (par pendente) | A sem pendência; B com lista vazia |
| 13 | Rota própria com `posting_id` cancelado | `409 POSTING_ALREADY_REVERSED` |
| 14 | Cancelar B (par confirmado) e lançar o mesmo período de novo | O novo lançamento tem A pendente |
| 15 | Estoquista e cozinheiro | `403` |
| 16 | Admin da B confirma par com `posting_id` da A; admin da A envia id da B | `404` nos dois; lançamento da B no mesmo período não entra em `pending_overlaps` da A |

`tests/modules/sales/test_sales_overlap_concurrency.py` (sessões e commits reais)

| # | Caso | Esperado |
|---|------|----------|
| 17 | Dois lançamentos do mesmo período ao mesmo tempo, com `next_code_number` pausando 0,2 s e o segundo enviado durante a pausa | Dois `201`; o par fica pendente nos dois |
| 18 | A mesma confirmação enviada duas vezes ao mesmo tempo, com `confirm_overlaps` pausando antes do `commit` do primeiro | Dois `200`, uma linha |
| 19 | Confirmação do par e cancelamento de um deles ao mesmo tempo, com o cancelamento pausado antes do `commit` | Nenhum deadlock nem `500`; no fim, sem pendência |
