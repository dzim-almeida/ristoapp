# Purchasing 12 — Visão Geral: filtros por período e fornecedor e os cards de Compras

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`GET /purchases`); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (recebimentos); [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (índices desta spec, na migração da Onda 3); [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list`, só leitura) |
| Bloqueia     | Frontend da Visão Geral |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 12, 16 e 20; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-01 a V-03, T-03, §12, Q-04, Q-07; design aprovado (2026-12-19): "Visão Geral 01 · Compras" em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md) e [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Aprovada pelo usuário em 2026-12-19** (recomendações A de Q1 a Q4 e decisões leves da Onda 3). **Q3 A:** "valor comprado no mês" = soma do valor pago dos recebimentos ativos pela data da entrega ([perguntas da Onda 3](../README.md#perguntas-da-onda-3)).
>
> **Revisão 1 (2026-12-19) — Visão Geral desenhada, sem "Expirado":** a Visão Geral é a **lista `/compras` existente** com 4 cartões, filtros de período e fornecedor e os botões "Listas de compra" e "Fornecedores" (decisão 6 do `LINKS.md`). **Nenhum campo da API muda.** (1) **Sai o status `expired`** ([Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) Rev. 1): `status=expired` não existe no filtro (`422`), o período por criação vale só para `draft`, e "Rascunhos abertos" não exclui expirado. (2) "Recorrências" vira "Listas de compra" (V-03; texto de tela). (3) Menu ⋯ por linha, atalhos dos cartões e textos ("dezembro de 2026") são **de tela**; a linha da lista ganha `source_list` só para "CP-0047 · da lista {nome}". (4) `purchased_total` continua a soma do valor pago dos recebimentos ativos pela data da entrega (Q3 A).

## 1. Objetivo

Completar a **Visão Geral** de Compras (decisão 20): `GET /purchases` ganha os filtros de **período** e **fornecedor** (V-01; status, busca e paginação já existem) e uma rota nova devolve os **cards** do mês (V-02): compras do mês, valor comprado no mês, aguardando recebimento e rascunhos abertos. Os atalhos (V-03) são só de tela. A lista atual **é estendida**, não duplicada.

## 2. Escopo

**Dentro:** `GET /purchases` com `date_from`, `date_to`, `supplier_id`; `GET /purchases/summary`; fuso dos filtros e do mês (`America/Sao_Paulo`, Purchasing 10 D4).

**Fora:** atalhos (V-03) e disposição da tela; "Fornecedores no menu Compras" (rota e menu do frontend; pendência no [índice](../README.md#perguntas-da-onda-3)); outro mês nos cards, gráficos e séries; filtro por lista de compra ou por quem criou.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/purchasing/routers/purchases.py` | alterar | `GET /purchases/summary`, antes de `/{purchase_id}` |
| `backend/src/modules/purchasing/schemas/purchases.py` | alterar | `ListPurchasesQuery` (§5.1), `PurchasesSummaryOut` (§5.2) |
| `backend/src/modules/purchasing/services/purchase_reads.py` | alterar | Filtros novos (§6.2) e `get_summary` (§6.3) |
| `backend/src/modules/purchasing/services/periods.py` | criar | Dia e mês locais em instantes UTC, funções puras (§6.1) |
| `backend/src/modules/purchasing/database/repository.py` | alterar | `_list_filter` com período e fornecedor; `summary_counts` (§6.4) |
| `backend/src/modules/purchasing/README.md` | alterar | `services/periods.py` |
| `backend/tests/modules/purchasing/test_purchases_overview.py` | criar | Casos 01 a 26 e 30 |
| `backend/tests/modules/purchasing/test_periods.py` | criar | Casos 27 a 29 |

Base existente: `repository.list_purchases` e `_list_filter` (status, busca, ordem, página e `count` com o mesmo filtro; os filtros novos entram no mesmo `_list_filter`); `line_aggregates` sem mudança; `received_total` = soma dos recebimentos `active` (mesma regra do card de valor, Q-07, decisão 16); índices `ix_purchases_company_placed`, `ix_purchase_items_company_supplier`, `ix_purchase_receipts_company_active_received` (Purchasing 10 §6.3). Os campos novos são opcionais: o frontend atual não quebra.

## 4. Contrato da API

Prefixo `/api/v1/purchasing`; `PurchasingContext` (cozinheiro `403 FORBIDDEN_ROLE`); valores em R$ visíveis a quem entra (decisão 3).

### 4.1. `GET /purchases` — filtros novos

- `date_from` (`date`, opcional): dia local (São Paulo), inclusive. `date_to` (`date`, opcional): dia local, inclusive; antes de `date_from` → `422 VALIDATION_ERROR`, `field=date_to`. `supplier_id` (`uuid`, opcional): compras com ao menos uma linha desse fornecedor; fornecedor de outra empresa ou inexistente → lista vazia (é filtro, não recurso).
- **Data do período:** `placed_at` ("Feita em") nas Feitas, Concluídas e Canceladas; `created_at` com `status=draft`.
- Combinam entre si e com `status` e `search` (E lógico). Ordem e paginação como hoje.

### 4.2. `GET /purchases/summary` — cards

Sem parâmetros; `200 SuccessResponse[PurchasesSummaryOut]`; declarada antes de `/{purchase_id}`.

| Card (texto de tela) | Campo | Regra |
|----------------------|-------|-------|
| Compras do mês | `placed_count` | `placed_at` no mês corrente (São Paulo), status Feito ou Concluído (cancelada fora) |
| Valor comprado no mês | `purchased_total` | **Q3 A:** soma do `total_value` dos recebimentos **ativos** com `received_at` no mês corrente, de qualquer compra; estornado e substituído fora (Q-07); a correção conta o valor novo |
| Aguardando recebimento | `awaiting_receipt_count` | Compras Feitas (com ou sem "Recebendo"), de qualquer mês |
| Rascunhos abertos | `draft_count` | Rascunhos, de qualquer mês |

Mais `month` (primeiro dia do mês corrente, local).

## 5. Schemas

- **5.1** `ListPurchasesQuery` (Purchasing 02 §5) ganha `date_from: date | None`, `date_to: date | None`, `supplier_id: uuid | None`; model validator: `date_to < date_from` → erro em `date_to`.
- **5.2** `PurchasesSummaryOut`: `month: date`, `placed_count: int`, `purchased_total: Decimal` (R$, 2 casas), `awaiting_receipt_count: int`, `draft_count: int`.

## 6. Especificação técnica

### 6.1. Dias e mês locais (`services/periods.py`, puras)

`day_range(date_from, date_to, timezone)` → `[date_from 00:00 local, date_to + 1 dia 00:00 local)` em instantes UTC (`None` fica aberto); `month_range(now, timezone)` → primeiro dia do mês local de `now` e `[00:00 local do mês, 00:00 do mês seguinte)` em UTC. `timezone = DEFAULT_TIMEZONE`. O banco compara instantes (`timestamptz`): o fuso da sessão não muda o resultado (caso 30; `_shared/2026-12-16`).

### 6.2. Filtros da lista (`repository._list_filter`)

Período: `placed_at >= start AND placed_at < end` (`ix_purchases_company_placed`); com `status=draft`, `created_at`. Fornecedor: `EXISTS (SELECT 1 FROM purchase_items WHERE company_id = :company AND purchase_id = purchases.id AND supplier_id = :supplier)` (`ix_purchase_items_company_supplier`); sem consulta ao `inventory` (a FK composta impede fornecedor de outra empresa nas linhas). Mesmo filtro na página e no `count`; número de consultas igual ao de hoje: página, `count`, `line_aggregates` (caso 23).

### 6.3. Cards e 6.4. Consulta agregada

**6.4 Consulta agregada** (`repository.summary_counts`) e **6.3 Cards** (`get_summary`): `now` lido uma vez → `month_range` → `repository.summary_counts(company_id, month_start, month_end)` → `PurchasesSummaryOut` (`purchased_total` em 2 casas `ROUND_HALF_UP`). **Um `SELECT`** em `purchases` (`company_id`, `status IN ('draft','placed','completed')`) com: `count(*) FILTER (status IN ('placed','completed') AND placed_at no mês)`; `count(*) FILTER (status = 'placed')`; `count(*) FILTER (status = 'draft')`; e subconsulta escalar `coalesce(sum(total_value), 0)` de `purchase_receipts` (`company_id`, `status = 'active'`, `received_at` no mês). SQLAlchemy (`func.count().filter(...)`, `scalar_subquery()`), parametrizado; usa `ix_purchases_company_status_created` e `ix_purchase_receipts_company_active_received`.

## 7. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Estende `GET /purchases` em vez de criar uma lista da Visão Geral (a tela `/compras` ganha filtros sem trocar de rota) |
| D2 | Cards em `GET /purchases/summary`, uma consulta (V2 §12; precedente `/members/summary`; o `/overview/summary` do acordo era esboço) |
| D3 | Período pela data da compra (`placed_at`); rascunho pela criação |
| D4 | Valor comprado = recebimentos ativos pela data da entrega (Q3 A, 2026-12-19; estorno e correção já se refletem) |
| D5 | Compras do mês sem as canceladas; aguardando recebimento e rascunhos sem limite de mês |
| D6 | Fuso `America/Sao_Paulo` nos filtros e no mês (Purchasing 10 D4) |
| D7 | Fornecedor de outra empresa no filtro: lista vazia, sem `404` (é filtro; nada vaza) |

## 8. Ajustes em outras specs e docs (ao concluir)

[Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (nota: período, fornecedor, rota `summary`); `docs/purchasing/ACORDO.md` §4 (`/overview/summary` virou `GET /purchases/summary`); `SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

## 9. Critérios de aceite

- [x] Filtros de período e fornecedor na lista, combinados com status, busca e paginação, com o total certo (casos 01 a 12).
- [x] Cards com as regras do §4.2, inclusive estornos, correções e virada de mês em São Paulo (casos 13 a 21).
- [x] Cozinheiro `403`; nada de outra empresa nos filtros nem nos cards (casos 22, 24, 25).
- [x] Número fixo de consultas na lista e uma consulta nos cards (casos 23, 26).
- [x] Suíte completa do backend verde.

## 10. Casos de teste

`now` fixo nos testes, em UTC.

### `test_purchases_overview.py`

| # | Caso | Esperado |
|---|------|----------|
| 01 | `date_from=2026-12-01&date_to=2026-12-31` com compras Feitas em 30/11, 01/12 e 31/12 | As de 01/12 e 31/12 |
| 02 | Compra Feita em 31/12 às 23:30 em São Paulo (01/01 02:30 UTC) | Entra em `date_to=2026-12-31`; não entra em `date_from=2027-01-01` |
| 03 | Só `date_from`; só `date_to` | Período aberto do outro lado |
| 04 | `date_to` antes de `date_from` | `422 VALIDATION_ERROR`, `field=date_to` |
| 05 | `date_from=2026-13-01` | `422` |
| 06 | `status=draft` com período | Pela criação do rascunho |
| 07 | `status=expired` | `422 VALIDATION_ERROR` (o status não existe mais, Revisão 1) |
| 08 | `supplier_id=F` com compras: só F; F e G; só G; sem fornecedor | As duas primeiras |
| 09 | `supplier_id` de um fornecedor da empresa B | `200`, lista vazia, `total_items=0` |
| 10 | `supplier_id` + período + `status=completed` + `search` | Interseção; `total_items` igual à interseção |
| 11 | Paginação com filtros (25 compras, `page_size=10`, página 3) | 5 itens, `total_pages=3` |
| 12 | Sem filtros novos | Igual à lista da Purchasing 02 (regressão) |
| 13 | Cards sem nenhuma compra | Zeros; `purchased_total="0.00"`; `month` = 01/12/2026 |
| 14 | Feitas no mês: 2 Feitas, 1 Concluída, 1 Cancelada; 1 Feita no mês anterior | `placed_count=3` |
| 15 | Recebimentos ativos no mês de R$ 70,00 e R$ 50,00 (de compras de meses diferentes) | `purchased_total="120.00"` |
| 16 | Recebimento estornado no mês | Fora da soma |
| 17 | Recebimento de R$ 70,00 corrigido para R$ 64,00 | Conta R$ 64,00 |
| 18 | Entrega em 30/11 às 23:30 em São Paulo (01/12 02:30 UTC) | Fora de dezembro; dentro de novembro |
| 19 | 2 Feitas (uma Recebendo), 1 Concluída | `awaiting_receipt_count=2` |
| 20 | 2 rascunhos, 1 Feita e 1 Cancelada | `draft_count=2` |
| 21 | `now` = 01/01/2027 01:00 em São Paulo | `month` = 01/01/2027; dezembro fora dos dois primeiros cards |
| 22 | Cozinheiro em `summary` | `403 FORBIDDEN_ROLE` |
| 23 | Lista com 1 e 20 compras, com e sem filtros | Mesmo número de consultas |
| 24 | Compras e recebimentos da empresa B | Fora dos cards da A |
| 25 | Compras da empresa B com o mesmo fornecedor-alvo do filtro | Fora da lista da A |
| 26 | `summary` | Uma consulta |

### `test_periods.py` (funções puras; o caso 30 usa o banco e fica em `test_purchases_overview.py`)

| # | Caso | Esperado |
|---|------|----------|
| 27 | `day_range(01/12, 31/12)` em São Paulo | `[2026-12-01T03:00Z, 2027-01-01T03:00Z)` |
| 28 | `day_range(None, None)` | `(None, None)` |
| 29 | `month_range` em 31/12 23:59 local e em 01/01 00:00 local | Dezembro; janeiro |
| 30 | Caso 01 da lista com a sessão do banco em `America/Sao_Paulo` | Mesmo resultado |

> **Revisão 2 (2026-12-19) — notas da implementação (sem mudar contrato):**
> 1. `get_summary` aceita `now` opcional (a rota lê o relógio): os casos 13 a 21 chamam o serviço com `now` fixo; a virada de mês e o fuso são provados em `test_periods.py` e nos casos 18 e 21.
> 2. O caso 26 conta as consultas a `purchases` (uma só, com a soma dos recebimentos como subconsulta); as de autenticação não entram.
> 3. Casos 02 e 18 usam instantes UTC na borda de São Paulo; o caso 30 põe a sessão do banco em `America/Sao_Paulo` com `SET LOCAL`.
