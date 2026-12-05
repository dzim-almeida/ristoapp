# Sales 08 — Estorno do lançamento e histórico de Vendas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 06, Transactions 18 |
| Bloqueia     | Sales 10, Sales 15 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 8, 23, 32 e 34; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); Figma "Histórico de Vendas" (`640:2`), "Resultado do Lançamento" (`654:2`) e "Estornar Lançamento - Diálogo" (`654:419`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** o cancelamento pede só a justificativa, sem senha, e não toca no livro-razão; histórico, cartões e resultado sem estoque nem divergência (Sales 20).

> **Revisão 1 (2026-11-19) — implementação:** (1) **Senha vazia ou longa demais:** o §5 declarava `password` com `min_length=1` e `max_length`, o que daria `VALIDATION_ERROR`, mas o caso 20 e o critério de aceite pedem `INVALID_PASSWORD` nos três. Venceu o caso: o schema aceita qualquer texto e o serviço confere o tamanho antes do Argon2 (senha acima de 128 nunca chega ao hash). (2) A busca casa o código ("VD-2026-004", "2026-004", sem caixa) e o nome do arquivo sem acento, com `translate` no banco e o termo normalizado por `normalize_name`. (3) `items_with_shortfall` é 0 para lançamento estornado (as linhas canceladas não contam). (4) Concorrência: o caso 34 (estorno × resolução) foi provado falhando sem a trava das linhas antes dos insumos; o caso 33 continua passando sem a trava do lançamento, porque a trava das linhas e o `SaleReversalConflictError` (índice único do estorno, Transactions 18) também barram o segundo estorno. (5) O caso 32 usa um segundo admin com senha real (o Admin A das fixtures não tem hash Argon2). (6) Fora da lista: `schemas/history.py` (os schemas do §5), `tests/modules/sales/conftest.py` sem mudança.

> **Revisão 2 (2026-11-19) — revisão de código:** a busca do histórico escapa `%` e `_` (`escape_like`, como os outros módulos): buscar "%" não traz mais tudo. Teste novo em `test_sales_history_api.py`.

> **Revisão 4 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** no caso 29, o estorno do lançamento passa a contar uma vez em `reversals_count` (Transactions 03, Revisão 4).

---

## 1. Objetivo

1. **Histórico** (`GET /postings`) e **cartões do topo** (`GET /postings/summary`) da tela Vendas.
2. **Resultado** (`GET /postings/{posting_id}`): o lançamento como foi gravado, com o estado atual do estoque dos insumos.
3. **Estorno do lançamento inteiro** (`POST /postings/{posting_id}/reversal`): **senha do admin** e justificativa (decisão 8 e ADR-001, decisão 2); desfaz todas as linhas do livro pela `reverse_sale_posting` (Transactions 18), encerra as divergências pendentes e libera o arquivo para novo envio (decisão 23).

## 2. Escopo

**Dentro do escopo**
- As quatro rotas, a conferência da senha, o encerramento das divergências, os filtros e os cartões.

**Fora do escopo**
- A regra do estorno no livro: Transactions 18. As telas: Sales 10, 14 e 15.
- Estornar um lançamento **parcialmente**: não existe (decisão 8).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | Motivo do livro do estorno (§6.1) |
| `backend/src/modules/sales/errors.py` | alterar | `posting_not_found`, `posting_already_reversed`, `invalid_password` (§6.2) |
| `backend/src/modules/sales/schemas/postings.py` | alterar | `PostingListOut`, `PostingsSummaryOut`, `PostingDetailOut`, `ReversalIn` e query (§5) |
| `backend/src/modules/sales/services/history.py` | criar | `list_postings`, `get_summary`, `get_posting` (§6.3) |
| `backend/src/modules/sales/services/reversing.py` | criar | `reverse_posting` (§6.4) |
| `backend/src/modules/sales/database/repository.py` | alterar | Leituras do histórico, trava do lançamento, cancelamento das linhas (§6.5) |
| `backend/src/modules/sales/router.py` | alterar | Quatro rotas (§4) |
| `backend/tests/modules/sales/test_sales_history_api.py` | criar | Casos 01 a 18 |
| `backend/tests/modules/sales/test_sales_reversal_api.py` | criar | Casos 19 a 36 |

Conferido no código (2026-11-18):
- **Estorno de movimentação** (`inventory/services/movements.py:393-421`): `404`, senha (**antes** de travar, o Argon2 é lento), regras, `INVALID_PASSWORD` `422` (nunca `401`: o frontend lê `401` como sessão expirada, acordo §4.3); o `ReversalRequest` tem `password` (1 a `PASSWORD_MAX_LENGTH`, `repr=False`) e `reason` (`schemas/movements.py:265-270`). A senha é conferida por `auth.public.verify_user_password(session, user_id=, company_id=, password=)` (`auth/credentials.py:13`), que devolve `True` só se a senha está certa **e** a sessão ainda vale para a empresa.
- `inventory.reverse_sale_posting` (Transactions 18) levanta `InventoryContractError` quando o lançamento **não tem linha de consumo no livro** e `SaleReversalConflictError` se já estornado. Um lançamento em que nenhum insumo teve cobertura (tudo divergência) não tem linha: o `sales` **não chama** o contrato nesse caso (§6.4).
- O motivo de uma linha do livro cabe em 500 caracteres; o `sales` monta "Estorno de VD-2026-004: <justificativa>" com o código (até 30) e a justificativa (até 400, `REVERSAL_REASON_MAX_LENGTH`, Sales 01 §6.2): no máximo 440.
- O quadro de Vendas (Figma `640:2`, lido em 2026-11-18) mostra quatro cartões ("LANÇAMENTOS NO MÊS", "CONSUMO NO PERÍODO", "COBERTURA DA RECEITA", "DIVERGÊNCIAS ABERTAS"), filtros (busca, situação, origem, período) e as colunas Lançamento, Período, Cobertura (receita e unidades), Insumos (quantos, "N com divergência" ou "sem divergência"), Situação e Responsável; origem como "Excel · 169 produtos", "CSV · 171 produtos", "Manual · 12 itens".
- `sale_postings` não guarda o formato do arquivo: derivado da extensão de `file_name` (`.xlsx` Excel, `.csv` CSV), sem coluna nova.

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`.

| Rota | O que faz |
|------|-----------|
| `GET /postings` | Histórico paginado (`PaginatedResponse[PostingListOut]`), do mais recente para o mais antigo |
| `GET /postings/summary` | Cartões do topo (`SuccessResponse[PostingsSummaryOut]`) |
| `GET /postings/{posting_id}` | Resultado do lançamento (`SuccessResponse[PostingDetailOut]`) |
| `POST /postings/{posting_id}/reversal` | Corpo `ReversalIn`; `200` `SuccessResponse[PostingDetailOut]` do lançamento já estornado |

Filtros de `GET /postings` e `GET /postings/summary`: `status` (`confirmed`·`reversed`), `source` (`file`·`manual`), `search` (código do lançamento — "VD-2026-004", "2026-004" — ou nome do arquivo, sem diferenciar caixa nem acento, até 120 caracteres), `confirmed_from` (inclusive) e `confirmed_to` (exclusivo), ambos com fuso; em `summary` só `confirmed_from` e `confirmed_to` valem.

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `POSTING_NOT_FOUND` | 404 | Inexistente ou de outra empresa | "Lançamento não encontrado." |
| `INVALID_PASSWORD` | 422 | Senha incorreta (`field` `password`) | "Senha incorreta." |
| `POSTING_ALREADY_REVERSED` | 409 | Já estornado, inclusive na corrida | "Este lançamento já foi estornado." |
| `VALIDATION_ERROR` | 422 | Justificativa com menos de 10 ou mais de 400 caracteres; corpo fora do formato | — |

## 5. Schemas

```python
class PostingListOut(BaseModel):
    id: uuid.UUID
    code: str
    status: Literal["confirmed", "reversed"]
    source: Literal["file", "manual"]
    file_format: Literal["csv", "xlsx"] | None  # from the file name; None in manual entry
    products_count: int  # "169 produtos" / "12 itens"
    period_start: date
    period_end: date
    confirmed_at: datetime
    created_by_name: str
    revenue_percent: Decimal | None  # coverage, 0 decimal places in the screen; None without revenue
    units_percent: Decimal | None
    items_count: int  # lines of the posting
    items_with_shortfall: int  # items with a pending shortfall now
    reversed_at: datetime | None
    reversed_by_name: str | None


class PostingsSummaryOut(BaseModel):
    month_postings: int  # confirmed (not reversed) postings confirmed in the current UTC month
    last_period_start: date | None  # of the last confirmed posting
    last_period_end: date | None
    consumption_value: Decimal  # 2 places: confirmed postings in confirmed_from..confirmed_to (all when absent), with their resolutions
    last_revenue_percent: Decimal | None  # coverage of the last confirmed posting
    open_shortfall_items: int  # items with a pending shortfall (all postings)
    open_shortfall_postings: int  # postings that still have a pending shortfall


class PostingReversalOut(BaseModel):
    reversed_at: datetime
    reversed_by_name: str
    reason: str


class PostingDetailOut(PostingOut):  # Sales 06 §5
    reversal: PostingReversalOut | None  # filled when status is "reversed"
    resolutions: list[ResolutionLineOut]  # shortfall resolutions applied to this posting
    # the posting's items keep the figures of the confirmation; "balance_now", "level_now" and
    # "below_minimum" are read live; "shortfall - resolved" is the pending part


class ResolutionLineOut(BaseModel):
    item_id: uuid.UUID
    name: str
    quantity: Decimal  # display unit
    total_value: Decimal  # 2 places
    resolved_by_name: str
    created_at: datetime


class ReversalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)  # as typed, never stripped
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=400)]
```

## 6. Especificação técnica

### 6.1. `constants.py`

```python
REVERSAL_REASON = "Estorno de {code}: {reason}"  # the ledger reason of each reversal line, PT-BR
```

### 6.2. `errors.py`

`posting_not_found()` (`404`), `posting_already_reversed()` (`409`) e `invalid_password()` (`422`, `field` `password`, código **`INVALID_PASSWORD`**, a mesma resposta do estorno de movimentação). Mensagens do §4.

### 6.3. `services/history.py`

- **`list_postings(session, ctx, query)`:** filtros do §4 no repositório; ordem `confirmed_at DESC, id DESC`; `revenue_percent` e `units_percent` calculados da cobertura guardada (`covered ÷ total × 100`, 1 casa); `items_with_shortfall` conta as linhas com `shortfall − resolved_quantity > 0` e `cancelled_at` nulo; `file_format` pela extensão do `file_name`; `products_count` conta `sale_posting_products`. Uma consulta por conjunto (sem N+1: agregados por `GROUP BY posting_id` para a página).
- **`get_summary(session, ctx, query)`:** os sete campos de `PostingsSummaryOut`; `consumption_value` soma `consumption_value` dos confirmados no período mais `sale_shortfall_resolutions.total_value` deles; estornados nunca entram.
- **`get_posting(session, ctx, posting_id)`:** o `PostingDetailOut`; as quantidades dos itens em unidade de exibição; `balance_now`, `level_now` e `below_minimum` lidos de `inventory.get_stock_items`; `404` se não é da empresa.

### 6.4. `services/reversing.py`

**`reverse_posting(session, ctx: SecurityContext, posting_id, payload: ReversalIn) -> PostingDetailOut`:**
1. `posting = repository.get_posting(...)` → `404`. (Lê sem travar.)
2. **Senha, antes de travar:** `auth.public.verify_user_password(session, user_id=ctx.user_id, company_id=ctx.company_id, password=payload.password)`; falso → log `sales_reversal_password_rejected` (`company_id`, `posting_id`, `actor_id`) e `invalid_password()`.
3. Trava o lançamento (`SELECT ... FOR UPDATE`); `status == reversed` → `posting_already_reversed()`. Em seguida trava **todas as linhas do lançamento** (`sale_posting_lines ... FOR UPDATE`, por `item_id`) **antes** de chamar o contrato do estoque: a resolução de divergência (Sales 07) trava as linhas pendentes de um insumo antes de travar o insumo; sem esta ordem, uma resolução e um estorno simultâneos formariam um ciclo (o estorno com o insumo e esperando a linha; a resolução com a linha e esperando o insumo). As duas rotas têm **uma** linha em comum (o insumo no lançamento), então travar as linhas primeiro nas duas não cria ciclo.
4. Se alguma linha tem `posted > 0` ou `resolved_quantity > 0`: `inventory.reverse_sale_posting(session, ctx, StockReference(SALES, posting.id, posting.code), reason=REVERSAL_REASON.format(code=posting.code, reason=payload.reason))`. `SaleReversalConflictError` → `posting_already_reversed()`. Sem linha de consumo (nenhum insumo teve cobertura) o contrato **não** é chamado.
5. Marca: `status = reversed`, `reversed_at = now(UTC)`, `reversed_by = ctx.user_id`, `reversed_by_name = ctx.name`, `reversal_reason = payload.reason`; `sale_posting_lines.cancelled_at = now` em **todas** as linhas (encerra as divergências pendentes, ADR-001 §4.2). `flush` e `commit` únicos (a recodificação transparente da senha, Auth 16, vai no mesmo `commit`).
6. Log `sales_posting_reversed` (`company_id`, `actor_id`, `posting_id`, linhas estornadas; sem valores nem justificativa).
7. Devolve o `PostingDetailOut`.

O arquivo do lançamento estornado volta a poder ser enviado (o índice único parcial da Sales 06 só vale para `confirmed`).

### 6.5. `database/repository.py`

`list_postings(...)` (com agregados da página), `summary_figures(...)`, `get_posting(session, *, company_id, posting_id, for_update=False)`, `cancel_lines(session, *, posting_id, at)`, `resolutions_of(...)`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A senha é conferida antes de travar o lançamento | Mesmo motivo do estorno de movimentação: o Argon2 é lento e não pode segurar a trava |
| D2 | `INVALID_PASSWORD` é `422`, nunca `401` | O frontend lê `401` como sessão expirada (acordo §4.3) |
| D3 | Lançamento sem linha no livro é estornado sem chamar o `inventory` | O contrato recusa conjunto vazio; ainda assim o lançamento precisa ser estornado e as divergências encerradas |
| D4 | O estorno cancela **todas** as linhas (`cancelled_at`) | As divergências pendentes do lançamento deixam de existir (ADR-001) |
| D5 | O formato do arquivo vem da extensão do nome | Evita coluna nova e migração nesta spec; o hash já identifica o arquivo |
| D6 | "No mês" usa o mês UTC | Não há fuso por empresa (F10) |
| D7 | `consumption_value` do cartão soma também as resoluções | A resolução baixa estoque depois da confirmação e faz parte do consumo do lançamento |
| D8 | O cartão "Cobertura" é a do último lançamento confirmado | O rótulo do frame diz "Último lançamento" |
| D9 | O estorno trava as linhas do lançamento antes dos insumos | Mesma ordem da resolução (linhas, depois insumos): sem deadlock entre as duas |

## 8. Ajustes em outras specs e regras

- **Sales 06:** `PostingOut` é a base do `PostingDetailOut`; nenhuma alteração.
- **Sales 07:** ignora linhas com `cancelled_at` (já previsto).
- **Acordo:** nota de que o estorno de lançamento sem linha no livro não chama o `inventory` (D3).
- **Testes existentes:** nenhum quebra.

## 9. Critérios de aceite

- [x] O estorno pede senha e justificativa (10 a 400 caracteres); senha errada → `422 INVALID_PASSWORD` sem alterar nada.
- [x] O estorno desfaz todas as linhas do lançamento (confirmação e resoluções) nos mesmos lotes, com o custo médio refeito, encerra as divergências e libera o arquivo.
- [x] Estorno repetido, ou simultâneo, termina em `409 POSTING_ALREADY_REVERSED` e nunca estorna duas vezes.
- [x] O histórico filtra por situação, origem, busca e período; os cartões batem com os dados.
- [x] O resultado mostra o lançamento gravado e o estado atual do estoque.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Fixtures: lançamentos feitos por `POST /postings` (Sales 06) no cenário da Sales 05; datas de `confirmed_at` ajustadas por `update` direto quando o teste precisa.

**`test_sales_history_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /postings` com 3 lançamentos (arquivo CSV, arquivo xlsx, manual) | Mais recente primeiro; `file_format` "csv", "xlsx" e `null`; `products_count`; `items_count`; `created_by_name` |
| 02 | Cobertura: lançamento com 92% da receita e 88% das unidades | `revenue_percent` 92.0 e `units_percent` 88.0; no manual 100.0 e receita `null` |
| 03 | `items_with_shortfall` | 3 num lançamento com 3 divergências; 0 depois de resolvidas (Sales 07) e para estornado |
| 04 | Filtro `status=reversed` e `confirmed` | Só os da situação |
| 05 | Filtro `source=manual` | Só os manuais |
| 06 | `search=VD-2026-004`, `2026-004`, `vd-2026-004` | O lançamento 004 nos três |
| 07 | `search=semana` com o arquivo "vendas-semana.csv" e acento/caixa ("SEMANA", "Semaná") | Casa pelo nome do arquivo |
| 08 | `confirmed_from` e `confirmed_to` | Só os do intervalo (`from` inclusive, `to` exclusivo) |
| 09 | `page_size=2` com 5 lançamentos | `meta.total_items` 5, 3 páginas, ordem estável |
| 10 | `GET /postings/summary` | `month_postings` só os do mês UTC e não estornados; `last_period_*` do último confirmado; `consumption_value` = Σ dos confirmados + resoluções; `last_revenue_percent`; `open_shortfall_items` e `open_shortfall_postings` |
| 11 | Summary com `confirmed_from`/`confirmed_to` | Só `consumption_value` muda |
| 12 | Estornado nunca entra em `consumption_value`, `month_postings` nem `open_*` | Sim |
| 13 | `GET /postings/{id}` | `PostingDetailOut`: itens com `requested/posted/shortfall/resolved`, `balance_now` e `level_now` lidos agora (depois de uma Entrada o saldo muda), produtos, `resolutions`, `reversal` `null` |
| 14 | Detalhe de lançamento estornado | `status` "reversed", `reversal` com data, nome e justificativa |
| 15 | Detalhe de outra empresa; inexistente | `404 POSTING_NOT_FOUND` |
| 16 | Estoquista e cozinheiro; sem token | `403 FORBIDDEN_ROLE`; `401` nas três leituras |
| 17 | Sem N+1: o número de consultas de `GET /postings` é o mesmo com 5 e com 25 lançamentos | Sim (contador de consultas) |
| 18 | `Cache-Control: no-store` nas rotas | Sim |

**`test_sales_reversal_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 19 | Estorna o lançamento do caso 01 da Sales 06 (senha certa, justificativa "Arquivo do período errado") | `200`; `status` reversed; uma linha `reversal` por linha do livro, `origin` `sales`, mesma referência, motivo "Estorno de VD-2026-001: Arquivo do período errado"; saldos de antes; custo médio refeito |
| 20 | Senha errada; senha vazia; senha com mais de `PASSWORD_MAX_LENGTH` | `422 INVALID_PASSWORD` (`field` `password`) nos três; nada alterado; **nunca `401`** |
| 21 | Justificativa com 9 e com 401 caracteres; só espaços | `422 VALIDATION_ERROR` |
| 22 | Estorno repetido | `409 POSTING_ALREADY_REVERSED` |
| 23 | Lançamento com resolução de divergência (Sales 07) | As linhas da confirmação **e** as da resolução são estornadas; saldo volta ao de antes de tudo |
| 24 | Divergências pendentes do lançamento | `cancelled_at` preenchido; somem de `GET /shortfalls`; `items_with_shortfall` 0 |
| 25 | Lançamento sem nenhuma linha no livro (todo insumo sem cobertura) | `200`; o `inventory` não é chamado (espião); estornado; divergências canceladas |
| 26 | Estoque entra depois da venda; o estorno | Custo médio refeito pelo replay (Transactions 18, caso 02) |
| 27 | Semi-preparado: o estorno devolve aos mesmos lotes | Saldos dos lotes de antes |
| 28 | O mesmo arquivo depois do estorno | `POST /imports` devolve o aviso em `reversed_postings`; `POST /postings` com o mesmo arquivo: `201` |
| 29 | Movimentações depois do estorno | Linhas originais com `reversed_by`; as de estorno "Estorno" com `reference.code`; card "Saídas" líquido; `reversals_count` não conta |
| 30 | Estoquista e cozinheiro; sem token | `403 FORBIDDEN_ROLE`; `401` (de sessão, não de senha) |
| 31 | Lançamento da empresa B | `404 POSTING_NOT_FOUND` e a senha **não** é conferida antes do `404` |
| 32 | A senha de outro admin da mesma empresa | `422 INVALID_PASSWORD` (a senha é a do próprio admin da sessão) |
| 33 | Corrida: dois estornos simultâneos (`committed_company`) | Um `200`, um `409`; exatamente uma linha de estorno por linha original |
| 34 | Estorno simultâneo à resolução de divergência do mesmo lançamento (muitas rodadas) | Nunca há deadlock; ou a resolução termina antes e o estorno a desfaz, ou o estorno termina antes e a resolução responde `404 SHORTFALL_NOT_FOUND`; nunca sobra baixa sem estorno |
| 35 | Log do estorno | Registra `company_id`, `actor_id`, `posting_id`; **não** registra senha nem justificativa |
| 36 | Contador de código depois de estornos | O código `VD` não é reaproveitado |
