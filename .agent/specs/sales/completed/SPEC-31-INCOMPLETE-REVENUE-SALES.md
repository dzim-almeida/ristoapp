# Sales 31 — Faturamento incompleto só vale depois de confirmado (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), com migração |
| Dependências | [Sales 30](./SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md) |
| Bloqueia     | [Sales 32](./SPEC-32-FRONT-READ-REVENUE-SALES.md), [Stock-Count 63](../../stock-count/completed/SPEC-63-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md), Sales 35 e 39 |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **234 a 238**, 269, P1 e P2; fatos F3, F4; decisões 218 e 221 do [acordo do CMV](../../../docs/sales/ACORDO-VENDAS-E-CMV.md) |

> **Revisão 1 (2026-12-31), implementação.** (1) `confirm_value` ficou em `services/value_confirmation.py`, e a regra pura em `missing_values.py`: o plano importa a regra, e o caso de uso precisa do detalhe, o que fecharia um ciclo de importação. (2) O `201` de `POST /postings` segue sem os campos novos, como diz a §5.2; o caso 02 confere `value_pending` pelo detalhe. (3) Arquivo de apoio a mais: `tests/modules/stock_count/test_cmv_revenue.py` monta o `SalesSummary` e ganhou `incomplete_value`. (4) O `downgrade` foi exercido em banco próprio (caso 25), não pela linha de comando. (5) A suíte completa fica para o fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

Quando só parte dos produtos tem valor, a soma deixa de valer como faturamento do período até o admin dizer que está certa. E o faturamento em R$ passa a sair no histórico.

## 2. Escopo

**Dentro do escopo:** contar os produtos sem valor; confirmar ao lançar ou depois; lembrar os produtos vendidos sem valor; lançamentos existentes; a leitura da contagem; faturamento na lista.

**Fora do escopo:** motivo no CMV (Stock-Count 63); telas (Sales 32); registro manual, que tem um total só (219).

## 3. Arquivos afetados

Conferidos em 2026-12-31. Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/sales/database/model.py` | alterar | Colunas da §5.1 |
| `alembic/versions/<rev>_sales_add_revenue_confirmation.py` | criar | §6.6 |
| `src/modules/sales/services/missing_values.py` | criar | §6.1 e §6.4 |
| `src/modules/sales/services/planning.py` | alterar | `Plan.missing` e `PlanProduct.value_unread` |
| `src/modules/sales/services/review.py`, `confirming.py`, `history.py`, `expected.py` | alterar | §6.2, §6.3, §6.5 |
| `src/modules/sales/database/repository.py` | alterar | `mark_sold_without_value` |
| `src/modules/sales/schemas/links.py`, `postings.py`, `history.py` | alterar | §5.2 |
| `src/modules/sales/router.py` | alterar | Rota nova |
| `src/modules/sales/README.md` | alterar | `missing_values` |
| `.agent/rules/backend-architecture.md` | alterar | Contrato do `sales`: `SalesSummary.incomplete_value` |
| `tests/modules/sales/test_sales_missing_values_api.py`, `test_sales_missing_values_migration.py` | criar | §10 |
| `tests/modules/sales/test_sales_expected.py` | alterar | §10 |

`SalesSummary` é construído só em `expected.py`; quem o lê é o `stock_count` (`cycle_sales.py`, `cmv.py`, `report.py`), por atributo: o campo novo não quebra nada. `tests/test_architecture.py` não muda, porque nenhum nome novo entra no `public.py`.

## 4. Contrato da API

Só admin. Empresa do `SecurityContext`.

### 4.1. `POST /postings/preview` e `POST /postings`

Corpo: `value_confirmed: bool = False` (só em arquivo; `true` no manual responde `422 VALIDATION_ERROR`). Cada linha aceita `value_unread: bool = False`. A conferência ignora `value_confirmed`, como faz com `overlap_confirmations`.

Resposta da conferência: `missing_value` (§5.2).

### 4.2. `POST /postings/{posting_id}/value-confirmation` (nova)

Sem corpo. `200` com `SuccessResponse[PostingDetailOut]`. Grava autor e hora.

| Situação | Resposta |
|----------|----------|
| Nada a confirmar (completo, manual, sem valor nenhum ou já confirmado) | `200` com o detalhe, sem mudar autor nem hora |
| Lançamento cancelado | `409 POSTING_ALREADY_REVERSED` |
| Inexistente ou de outra empresa | `404 POSTING_NOT_FOUND` |
| Estoquista ou cozinheiro | `403` |

### 4.3. Leituras

`PostingListOut` e `PostingDetailOut` ganham campos (§5.2). Nada sai.

## 5. Schemas

### 5.1. Banco

```python
# SalePosting
# Products without value nobody had accepted when the posting was made (decision 236). 0 = the revenue is whole
missing_value_products: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
value_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
value_confirmed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
value_confirmed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))

