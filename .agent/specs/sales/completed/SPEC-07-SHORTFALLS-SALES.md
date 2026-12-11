# Sales 07 — Divergências: pendências por insumo e resolução

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 06 |
| Bloqueia     | Sales 15 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 6, 7, 13 e 17; Figma "Divergências" (`659:2`) e "Resolver Divergência - Diálogo" (`659:296`); [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) decisão 3; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** divergências e resolução removidas, com as rotas e a tabela (Sales 20).

> **Revisão 1 (2026-11-18) — cartões e filtros da tela (Sales 15):** o frame `659:2` mostra quatro cartões (insumos com divergência, lançamentos afetados, a mais antiga, as que podem ser resolvidas agora) e os filtros "Buscar insumo..." e "Todos os motivos". Entram `GET /shortfalls/summary` (`ShortfallsSummaryOut`) e os filtros `search` e `reason` em `GET /shortfalls` (§4, §5, §6.3 e casos 26 a 30).

> **Revisão 2 (2026-11-19) — implementação:** (1) `GET /shortfalls` recebe `ShortfallsQuery` (página, `search` e `reason` num só modelo, `api-contract` §4) e `POST /shortfalls/resolve` o corpo `ResolveShortfallIn`. (2) O caso 23 usa saldo que cobre a falta inteira (2000 g para 500 g): só assim a trava das linhas pendentes é o que impede a segunda resolução de baixar de novo; com saldo menor, a trava do insumo já bastava e o teste passava sem a trava das linhas. Provado falhando com a trava desligada. (3) O caso 15 monta o custo do dia com uma Entrada a outro preço depois do saldo inicial. (4) A ordem da trava é linhas pendentes → insumos (pelo contrato); a Sales 08 trava as linhas do lançamento antes de chamar o estorno do estoque, para não cruzar com uma resolução. (5) Os testes foram escritos antes do código da rota, mas passaram na primeira rodada. (6) Fora da lista: nenhum arquivo de produção.

---

## 1. Objetivo

A divergência é a diferença entre o que a venda pediu e o que o estoque tinha (decisão 17). Esta spec dá ao admin:

1. **`GET /shortfalls`**: as pendências **por insumo**, somando os lançamentos, com o que a baixa cobriria agora e o custo do dia;
2. **`POST /shortfalls/resolve`**: resolve **um insumo**, baixando do lançamento **mais antigo para o mais novo**, até onde o saldo guardado e válido cobrir, ao custo médio do dia da resolução. Pode ser parcial. Não há resolução automática.

## 2. Escopo

**Dentro do escopo**
- As duas rotas, a regra de ordem e de parcial, a escrita no livro pelo mesmo contrato da confirmação e o registro em `sale_shortfall_resolutions`.

**Fora do escopo**
- Encerrar pendências quando o lançamento é estornado (`cancelled_at`): Sales 08. Esta spec só ignora as linhas canceladas.
- Tela e diálogo: Sales 15.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/constants.py` | alterar | Motivo do livro da resolução (§6.1) |
| `backend/src/modules/sales/errors.py` | alterar | `shortfall_not_found`, `shortfall_not_covered` (§6.2) |
| `backend/src/modules/sales/schemas/shortfalls.py` | criar | Saídas (§5) |
| `backend/src/modules/sales/services/shortfalls.py` | criar | `list_shortfalls`, `resolve_shortfall` (§6.3) |
| `backend/src/modules/sales/database/repository.py` | alterar | Leituras e trava das linhas pendentes (§6.4) |
| `backend/src/modules/sales/router.py` | alterar | `GET /shortfalls`, `POST /shortfalls/resolve` (§4) |
| `backend/tests/modules/sales/test_sales_shortfalls_api.py` | criar | Casos 01 a 22 |
| `backend/tests/modules/sales/test_sales_shortfalls_concurrency.py` | criar | Casos 23 a 25 |

Conferido no código (2026-11-18):
- `SalePostingLine` (Sales 01 §5) guarda `requested`, `posted`, `shortfall`, `resolved_quantity` (com `CHECK resolved <= shortfall`), `shortfall_reason`, `cancelled_at`; a pendência é `shortfall − resolved_quantity` enquanto `cancelled_at` é nulo (Sales 01, D1). `sale_shortfall_resolutions` guarda cada resolução.
- `inventory.preview_sale_consumption` e `post_sale_consumption` (Inventory 23) já devolvem `posted` (o que o guardado válido cobre), `total_value` e `unit_cost` ao custo médio do momento, e aceitam várias chamadas com a mesma referência (Inventory 23 D7).
- A resolução baixa pela **mesma** função e com a referência do lançamento original (`origin = sales`, `reference_id` e `reference_code` do lançamento), para o estorno do conjunto (Transactions 18) desfazê-la junto (ADR-001, decisão 4).
- A lista paginada segue `PaginatedResponse` (`core/schemas.py`) e `page_size` até 100.

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`.

