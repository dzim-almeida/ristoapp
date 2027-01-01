# Sales 06 — Confirmação do lançamento e baixa do estoque

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 05, Inventory 23, Transactions 16 |
| Bloqueia     | Sales 07, Sales 08, Sales 09 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 5 a 10, 14, 15, 17, 23 e 32; fatos F2, F5, F9 e F15; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); [ADR-002](../../../docs/sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** a confirmação grava o faturamento a confirmar e lembra os produtos vendidos sem valor ([Sales 31](./SPEC-31-INCOMPLETE-REVENUE-SALES.md), 236); o ano do código segue o dia operacional ([Sales 33](./SPEC-33-OPERATIONAL-DAY-SALES.md), 250).

> **Revisão 5 (2026-12-30):** o corpo aceita `overlap_confirmations`, os lançamentos com dias em comum que o admin declarou serem vendas diferentes ([Sales 27](./SPEC-27-OVERLAP-CONFIRMATION-SALES.md) §6.4).
>
> **Revisão 4 (2026-12-30):** a confirmação pega a trava de dias da empresa antes do contador e desfaz, na mesma transação, as marcações de dia sem vendas que o período cobre ([Sales 26](./SPEC-26-CLOSED-DAYS-SALES.md) §6.4).

> **Revisão 6 (2026-12-27, junta em 2026-12-31), [Sales 23](./SPEC-23-DISH-COST-ON-SALE-SALES.md):** a confirmação grava também, em cada produto, o custo de uma unidade, o preço do cardápio (só ficha) e `missing_cost`. A resposta não muda.
>
> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** confirmar não baixa o estoque; as linhas guardam só o esperado e o valor pelo custo médio do momento ([Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md)). O texto abaixo é o contrato original.
>
> **Revisão 1 (2026-11-18) — colunas do resultado (Sales 14):** `PostingItemOut` ganha `category`, `kind`, `is_resale`, `min_stock` (de `get_stock_items`) e `balance_after` (gravado em `sale_posting_lines.balance_after`, Sales 01 revisão 2). O lote do semi-preparado **não** é guardado: o resultado mostra só "Semi-preparado" (o lote aparece na conferência).
>
> **Revisão 2 (2026-11-19) — implementação:** (1) Migração `d6fb03f96507` (índice único parcial), validada com `upgrade`, `downgrade -1`, `upgrade` e `alembic check`. (2) Os passos 3 a 6 rodam em `begin_nested()`: falha depois da baixa desfaz lançamento, linhas, contador e linhas do livro (casos 14 e 15). (3) `build_posting_out` (resultado a partir do gravado, com saldos de agora) fica em `confirming.py` e é reaproveitado pelo detalhe da Sales 08; `pending_of` ignora linhas canceladas. (4) A receita guardada é nula quando nenhuma linha tem valor (Sales 01 revisão 3). (5) `pairing._share` virou `pairing.share`. (6) O duplo clique (caso 26) foi provado falhando sem a tradução do índice. (7) Fora da lista: `services/pairing.py`, `tests/modules/sales/conftest.py` (`make_link_committed`).

## 1. Objetivo

`POST /api/v1/sales/postings` (`201`): confirma o lançamento e baixa o estoque, **tudo ou nada**, numa transação: (1) recalcula o plano com os insumos travados (a prévia era previsão, decisão 15) e baixa **o que o guardado válido cobre** por `post_sale_consumption` (Inventory 23); a falta vira divergência (decisão 17); (2) grava o lançamento `VD-AAAA-NNN`, os produtos, as linhas por insumo e a instrumentação (decisão 32); (3) impede o mesmo arquivo duas vezes, inclusive no duplo clique (decisão 23), por **índice único parcial**.

## 2. Escopo

**Dentro:** rota, caso de uso, migração do índice, schemas de resposta (`PostingOut`, reaproveitado pela Sales 08), instrumentação e divergências na confirmação.

**Fora:** resolver divergências (Sales 07); estorno, listagem e detalhe (Sales 08); estado e ritmo (Sales 09); tela (Sales 14).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/sales/database/model.py` | alterar | Índice único parcial `uq_sale_postings_company_file_hash` (§6.1) |
| `backend/alembic/versions/<rev>_sales_add_posting_file_hash_unique.py` | criar | O índice (§6.1) |
| `backend/src/modules/sales/constants.py` | alterar | Texto do motivo do livro (§6.2) |
| `backend/src/modules/sales/schemas/postings.py` | alterar | `PostingOut` e filhos (§5) |
| `backend/src/modules/sales/services/confirming.py` | criar | `confirm_posting` (§6.3) |
| `backend/src/modules/sales/database/repository.py` | alterar | `add_posting`, `add_products`, `add_lines` (§6.4) |
| `backend/src/modules/sales/router.py` | alterar | `POST /postings` (§4) |
| `backend/tests/modules/sales/test_sales_confirm_api.py` | criar | Casos 01 a 22 |
| `backend/tests/modules/sales/test_sales_confirm_checks.py` | criar | Casos 23 a 25 |
| `backend/tests/modules/sales/test_sales_confirm_concurrency.py` | criar | Casos 26 a 29 |

Fatos conferidos: o contador do `production` (`INSERT ... ON CONFLICT DO UPDATE ... RETURNING`) trava a linha **até o fim da transação**: confirmações da mesma empresa se serializam nele antes dos insumos (sem deadlock; transação revertida devolve o número). `post_sale_consumption` (Inventory 23) trava os insumos em ordem de id, grava uma linha por insumo com cobertura, devolve `requested/posted/shortfall/reason/total_value` e **não faz `commit`**; o `UUIDPrimaryKeyMixin` gera o `id` no Python, que serve de `reference_id`. `reference_code` até 30 caracteres. Modelo do índice parcial: `uq_stock_movements_reversal_of_id`; o `constraint_name(exc)` é definido por cada módulo (o `sales` o define em `services/confirming.py`). `ctx.name` é o `actor_name` do `ledger.append`.

## 4. Contrato da API

`POST /api/v1/sales/postings`, só admin, `no-store`, corpo `PostingRequest` (Sales 05 §5), `201 SuccessResponse[PostingOut]`.

| Código | Status | Quando |
|--------|--------|--------|
| `PERIOD_INVALID`, `PERIOD_TOO_LONG` | 422 | Sales 04 §4 |
| `FILE_ALREADY_POSTED` | 409 | Hash já lançado e não estornado, na checagem **ou** na corrida do índice único (mesma resposta) |
| `PRODUCT_NOT_LINKED` | 409 | Produto sem vínculo (arquivo) |
| `NOTHING_TO_POST` | 422 | Tudo em "Ignorar" |
| `LINK_TARGET_INVALID`, `DUPLICATED_LINE` | 422 | Registro manual (Sales 05 §4) |
| `VALIDATION_ERROR` | 422 | Corpo fora do formato |

**Falta de saldo nunca é erro**: o lançamento é confirmado e a falta vira divergência.

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `PostingItemOut` | `item_id`, `name` (cópia do lançamento), `category`, `kind` (`raw`·`semi_prepared`), `is_resale`, `unit` (exibição; quantidades nela), `requested`, `posted`, `shortfall`, `resolved` (preenchido pela Sales 07; 0 aqui), `min_stock`, `balance_after` (saldo logo depois da baixa, gravado), `reason` (`NO_STOCK`·`ONLY_EXPIRED`·`None`), `total_value` (2 casas, o baixado), `balance_now` (saldo na resposta), `level_now` (`StockLevel`), `below_minimum` |
| `PostingProductOut` | `position`, `code` (ou `None`), `name`, `quantity`, `unit_price`, `revenue`, `target_kind`, `recipe_code`, `recipe_name`, `item_id` |
| `PostingFileOut` | `name`, `size`, `sha256`, `uploaded_at` |
| `PostingOut` | `id`, `code` ("VD-2026-004"), `status` (`confirmed`·`reversed`), `source` (`file`·`manual`), `period_start`, `period_end`, `file` (ou `None`), `confirmed_at`, `created_by_name`, `coverage` (gravada), `consumption_value` (2 casas, baixado na confirmação), `items` (problemas primeiro: falta, abaixo do mínimo, nome), `products` (ordem do arquivo), `below_minimum` (ids dos insumos abaixo do mínimo agora; o resultado liga ao estoque), `shortfalls_pending` (itens com divergência pendente) |

## 6. Especificação técnica

### 6.1. Índice único parcial (migração)

`Index("uq_sale_postings_company_file_hash", "company_id", "file_hash", unique=True, postgresql_where=text("status = 'confirmed' AND file_hash IS NOT NULL"))` no `__table_args__` de `SalePosting` (explícito, fora da convenção). Migração com `down_revision` = a da Sales 01; `upgrade` cria; `downgrade` apaga (sem dado em risco). Validar `upgrade` → `downgrade -1` → `upgrade` e `alembic check`. O índice comum `ix_sale_postings_company_hash` continua (aviso de arquivo estornado). **Estornar** (`status = 'reversed'`) tira a linha do índice: o arquivo pode ser lançado de novo (decisão 23).

### 6.2. `constants.py`

`POSTING_REASON = "Vendas de {start} a {end}"` (motivo do livro, PT-BR, datas `dd/mm/aaaa`; aparece em Movimentações; vale também para o manual).

### 6.3. `services/confirming.py`

`confirm_posting(session, ctx, request) -> PostingOut`:

1. `validate_period`; arquivo: `postings_by_hash` com `confirmed` → `file_already_posted` (a corrida é pelo índice, passo 4).
2. `plan = build_plan(...)` (Sales 05): saem daqui `PRODUCT_NOT_LINKED`, `NOTHING_TO_POST`, `LINK_TARGET_INVALID` e `DUPLICATED_LINE`.
3. `year = confirmed_at.year` (UTC); `number = next_code_number(...)`; `code = format_code(year, number)`.
4. Cria `SalePosting` (`confirmed`, `source`, período, `file_*` e `uploaded_at` do corpo, `created_by_name = ctx.name`, `confirmed_at = now(UTC)`, cobertura do plano) e um `SalePostingProduct` por produto (com as cópias da ficha). `flush` em `begin_nested()`: `IntegrityError` com `constraint_name == "uq_sale_postings_company_file_hash"` → `file_already_posted(...)`.
5. `inventory.post_sale_consumption(session, ctx, StockReference(origin=StockOrigin.SALES, id=posting.id, code=code), plan.requests, reason=POSTING_REASON.format(...))`.
6. Para cada linha do resultado com `requested > 0`, cria `SalePostingLine` (`item_name` de `get_stock_items`, `requested`, `posted`, `shortfall`, `shortfall_reason`, `total_value`, `balance_after`, `resolved_quantity = 0`); `consumption_value = Σ total_value`.
7. `commit` único; qualquer exceção antes desfaz tudo (lançamento, linhas, contador, linhas do livro).
8. Monta `PostingOut`: `to_display`; `balance_now` e `level_now` por `get_stock_items`; `below_minimum` pelos abaixo do mínimo; `shortfalls_pending` pelos com `shortfall > 0`.
9. Log `sales_posting_confirmed` (`company_id`, `actor_id`, `posting_id`, `source`, produtos, itens, itens com falta; sem valores nem nomes).

Prévia e confirmação usam o **mesmo** `build_plan`; muda só `post_sale_consumption` no lugar de `preview_sale_consumption`.

### 6.4. `database/repository.py`

`add_posting(session, posting)`, `add_products(session, rows)`, `add_lines(session, rows)` (`flush`, sem `commit`).

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Tudo na mesma sessão e num só `commit` (decisão 15, ADR-001): livro e lançamento nunca desencontrados |
| D2 | O contador é a primeira escrita: serializa as confirmações da empresa e evita deadlock com os insumos (ordem fixa) |
| D3 | `FILE_ALREADY_POSTED` na checagem e no índice, mesma resposta (decisão 23; o índice resolve o duplo clique) |
| D4 | O ano do código é o de `confirmed_at` (UTC; decisão 5; sem fuso por empresa, F10) |
| D5 | `SalePostingLine` só para insumo com `requested > 0` (arredondado a 0 não é divergência nem consumo) |
| D6 | `balance_now` e `below_minimum` lidos depois do `commit`; o saldo pode mudar logo depois por outra sessão (aceito) |
| D7 | O corpo não carrega o resultado da prévia: a confirmação recalcula tudo (decisão 15) |
| D8 | Falta de saldo nunca recusa (decisão 6, ADR-001) |

## 8. Ajustes em outras specs e regras

**Sales 01:** o índice único parcial estava previsto na Sales 01 §2 (fora do escopo dela); a migração desta spec o cria. **Sales 05, caso 25:** o teste do `Plan` igual vira o caso 17 abaixo. `docs/transactions/SUMMARY.md`: as linhas "Consumo por venda" (Transactions 16) passam a existir de verdade. Nenhum teste existente quebra.

## 9. Critérios de aceite

- [x] A confirmação grava o lançamento (`VD-AAAA-NNN`), os produtos, as linhas e as linhas `sale_consumption` do livro numa transação, com `reference_id` do lançamento e o motivo do §6.2.
- [x] Falta de saldo gera divergência (`shortfall`, motivo) e o livro nunca fica negativo; insumo sem cobertura não gera linha do livro, mas gera a linha do lançamento.
- [x] Mesmo arquivo já lançado e não estornado é recusado (`409`) inclusive no duplo clique; estornado é liberado.
- [x] Falha em qualquer passo desfaz tudo, inclusive o contador.
- [x] Instrumentação gravada: `uploaded_at`, `confirmed_at`, cobertura e divergências.
- [x] Casos da §10 e a suíte completa do backend (`TEST_DB=local uv run pytest`) verdes; `alembic check` limpo.

## 10. Casos de teste

Cenário da Sales 05 §10 (fichas "Pizza Grande", "1/2 Pizza Grande", item "Coca Lata"; saldos de Farinha 6000 g, Queijo 10000 g, Molho 5000 ml).

**`test_sales_confirm_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Confirma 10 "Pizza Grande" (arquivo), saldos que cobrem | `201`; `code` "VD-<ano>-001"; `status` confirmed; Farinha −3000 g, Queijo −2000 g, Molho −800 ml no livro; cada linha com `movement_type` `sale_consumption`, `origin` `sales`, `reference_id` = id do lançamento, `reference_code` = o código, motivo "Vendas de 10/11/2026 a 16/11/2026"; `consumption_value` = Σ; `shortfalls_pending` 0 |
| 02 | Os `SalePostingProduct` e as linhas | Um produto por linha do arquivo com código, chave e as cópias da ficha; uma `SalePostingLine` por insumo com `requested = posted`, `shortfall` 0 e `resolved_quantity` 0 |
| 03 | Arquivo: `file_name`, `file_size`, `file_hash` e `uploaded_at` do corpo gravados; `confirmed_at` do servidor; `created_by_name` = nome do admin | Sim |
| 04 | Falta: 24 "Pizza Grande" com Farinha 6000 g | Livro: Farinha −6000 g; linha do lançamento: `requested` 7200, `posted` 6000, `shortfall` 1200, motivo NO_STOCK; `shortfalls_pending` 1; saldo da Farinha 0; `201` |
| 05 | Insumo sem nenhuma linha no livro (pedido 300) | Sem linha no livro; `SalePostingLine` com `posted` 0 e `shortfall` 300 |
| 06 | Molho com lote vencido (3500 ml pedidos, 3000 válidos, 2000 vencidos) | Baixa 3000 do guardado válido; `shortfall` 500 ONLY_EXPIRED; o lote vencido intacto |
| 07 | Registro manual (ficha + Coca 30 un) | `201`; `source` manual; `file` `null`; produtos com `code` `null`; Coca −30 un |
| 08 | Segunda confirmação (arquivo diferente) | `code` "VD-<ano>-002"; empresa B começa em 001 |
| 09 | O código muda de ano | Com o relógio de `confirmed_at` em 2027 (`monkeypatch` da função de agora), `VD-2027-001` |
| 10 | Mesmo arquivo de novo | `409 FILE_ALREADY_POSTED`; nada gravado; contador intacto |
| 11 | Mesmo arquivo depois de o lançamento ficar `reversed` (fixture) | `201` |
| 12 | Período sobreposto a outro lançamento | `201` (só aviso na prévia) |
| 13 | `PRODUCT_NOT_LINKED`; tudo ignorado; período inválido; ficha manual inativa | Erros do §4; **nenhum** lançamento, linha do livro nem avanço do contador |
| 14 | Falha forçada em `post_sale_consumption` (`monkeypatch` lança erro) | `500`; sem lançamento, linhas, produtos, linhas do livro; contador intacto |
| 15 | Falha forçada depois da baixa (ao criar as linhas do lançamento) | Tudo desfeito, inclusive as linhas do livro |
| 16 | Prévia e confirmação com o mesmo corpo e o mesmo estado | Os `requested`, `posted`, `shortfall`, `total_value` e `reason` da prévia (Sales 05) são os gravados |
| 17 | `build_plan` da prévia e o da confirmação para o mesmo corpo | `Plan` igual |
| 18 | Entrada de estoque entre a prévia e a confirmação | A confirmação baixa o que o saldo atual cobre (recalcula) |
| 19 | Ficha vinculada inativa | `201`; baixou normalmente |
| 20 | Soma 100,3999 g em um insumo (duas fichas) | Baixa 100 g, uma linha do livro |
| 21 | `GET /movements` depois do caso 01; `GET /movements/summary` | Linhas "Consumo por venda" com `reference.code` e `is_reversible` falso; o card "Saídas" soma o consumo |
| 22 | Estoquista e cozinheiro; sem token; empresa B tentando usar ficha da A no manual | `403 FORBIDDEN_ROLE`; `401`; `LINK_TARGET_INVALID` |

**`test_sales_confirm_checks.py`**

| # | Caso | Esperado |
|---|------|----------|
| 23 | Dois lançamentos `confirmed` da mesma empresa com o mesmo `file_hash` | `IntegrityError` `uq_sale_postings_company_file_hash` |
| 24 | Um `reversed` e um `confirmed` com o mesmo hash; vários manuais (hash nulo); mesmo hash em outra empresa | Passam |
| 25 | `alembic check` e a lista de índices da tabela | O índice parcial existe com o `WHERE` do §6.1 |

**`test_sales_confirm_concurrency.py`** (`committed_company`)

| # | Caso | Esperado |
|---|------|----------|
| 26 | Duplo clique: dois `POST /postings` simultâneos com o mesmo arquivo | Um `201` e um `409 FILE_ALREADY_POSTED`; um só lançamento; linhas do livro uma vez; contador avançou uma vez |
| 27 | Dois lançamentos diferentes simultâneos que consomem o mesmo insumo com saldo para só um | Códigos 001 e 002; a soma baixada nunca passa do saldo; a divergência no segundo; sem deadlock |
| 28 | Dois lançamentos simultâneos com insumos em ordem oposta | Terminam sem deadlock |
| 29 | Confirmação e Saída manual simultâneas no mesmo insumo | A soma baixada nunca passa do saldo; sem `500` |