# SaleProductLink
# The admin said this product is sold without value (combo, giveaway): a blank value asks nothing (decision 236)
sold_without_value: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
```

Duas `CHECK` em `sale_postings`:

- `missing_value_valid`: `missing_value_products = 0 OR (missing_value_products > 0 AND source = 'file' AND total_revenue IS NOT NULL)`
- `value_confirmation_consistent`: as três `value_confirmed_*` nulas juntas ou preenchidas juntas, e preenchidas só com `missing_value_products > 0`.

Propriedade `value_pending`: `missing_value_products > 0 and value_confirmed_at is None`.

### 5.2. Pydantic

```python
class MissingProductOut(BaseModel):
    code: str
    name: str
    quantity: Decimal
    unread: bool  # the file has something there, and it is not a number


class MissingValueOut(BaseModel):
    count: int  # without value and not accepted before; 0 = nothing to confirm
    accepted: int  # without value, accepted in an earlier posting: only information
    products: list[MissingProductOut]  # up to 20, the unread first, then the larger quantity


# PreviewOut
missing_value: MissingValueOut
# PostingListOut
total_revenue: Decimal | None
value_pending: bool
# PostingDetailOut
missing_value_products: int
value_pending: bool
value_confirmed_at: datetime | None
value_confirmed_by_name: str | None
```

## 6. Especificação técnica

### 6.1. A regra (`services/missing_values.py`, pura)

```python
def missing_products(products: Sequence[PlanProduct], accepted: Collection[str]) -> Missing: ...
```

- **Sem valor:** `revenue is None`. Zero é valor (235).
- **Nenhum** produto com valor, ou soma zero: `count = 0`. O lançamento já é "sem valor", com aviso próprio (219).
- **Aceito antes:** ligação com `sold_without_value` e `value_unread` falso.
- `count` = sem valor, menos os aceitos. Produto em "Ignorar" conta igual aos outros (221).

`_file_products` já lê as ligações: `accepted` sai delas, sem consulta nova.

### 6.2. Confirmação (`confirm_posting`)

- `missing_value_products = count`. Com `value_confirmed` e `count > 0`, preenche as três colunas com o autor e o `confirmed_at`.
- Com `value_confirmed` e `count = 0`: nada a gravar, sem erro. Outra aba pode ter aceitado antes.
- Com `value_confirmed`, na mesma transação e depois de `add_products`: `mark_sold_without_value(company_id, keys)`, com as chaves sem valor e **não** `value_unread`. Não toca `target_kind`, ficha nem insumo.
- `upsert_link` continua sem mexer na marca: trocar a ficha de um produto não a apaga. `DELETE` da ligação apaga.
- `total_revenue` e `covered_revenue` continuam como hoje: a soma do que tem valor. O que muda é quando ela vale.

### 6.3. Leitura da contagem (`expected.py`)

`SalesSummary.incomplete_value: tuple[PostingRef, ...]`: lançamentos inteiros na janela com `value_pending`. `revenue` e `covered_revenue` são nulos com `without_value` **ou** `incomplete_value`. `items` não muda: o esperado só depende das quantidades. Não entra em `gaps`.

### 6.4. Confirmar depois

`confirm_value(session, ctx, posting_id)`: lê o lançamento com `for_update`, aplica a §4.2, grava, `commit`, registra `sales_value_confirmed` no log (ids, sem valores) e devolve o detalhe. **Não** marca as ligações: o lançamento não guarda quais produtos estavam ilegíveis.

### 6.5. Histórico

`total_revenue` sai do lançamento. O `revenue_percent` da lista não muda.

### 6.6. Migração

`sales: add revenue confirmation`. Colunas, `CHECK` e o preenchimento (237):

```sql
UPDATE sale_postings p SET missing_value_products = s.n
FROM (SELECT posting_id, count(*) AS n FROM sale_posting_products WHERE revenue IS NULL GROUP BY posting_id) s
WHERE s.posting_id = p.id AND p.source = 'file' AND p.total_revenue IS NOT NULL
```

O preenchimento vem **antes** de criar a `CHECK`. `down_revision` = a migração da Sales 30. O `downgrade` perde as confirmações.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A contagem fica gravada no lançamento, não recalculada | O que estava aceito no dia não muda se a ligação for desfeita depois |
| D2 | A marca fica na ligação, não numa tabela | Todo produto lançado tem ligação, e ela já é por empresa e código |
| D3 | O servidor conta de novo no `POST /postings` | O número da tela não é prova; as linhas são do cliente, como no resto (ADR-002) |
| D4 | Confirmar depois de confirmado responde `200` | O duplo clique e a segunda aba não são erro |
| D5 | Não lançar uma linha errada continua sendo papel do admin | A tela lista os produtos; o sistema não impede (234) |

## 8. Ajustes em outras specs e testes

Notas já aplicadas: Sales [05](./SPEC-05-REVIEW-SALES.md), [06](./SPEC-06-CONFIRM-POSTING-SALES.md), [08](./SPEC-08-REVERSAL-HISTORY-SALES.md) e [28](./SPEC-28-WINDOW-SUMMARY-SALES.md).

Testes que comparam a resposta inteira da conferência, da lista ou do detalhe ganham as chaves. Os que lançam arquivo com parte sem valor e leem `revenue` em `test_sales_expected.py` passam a confirmar.

**Conflito previsto com a `feat/dashboard`:** `confirming.py` e `model.py` (ver o [roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §1.1).

## 9. Critérios de aceite

- [x] Nenhuma soma parcial chega à contagem sem autor e hora de confirmação.
- [x] Com os 15 produtos do rodízio aceitos uma vez, o relatório seguinte não pede nada.
- [x] O faturamento e a cobertura gravados nos lançamentos existentes não mudam na migração.
- [x] Corpo sem os campos novos responde como hoje.
- [x] `alembic upgrade head` e `check` limpos; suíte inteira verde com `TEST_DB=local`. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

`test_sales_missing_values_api.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | 3 produtos, 1 sem valor: conferência | `count=1`, o produto na lista |
| 02 | Lançar sem `value_confirmed` | `201`, `value_pending=true`, faturamento parcial gravado |
| 03 | Lançar com `value_confirmed` | Autor, hora e `value_pending=false`; ligação marcada |
| 04 | Segundo arquivo com o mesmo produto em branco | `count=0`, `accepted=1`, sem pendência |
| 05 | O mesmo produto com `value_unread` | `count=1`: a marca não vale |
| 06 | Produto novo sem valor junto do aceito | `count=1`, só o novo |
| 07 | Valor `0.00` e valor R$ 0,01 | Não contam |
| 08 | Produto ignorado sem valor | Conta |
| 09 | Nenhum produto com valor | `count=0`; `total_revenue` nulo |
| 10 | Desfazer a ligação e ligar de novo | Volta a perguntar |
| 11 | Trocar a ficha da ligação | A marca fica |
| 12 | `value_confirmed` no registro manual | `422 VALIDATION_ERROR` |
| 13 | Confirmar depois, duas vezes, por dois admins | `200` nas duas; autor é o primeiro |
| 14 | Confirmar lançamento completo e cancelado | `200` sem mudança; `409` |
| 15 | Confirmar lançamento de outra empresa | `404`; nada muda |
| 16 | Produto de mesmo código aceito na empresa A, arquivo da B | A B pergunta |
| 17 | Estoquista e cozinheiro nas três rotas | `403` |
| 18 | Confirmar e cancelar ao mesmo tempo (duas sessões, pausa num ponto conhecido) | Um dos dois espera; nunca cancelado com confirmação posterior |
| 19 | Falha depois de marcar as ligações | Nada gravado |
| 20 | Lista e detalhe | `total_revenue` e `value_pending`; manual sem valor: nulo e `false` |

`test_sales_expected.py`

| # | Caso | Esperado |
|---|------|----------|
| 21 | Janela com um lançamento pendente | `revenue` nulo, `incomplete_value` com ele, `items` preenchido, `gaps` vazio |
| 22 | Depois de confirmar | Faturamento somado |
| 23 | Pendente cancelado e outro no lugar | Só o outro conta |

`test_sales_missing_values_migration.py` (banco próprio)

| # | Caso | Esperado |
|---|------|----------|
| 24 | Arquivo com 2 sem valor; arquivo completo; arquivo sem nenhum valor; manual | 2; 0; 0; 0. Faturamento igual |
| 25 | `downgrade` | Colunas e `CHECK` saem; lançamentos ficam |