| Rota | O que faz |
|------|-----------|
| `GET /shortfalls?page=&page_size=&search=&reason=` | Pendências por insumo (`PaginatedResponse[ShortfallOut]`), do insumo com o lançamento pendente mais antigo para o mais novo, depois nome. `search`: nome do insumo (contém, sem acento nem caixa, até 120 caracteres); `reason`: `NO_STOCK` ou `ONLY_EXPIRED` (um insumo `MIXED` entra nos dois) |
| `GET /shortfalls/summary` | Cartões (`SuccessResponse[ShortfallsSummaryOut]`), sobre **todas** as pendências, sem filtro |
| `POST /shortfalls/resolve` | Corpo `{ "item_id": uuid }`. `200` `SuccessResponse[ResolutionOut]` |

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `SHORTFALL_NOT_FOUND` | 404 | O insumo não tem pendência (ou é de outra empresa) | "Não há divergência pendente para este insumo." |
| `SHORTFALL_NOT_COVERED` | 409 | O guardado válido não cobre nada agora | "O estoque guardado e válido ainda não cobre esta divergência. Registre uma Entrada ou um Ajuste e tente de novo." |

## 5. Schemas

```python
class ShortfallPostingOut(BaseModel):
    posting_id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date
    confirmed_at: datetime
    pending: Decimal  # item display unit, 3 places
    reason: Literal["NO_STOCK", "ONLY_EXPIRED"]


class ShortfallOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: Unit  # display unit
    pending: Decimal  # sum over the postings
    reason: Literal["NO_STOCK", "ONLY_EXPIRED", "MIXED"]  # MIXED when the postings differ
    balance: Decimal  # the item's balance now
    coverable: Decimal  # what a resolution would write off now (min of pending and the valid stored stock)
    coverable_value: Decimal  # 2 places, at the average cost of the day
    average_cost: Decimal | None  # per display unit, 4 places
    postings: list[ShortfallPostingOut]  # oldest first: the order of the resolution


class ResolutionPostingOut(BaseModel):
    posting_id: uuid.UUID
    code: str
    resolved: Decimal  # display unit
    still_pending: Decimal


class ShortfallsSummaryOut(BaseModel):
    items: int  # items with a pending shortfall
    postings: int  # postings that still have one
    posting_codes: list[str]  # up to 3, oldest first ("VD-2026-004 e VD-2026-007")
    oldest_posting_code: str | None
    oldest_confirmed_at: datetime | None
    resolvable_items: int  # items whose coverable > 0 now


class ResolutionOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: Unit
    resolved: Decimal  # total written off now
    total_value: Decimal  # 2 places, at the average cost of the day
    still_pending: Decimal  # 0 when fully resolved; the resolution may be partial (decision 17)
    postings: list[ResolutionPostingOut]  # the ones touched, oldest first
```

## 6. Especificação técnica

### 6.1. `constants.py`

```python
RESOLUTION_REASON = "Resolução de divergência · {code}"  # the ledger reason, PT-BR
```

### 6.2. `errors.py`

`shortfall_not_found()` (`NotFoundError`, `404`) e `shortfall_not_covered()` (`ConflictError`, `409`). Mensagens do §4.

### 6.3. `services/shortfalls.py`

**`list_shortfalls(session, ctx: SecurityContext, params) -> tuple[list[ShortfallOut], int]`**
1. `repository.pending_lines(session, company_id=...)`: linhas com `shortfall − resolved_quantity > 0`, `cancelled_at IS NULL` e lançamento `confirmed`, com o lançamento (código, período, `confirmed_at`), agrupadas por insumo; a página corta os **insumos** (não as linhas), na ordem do §4.
2. `inventory.get_stock_items` (nome, unidade, saldo) e `inventory.preview_sale_consumption(requests = [pendência total do insumo])`: `posted` é o `coverable`, `total_value` o `coverable_value`, `unit_cost` o `average_cost`.
3. Quantidades convertidas para a unidade de exibição (`to_display`); `reason` é `MIXED` se os lançamentos têm motivos diferentes. Dentro de cada insumo, os lançamentos do mais antigo (`confirmed_at`, depois `posting_id`) para o mais novo.

