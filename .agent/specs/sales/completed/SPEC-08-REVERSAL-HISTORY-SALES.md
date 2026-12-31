# Sales 08 — Estorno do lançamento e histórico de Vendas

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-19) |
| Camada       | Backend (FastAPI) |
| Dependências | Sales 06, Transactions 18 |
| Bloqueia     | Sales 10, Sales 15 |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 8, 23, 32 e 34; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); Figma "Histórico de Vendas" (`640:2`), "Resultado do Lançamento" (`654:2`) e "Estornar Lançamento - Diálogo" (`654:419`); [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.8 |

> **Revisão (2026-12-31) — planejada, ainda não implementada ([acordo da remodelagem](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md)):** lista e detalhe ganham o faturamento e a situação dele ([Sales 31](../SPEC-31-INCOMPLETE-REVENUE-SALES.md)); o filtro usa a data das vendas, os cartões o mesmo recorte e a busca acha produto ([Sales 39](../SPEC-39-HISTORY-FILTERS-SALES.md), 261 a 263).

> **Revisão (2026-12-30) — período repetido:** o detalhe ganha `pending_overlaps` e `pending_overlaps_total`, e a rota `POST /postings/{posting_id}/overlap-confirmation` declara que são vendas diferentes ([Sales 27](./SPEC-27-OVERLAP-CONFIRMATION-SALES.md), decisões 216 e 217).
>
> **Revisão 3 (2026-12-01) — série da contagem e da etiqueta:** o cancelamento pede só a justificativa, sem senha, e não toca no livro-razão; histórico, cartões e resultado sem estoque nem divergência ([Sales 20](./SPEC-20-ANALYTIC-SALES-SALES.md)). O texto abaixo é o contrato original.
>
> **Revisão 1 (2026-11-19) — implementação:** (1) **Senha vazia ou longa demais:** o caso 20 e o critério de aceite pedem `INVALID_PASSWORD` nos três; venceu o caso: o schema aceita qualquer texto e o serviço confere o tamanho antes do Argon2 (senha acima de 128 nunca chega ao hash). (2) A busca casa o código ("VD-2026-004", "2026-004", sem caixa) e o nome do arquivo sem acento (`translate` no banco, termo por `normalize_name`). (3) `items_with_shortfall` é 0 para estornado. (4) Concorrência: o caso 34 foi provado falhando sem a trava das linhas antes dos insumos; o caso 33 passa sem a trava do lançamento porque a trava das linhas e o `SaleReversalConflictError` (Transactions 18) também barram o segundo estorno. (5) O caso 32 usa um segundo admin com senha real (o Admin A das fixtures não tem hash Argon2). (6) Fora da lista: `schemas/history.py` (os schemas do §5).
>
> **Revisão 2 (2026-11-19) — revisão de código:** a busca do histórico escapa `%` e `_` (`escape_like`). Teste novo em `test_sales_history_api.py`.
>
> **Revisão 4 (2026-12-04) — F18 da verificação ponta a ponta, aprovada pelo usuário:** no caso 29, o estorno do lançamento passa a contar uma vez em `reversals_count` (Transactions 03, Revisão 4).

## 1. Objetivo

(1) **Histórico** (`GET /postings`) e **cartões do topo** (`GET /postings/summary`) da tela Vendas. (2) **Resultado** (`GET /postings/{posting_id}`): o lançamento como gravado, com o estado atual do estoque dos insumos. (3) **Estorno do lançamento inteiro** (`POST /postings/{posting_id}/reversal`): **senha do admin** e justificativa (decisão 8; ADR-001, decisão 2); desfaz todas as linhas do livro por `reverse_sale_posting` (Transactions 18), encerra as divergências pendentes e libera o arquivo para novo envio (decisão 23).

## 2. Escopo

**Dentro:** as quatro rotas, a conferência da senha, o encerramento das divergências, os filtros e os cartões.

**Fora:** a regra do estorno no livro (Transactions 18); as telas (Sales 10, 14 e 15); estorno parcial de lançamento (não existe, decisão 8).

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

Fatos conferidos: o estorno de movimentação do `inventory` confere a senha **antes** de travar (Argon2 é lento) e responde `INVALID_PASSWORD` `422`, nunca `401` (o frontend lê `401` como sessão expirada, acordo §4.3); `ReversalRequest` tem `password` (1 a `PASSWORD_MAX_LENGTH`, `repr=False`) e `reason`. A senha é conferida por `auth.public.verify_user_password(session, user_id=, company_id=, password=)`, que devolve `True` só se a senha está certa **e** a sessão ainda vale para a empresa. `inventory.reverse_sale_posting` levanta `InventoryContractError` quando o lançamento **não tem linha de consumo no livro** e `SaleReversalConflictError` se já estornado: sem cobertura em nenhum insumo, o `sales` **não chama** o contrato (§6.4). O motivo de uma linha do livro cabe 500 caracteres; "Estorno de VD-2026-004: <justificativa>" tem no máximo 440. O quadro Vendas (`640:2`) tem quatro cartões ("LANÇAMENTOS NO MÊS", "CONSUMO NO PERÍODO", "COBERTURA DA RECEITA", "DIVERGÊNCIAS ABERTAS"), filtros (busca, situação, origem, período) e colunas Lançamento, Período, Cobertura (receita e unidades), Insumos ("N com divergência" ou "sem divergência"), Situação e Responsável; origem como "Excel · 169 produtos", "CSV · 171 produtos", "Manual · 12 itens". `sale_postings` não guarda o formato: derivado da extensão de `file_name`.

## 4. Contrato da API

Prefixo `/api/v1/sales`, só admin, `no-store`.

| Rota | O que faz |
|------|-----------|
| `GET /postings` | Histórico paginado (`PaginatedResponse[PostingListOut]`), do mais recente para o mais antigo |
| `GET /postings/summary` | Cartões do topo (`SuccessResponse[PostingsSummaryOut]`) |
| `GET /postings/{posting_id}` | Resultado (`SuccessResponse[PostingDetailOut]`) |
| `POST /postings/{posting_id}/reversal` | Corpo `ReversalIn`; `200` `SuccessResponse[PostingDetailOut]` já estornado |

Filtros de `GET /postings` e `/postings/summary`: `status` (`confirmed`·`reversed`), `source` (`file`·`manual`), `search` (código do lançamento — "VD-2026-004", "2026-004" — ou nome do arquivo, sem caixa nem acento, até 120 caracteres), `confirmed_from` (inclusive) e `confirmed_to` (exclusivo), ambos com fuso; em `summary` só `confirmed_from` e `confirmed_to` valem.

| Código | Status | Quando | Mensagem |
|--------|--------|--------|----------|
| `POSTING_NOT_FOUND` | 404 | Inexistente ou de outra empresa | "Lançamento não encontrado." |
| `INVALID_PASSWORD` | 422 | Senha incorreta (`field` `password`) | "Senha incorreta." |
| `POSTING_ALREADY_REVERSED` | 409 | Já estornado, inclusive na corrida | "Este lançamento já foi estornado." |
| `VALIDATION_ERROR` | 422 | Justificativa com menos de 10 ou mais de 400 caracteres; corpo fora do formato | — |

## 5. Schemas

| Schema | Campos |
|--------|--------|
| `PostingListOut` | `id`, `code`, `status`, `source`, `file_format` (`csv`·`xlsx`·`None` no manual; pela extensão do nome), `products_count` ("169 produtos" / "12 itens"), `period_start`, `period_end`, `confirmed_at`, `created_by_name`, `revenue_percent` e `units_percent` (cobertura; `None` sem receita), `items_count` (linhas do lançamento), `items_with_shortfall` (com divergência pendente agora), `reversed_at`, `reversed_by_name` |
| `PostingsSummaryOut` | `month_postings` (confirmados, não estornados, no mês UTC atual), `last_period_start`/`last_period_end` (do último confirmado), `consumption_value` (2 casas: confirmados em `confirmed_from..confirmed_to`, tudo se ausentes, com suas resoluções), `last_revenue_percent` (cobertura do último confirmado), `open_shortfall_items` (insumos com divergência pendente, todos os lançamentos), `open_shortfall_postings` |
| `PostingReversalOut` | `reversed_at`, `reversed_by_name`, `reason` |
| `ResolutionLineOut` | `item_id`, `name`, `quantity` (exibição), `total_value` (2 casas), `resolved_by_name`, `created_at` |
| `PostingDetailOut` | herda `PostingOut` (Sales 06 §5) e acrescenta `reversal` (preenchido se `reversed`) e `resolutions` (`ResolutionLineOut[]`: resoluções aplicadas ao lançamento). Os itens mantêm os números da confirmação; `balance_now`, `level_now` e `below_minimum` são lidos ao vivo; `shortfall − resolved` é a parte pendente |
| `ReversalIn` | `extra="forbid"`; `password` (1 a `PASSWORD_MAX_LENGTH`, `repr=False`, como digitada, sem `strip`), `reason` (aparada, 10 a 400) |

## 6. Especificação técnica

### 6.1. `constants.py` e 6.2. `errors.py`

`REVERSAL_REASON = "Estorno de {code}: {reason}"` (motivo de cada linha de estorno, PT-BR). `posting_not_found()` (`404`), `posting_already_reversed()` (`409`), `invalid_password()` (`422`, `field` `password`, código **`INVALID_PASSWORD`**, a mesma resposta do estorno de movimentação).

### 6.3. `services/history.py`

- **`list_postings`:** filtros do §4 no repositório; ordem `confirmed_at DESC, id DESC`; percentuais da cobertura guardada (`covered ÷ total × 100`, 1 casa); `items_with_shortfall` conta linhas com `shortfall − resolved_quantity > 0` e `cancelled_at` nulo; `products_count` conta `sale_posting_products`. Sem N+1: agregados por `GROUP BY posting_id` para a página.
- **`get_summary`:** os sete campos; `consumption_value` soma `consumption_value` dos confirmados no período mais `sale_shortfall_resolutions.total_value` deles; estornados nunca entram.
- **`get_posting`:** `PostingDetailOut`; quantidades em unidade de exibição; `balance_now`, `level_now` e `below_minimum` de `inventory.get_stock_items`; `404` se não é da empresa.

### 6.4. `services/reversing.py`

`reverse_posting(session, ctx, posting_id, payload) -> PostingDetailOut`:
1. `get_posting` sem travar → `404`.
2. **Senha antes de travar:** `auth.public.verify_user_password(...)`; falso → log `sales_reversal_password_rejected` (`company_id`, `posting_id`, `actor_id`) e `invalid_password()`.
3. Trava o lançamento (`FOR UPDATE`); `reversed` → `posting_already_reversed()`. Depois trava **todas as linhas do lançamento** (`FOR UPDATE`, por `item_id`) **antes** do contrato do estoque: a resolução (Sales 07) trava as linhas pendentes de um insumo antes do insumo; sem esta ordem, estorno e resolução simultâneos formariam um ciclo. As duas rotas têm **uma** linha em comum (o insumo no lançamento), então travar as linhas primeiro nas duas não cria ciclo.
4. Se alguma linha tem `posted > 0` ou `resolved_quantity > 0`: `inventory.reverse_sale_posting(session, ctx, StockReference(SALES, posting.id, posting.code), reason=REVERSAL_REASON.format(...))`; `SaleReversalConflictError` → `posting_already_reversed()`. Sem linha de consumo o contrato **não** é chamado.
5. Marca `status = reversed`, `reversed_at = now(UTC)`, `reversed_by = ctx.user_id`, `reversed_by_name = ctx.name`, `reversal_reason`; `cancelled_at = now` em **todas** as linhas (encerra as divergências, ADR-001 §4.2). `flush` e `commit` únicos (a recodificação transparente da senha, Auth 16, vai no mesmo `commit`).
6. Log `sales_posting_reversed` (`company_id`, `actor_id`, `posting_id`, linhas estornadas; sem valores nem justificativa). Devolve `PostingDetailOut`.

O arquivo estornado pode ser enviado de novo (o índice único parcial da Sales 06 só vale para `confirmed`).

### 6.5. `database/repository.py`

`list_postings(...)` (com agregados da página), `summary_figures(...)`, `get_posting(session, *, company_id, posting_id, for_update=False)`, `cancel_lines(session, *, posting_id, at)`, `resolutions_of(...)`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A senha é conferida antes de travar o lançamento (Argon2 lento) |
| D2 | `INVALID_PASSWORD` é `422`, nunca `401` (acordo §4.3) |
| D3 | Lançamento sem linha no livro é estornado sem chamar o `inventory` (o contrato recusa conjunto vazio; o lançamento ainda precisa ser estornado e as divergências encerradas) |
| D4 | O estorno cancela **todas** as linhas (`cancelled_at`): as divergências pendentes deixam de existir (ADR-001) |
| D5 | O formato do arquivo vem da extensão do nome (sem coluna nova nem migração) |
| D6 | "No mês" usa o mês UTC (F10) |
| D7 | `consumption_value` do cartão soma também as resoluções (baixam estoque depois da confirmação) |
| D8 | O cartão "Cobertura" é a do último lançamento confirmado ("Último lançamento" no frame) |
| D9 | O estorno trava as linhas do lançamento antes dos insumos, na mesma ordem da resolução (sem deadlock) |

## 8. Ajustes em outras specs e regras

**Sales 06:** `PostingOut` é a base do `PostingDetailOut`, sem alteração. **Sales 07:** ignora linhas com `cancelled_at` (previsto). **Acordo:** nota de que o estorno de lançamento sem linha no livro não chama o `inventory` (D3). Nenhum teste existente quebra.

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