`list_shortfalls` aplica `search` (nome normalizado do insumo, pelo `inventory.get_stock_items`/`normalize_name`) e `reason` sobre os insumos agrupados antes de paginar. **`get_summary(session, ctx) -> ShortfallsSummaryOut`:** conta insumos e lançamentos das linhas pendentes, pega os 3 primeiros códigos e o lançamento mais antigo, e `resolvable_items` = insumos com `coverable > 0` (uma só chamada a `preview_sale_consumption` com todos os pendentes).

**`resolve_shortfall(session, ctx, item_id) -> ResolutionOut`**
1. Trava as linhas pendentes do insumo (`SELECT ... FOR UPDATE`, mais antigo primeiro, `repository.lock_pending_lines`): duas resoluções do mesmo insumo se serializam aqui. Sem nenhuma → `shortfall_not_found()`.
2. Para cada linha, do mais antigo ao mais novo: `pending = shortfall − resolved_quantity` (base); `inventory.post_sale_consumption(session, ctx, StockReference(SALES, posting.id, posting.code), [SaleConsumptionRequest(item_id, pending)], reason=RESOLUTION_REASON.format(code=posting.code))`. Com `posted > 0`: `resolved_quantity += posted`, uma linha em `sale_shortfall_resolutions` (`quantity`, `total_value`, `resolved_by_name = ctx.name`), e o motivo da linha não muda. `posted < pending` (cobertura esgotada) ou `posted == 0` **encerra o laço** (os mais novos ficam pendentes).
3. Nada baixado em nenhuma linha → `shortfall_not_covered()` (sem gravar).
4. `commit` único (as linhas do livro, os registros e o `resolved_quantity`). Log `sales_shortfall_resolved` (`company_id`, `actor_id`, `item_id`, lançamentos tocados; sem valores).
5. Devolve `ResolutionOut` com o total, o valor e a pendência restante.

### 6.4. `database/repository.py`

`pending_lines(...)`, `lock_pending_lines(session, *, company_id, item_id)` e `add_resolution(...)`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Resolver é por **insumo**, nunca por lançamento | Decisão 17 |
| D2 | Do lançamento mais antigo para o mais novo | Decisão 17: o mais antigo foi o primeiro a faltar |
| D3 | O laço pára na primeira cobertura incompleta | Evita que um lançamento mais novo seja atendido antes de um mais antigo ainda pendente |
| D4 | A resolução usa a referência do lançamento original | O estorno do conjunto (Transactions 18) desfaz tudo, inclusive as resoluções |
| D5 | Nada coberto é `409`, não `200` com zero | A tela precisa dizer ao usuário o que fazer (Entrada ou Ajuste) |
| D6 | A prévia da resolução é o próprio `GET` (`coverable` e `coverable_value`) | O diálogo mostra o que será baixado e o custo do dia sem uma rota a mais |
| D7 | Sem resolução automática | Decisão 17: o admin decide quando |

## 8. Ajustes em outras specs e regras

- **Sales 01, D1:** as colunas `resolved_quantity` e `cancelled_at` já existem; nenhum ajuste de tabela.
- **Sales 08:** ao estornar, marca `cancelled_at` nas linhas do lançamento (esta spec as ignora).
- **Testes existentes:** nenhum quebra.

## 9. Critérios de aceite

- [x] `GET /shortfalls` agrupa por insumo, ordena do lançamento mais antigo e devolve `coverable`, `coverable_value` e o motivo.
- [x] `POST /shortfalls/resolve` baixa do mais antigo para o mais novo, ao custo médio do dia, com a referência do lançamento; pode ser parcial; nada coberto é `409`.
- [x] O livro nunca fica negativo; lote vencido nunca é usado; a resolução respeita o separado.
- [x] Linha cancelada (lançamento estornado) não conta.
- [x] Casos da §10 e a suíte completa do backend verdes.

## 10. Casos de teste

Cenário: VD-001 (10/11–16/11) com Farinha faltando 1200 g (NO_STOCK) e Queijo faltando 300 g; VD-002 (17/11–18/11) com Farinha faltando 500 g. Farinha com saldo 0.

**`test_sales_shortfalls_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | `GET /shortfalls` | 2 insumos (Farinha, Queijo); Farinha: `pending` 1.7 kg (display), `postings` [VD-001 1.2, VD-002 0.5] (mais antigo primeiro), `reason` NO_STOCK; `coverable` 0 |
| 02 | Entrada de 1500 g de Farinha a R$ 0,02/g depois; `GET` | `coverable` 1.5 kg, `coverable_value` = 1500 × média do dia, `average_cost` da média |
| 03 | `POST /resolve` Farinha | `200`; VD-001 resolvido 1.2 kg e VD-002 0.3 kg; `still_pending` 0.2; `resolved` 1.5; `total_value` ao custo médio do dia |
| 04 | O livro depois do caso 03 | Duas linhas `sale_consumption` novas (1200 g e 300 g), `origin` `sales`, `reference_id`/código de **cada** lançamento, motivo "Resolução de divergência · VD-2026-001"/"-002"; saldo 0; nunca negativo |
| 05 | `sale_posting_lines` e `sale_shortfall_resolutions` | `resolved_quantity` 1200 e 300; duas resoluções com quantidade, valor e o nome do admin |
| 06 | `GET` depois da resolução parcial | Farinha `pending` 0.2 só no VD-002; Queijo igual |
| 07 | Nova Entrada e segunda resolução | VD-002 fecha (`still_pending` 0); o insumo some da lista |
| 08 | `POST /resolve` com saldo 0 | `409 SHORTFALL_NOT_COVERED`; nada gravado |
| 09 | `POST /resolve` de insumo sem pendência; de outra empresa | `404 SHORTFALL_NOT_FOUND` |
| 10 | Semi-preparado só com lote vencido (`ONLY_EXPIRED`) | `GET`: `reason` ONLY_EXPIRED, `coverable` 0; `POST`: `409`; depois de uma Entrada em "Sem lote" válida: resolve, o lote vencido intacto |
| 11 | Semi-preparado com parte separada | A resolução não toca o separado |
| 12 | Os dois lançamentos com motivos diferentes (NO_STOCK e ONLY_EXPIRED) | `reason` `MIXED` |
| 13 | Lançamento `reversed` (fixture) ou linha com `cancelled_at` | Não aparece e não é resolvido |
| 14 | Paginação: 25 insumos com pendência, `page_size=10` | 3 páginas; ordem pelo lançamento mais antigo, depois nome; `total_items` 25 |
| 15 | O custo do dia: a média muda entre a confirmação e a resolução | A resolução usa a média da hora da resolução, não a da confirmação |
| 16 | Resolução com quantidade fracionária (`un`, 0,5) | Baixa 0.500 un |
| 17 | `GET /movements` depois do caso 04 | As linhas "Consumo por venda" com os códigos dos lançamentos; `is_reversible` falso |
| 18 | Estoquista e cozinheiro nas duas rotas; sem token | `403 FORBIDDEN_ROLE`; `401` |
| 19 | Empresa B não vê nem resolve as pendências da A | Lista vazia; `404` |
| 20 | `POST /resolve` com corpo sem `item_id` ou id inválido | `VALIDATION_ERROR` |
| 21 | Resposta | `Cache-Control: no-store` |
| 22 | A resolução de um insumo não mexe nas pendências de outro | Queijo continua pendente |
| 26 | `GET /shortfalls/summary` com o cenário do caso 01 | `items` 2, `postings` 2, `posting_codes` [VD-2026-001, VD-2026-002], `oldest_posting_code` VD-2026-001 e a data, `resolvable_items` 0; depois da Entrada do caso 02: 1 |
| 27 | `GET /shortfalls?search=farinha` e `?search=FARINHA`, `?search=xyz` | Só a Farinha (sem acento e caixa); lista vazia |
| 28 | `GET /shortfalls?reason=ONLY_EXPIRED` e `=NO_STOCK`; `reason=outro` | Filtra pelo motivo (o `MIXED` aparece nos dois); `422 VALIDATION_ERROR` |
| 29 | `summary` ignora linhas canceladas e lançamentos estornados; empresa B | Não contam |
| 30 | `summary`: estoquista, cozinheiro, sem token | `403`, `403`, `401` |

**`test_sales_shortfalls_concurrency.py`** (`committed_company`)

| # | Caso | Esperado |
|---|------|----------|
| 23 | Duas resoluções simultâneas do mesmo insumo | Uma baixa; a outra recebe `404 SHORTFALL_NOT_FOUND` ou `409 SHORTFALL_NOT_COVERED`; nada em dobro |
| 24 | Resolução e Saída manual simultâneas no mesmo insumo | A soma baixada nunca passa do saldo; sem `500` |
| 25 | Resolução e confirmação de outro lançamento simultâneas | Sem deadlock; saldos certos |
