# Purchasing 12 — Visão Geral: filtros por período e fornecedor e os cards de Compras

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Backend (FastAPI) |
| Dependências | [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (`GET /purchases`); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (recebimentos); [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (índices desta spec, na migração da Onda 3); [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list` nas linhas da lista, só leitura) |
| Bloqueia     | Spec de frontend da Visão Geral (fase 4) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 12, 16 e 20; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-01 a V-03, T-03, §12 ("lista e cards: paginação e contagem no servidor, em uma consulta agregada"), Q-04, Q-07. **Design aprovado (2026-12-19):** frame "Visão Geral 01 · Compras" em [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md); mudanças em [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) |

> **Aprovada pelo usuário em 2026-12-19**, com as recomendações A de Q1 a Q4 e as decisões leves da Onda 3. **Q3 A** (o que é "valor comprado no mês") (soma do valor pago dos recebimentos ativos pela data da entrega). Ver o índice, [perguntas da Onda 3](../README.md#perguntas-da-onda-3).

> **Revisão 1 (2026-12-19) — Visão Geral desenhada, sem "Expirado" (design da Onda 3, usuário):** o design aprovou a Visão Geral como a **lista `/compras` existente** com os 4 cartões (`BaseStatCard`), os filtros de período e fornecedor e os botões "Listas de compra" e "Fornecedores" no cabeçalho (decisão 6 do [`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)). **Nenhum campo da API muda.** O que muda nesta spec:
> 1. **Sai o status `expired`** (a recorrência não gera mais rascunho, [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) Revisão 1): `status=expired` deixa de existir no filtro (`422`), o período por criação vale só para `draft`, e o card "Rascunhos abertos" não precisa excluir o expirado.
> 2. **Nome do atalho:** "Recorrências" vira "Listas de compra" (V-03; só texto de tela).
> 3. **Menu ⋯ por linha** (Abrir compra, Receber entrega, Cancelar compra), os atalhos dos cartões ("Ver compras feitas", "Ver rascunhos") e os textos ("dezembro de 2026", "entregas recebidas em dezembro") são **de tela**: a spec de frontend da Onda 3 os desenha. A linha da lista ganha `source_list` da Purchasing 11, só para escrever "CP-0047 · da lista {nome}".
> 4. O desenho não pede nenhum campo novo nos cartões: `purchased_total` continua a soma do valor pago dos recebimentos ativos pela data da entrega (Q3 A).

---

## 1. Objetivo

Completar a **Visão Geral** de Compras (decisão 20): a lista das compras feitas ganha os filtros de **período** e **fornecedor** (V-01; status, busca e paginação já existem desde a Purchasing 02), e uma rota nova devolve os **cards** do mês (V-02): compras do mês, valor comprado no mês, aguardando recebimento e rascunhos abertos. Os atalhos (V-03: Nova compra, Listas de compra, Fornecedores) são só de tela. A lista atual **é estendida**, não duplicada: `GET /purchases` continua a única lista de compras.

## 2. Escopo

**Dentro do escopo**
- `GET /purchases` com `date_from`, `date_to` e `supplier_id`.
- `GET /purchases/summary` (cards).
- Fuso dos filtros e do mês (`America/Sao_Paulo`, como a lista de compra, Purchasing 10 D4).

**Fora do escopo**
- Atalhos (V-03) e a disposição da tela: spec de frontend.
- "Fornecedores no menu Compras" (acordo §3, consequências): rota e menu do frontend, sem backend; pendência registrada no [índice](../README.md#perguntas-da-onda-3) para o design.
- Escolher outro mês nos cards, gráficos e séries por mês: fora (V-02 pede o mês corrente).
- Filtro por lista de compra ou por quem criou: fora (V-01 não pede).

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

Conferido no código (2026-12-19):
- `repository.list_purchases` e `_list_filter` (`database/repository.py`): filtro de status (sem status: tudo menos rascunho), busca por nome normalizado ou código, ordem `created_at` desc (rascunho por `updated_at`), página e `count` com o mesmo filtro. Os filtros novos entram no mesmo `_list_filter`, para a página e o total.
- `line_aggregates` agrega as linhas da página numa consulta (Purchasing 02 §6.7): sem mudança.
- `received_total` da compra = soma dos recebimentos `active` (Purchasing 04 §5.2): a mesma regra do card de valor (Q-07, decisão 16).
- Índices da Onda 3 (Purchasing 10 §6.3): `ix_purchases_company_placed`, `ix_purchase_items_company_supplier`, `ix_purchase_receipts_company_active_received`.
- O frontend já envia `status`, `search`, `page` e `page_size` (Purchasing 05 de frontend); os campos novos são opcionais: nada quebra.

## 4. Contrato da API

Prefixo `/api/v1/purchasing`. `PurchasingContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Valores em R$ visíveis a quem entra (decisão 3).

### 4.1. `GET /purchases` — filtros novos

| Parâmetro | Tipo | Regra |
|-----------|------|-------|
| `date_from` | `date` (`YYYY-MM-DD`) | Opcional. Dia local (São Paulo), inclusive |
| `date_to` | `date` | Opcional. Dia local, inclusive; não antes de `date_from` |
| `supplier_id` | `uuid` | Opcional. Compras com ao menos uma linha desse fornecedor (o Pedido dele). Fornecedor de outra empresa ou inexistente: lista vazia (é filtro, não recurso) |

- **De que data é o período:** da **data da compra** (`placed_at`, "Feita em") nas compras Feitas, Concluídas e Canceladas, e da **criação** (`created_at`) com `status=draft` (rascunho não tem `placed_at`).
- Combinam entre si e com `status` e `search` (E lógico). Ordem e paginação como hoje.
- `date_to` antes de `date_from` → `422 VALIDATION_ERROR`, `field=date_to`.

### 4.2. `GET /purchases/summary` — cards da Visão Geral

Sem parâmetros. `200 SuccessResponse[PurchasesSummaryOut]`. Declarada antes de `/{purchase_id}` (`api-contract.md` §1.4).

| Card (texto de tela, aguarda o design) | Campo | Regra |
|----------------------------------------|-------|-------|
| Compras do mês | `placed_count` | Compras com `placed_at` no mês corrente (São Paulo) e status Feito ou Concluído (cancelada fora) |
| Valor comprado no mês | `purchased_total` | **Q3 A:** soma do `total_value` dos recebimentos **ativos** com `received_at` (data da entrega) no mês corrente, de qualquer compra; estornado e substituído fora (Q-07); a correção conta o valor novo |
| Aguardando recebimento | `awaiting_receipt_count` | Compras Feitas (com ou sem "Recebendo"), de qualquer mês |
| Rascunhos abertos | `draft_count` | Compras em rascunho, de qualquer mês |

Mais `month` (o primeiro dia do mês corrente, local) para a tela escrever "dezembro de 2026".

## 5. Schemas

### 5.1. `ListPurchasesQuery` (Purchasing 02 §5)

```python
class ListPurchasesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: PurchaseDisplayStatus | None = None
    search: SearchText | None = None
    date_from: date | None = None  # local day (America/Sao_Paulo), inclusive
    date_to: date | None = None  # local day, inclusive
    supplier_id: uuid.UUID | None = None
    # model validator: date_to < date_from -> PydanticCustomError on date_to (422 VALIDATION_ERROR, field date_to)
```

### 5.2. `PurchasesSummaryOut`

```python
class PurchasesSummaryOut(BaseModel):
    month: date  # first day of the current month, local
    placed_count: int
    purchased_total: Decimal  # R$, 2 places
    awaiting_receipt_count: int
    draft_count: int
```

## 6. Especificação técnica

### 6.1. Dias e mês locais (`services/periods.py`, funções puras)

```python
def day_range(date_from: date | None, date_to: date | None, timezone: str) -> tuple[datetime | None, datetime | None]:
    """[date_from 00:00 local, date_to + 1 day 00:00 local) as UTC instants; None stays open."""


def month_range(now: datetime, timezone: str) -> tuple[date, datetime, datetime]:
    """The first day of the local month of `now` and [its 00:00 local, next month's 00:00 local) in UTC."""
```

`timezone = DEFAULT_TIMEZONE` (Purchasing 10 §6.1). O banco compara instantes (`timestamptz`): o fuso da sessão do banco não muda o resultado (caso 30; `_shared/2026-12-16`).

### 6.2. Filtros da lista (`repository._list_filter`)

- Período: `Purchase.placed_at >= start AND Purchase.placed_at < end` (`ix_purchases_company_placed`); com `status=draft`, `Purchase.created_at` no lugar.
- Fornecedor: `EXISTS (SELECT 1 FROM purchase_items WHERE company_id = :company AND purchase_id = purchases.id AND supplier_id = :supplier)` (`ix_purchase_items_company_supplier`). Sem consulta ao `inventory`: o fornecedor de outra empresa nunca está nas linhas desta (FK composta).
- O mesmo filtro na página e no `count` (um só `_list_filter`). Número de consultas igual ao de hoje: página, `count` e `line_aggregates` (caso 23).

### 6.3. Cards (`purchase_reads.get_summary`)

`now` lido uma vez → `month_range(now, DEFAULT_TIMEZONE)` → `repository.summary_counts(company_id, month_start, month_end)` → `PurchasesSummaryOut` com `purchased_total` em 2 casas (`ROUND_HALF_UP`).

### 6.4. Uma consulta agregada (`repository.summary_counts`)

```sql
SELECT
  count(*) FILTER (WHERE status IN ('placed', 'completed') AND placed_at >= :start AND placed_at < :end),
  count(*) FILTER (WHERE status = 'placed'),
  count(*) FILTER (WHERE status = 'draft'),
  (SELECT coalesce(sum(total_value), 0) FROM purchase_receipts
    WHERE company_id = :company AND status = 'active' AND received_at >= :start AND received_at < :end)
FROM purchases
WHERE company_id = :company AND status IN ('draft', 'placed', 'completed')
```

Um `SELECT` (a soma é subconsulta escalar), montado com SQLAlchemy (`func.count().filter(...)`, `scalar_subquery()`), parametrizado. Usa `ix_purchases_company_status_created` e `ix_purchase_receipts_company_active_received`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Estende `GET /purchases` em vez de criar uma lista da Visão Geral | Uma lista só de compras (Purchasing 02 §4.2); a tela de `/compras` (Purchasing 05) ganha os filtros sem trocar de rota |
| D2 | Cards em `GET /purchases/summary`, uma consulta | V2 §12; precedente `/members/summary` (`api-contract.md` §1.4). O esboço do acordo (`/overview/summary`) era esboço (acordo §4: "as specs fecham") |
| D3 | Período pela data da compra (`placed_at`); rascunho pela criação | "Compras feitas" (V-01) se datam pelo "Feito"; rascunho não tem essa data |
| D4 | Valor comprado = recebimentos ativos pela data da entrega | **Q3 A (aprovada em 2026-12-19).** É o que entrou no estoque e foi pago no mês; estorno e correção já se refletem (Q-07, decisão 16) |
| D5 | Compras do mês sem as canceladas; aguardando recebimento e rascunhos sem limite de mês | "Do mês" está só nos dois primeiros cards (V-02); o que está pendente vale enquanto estiver pendente |
| D6 | Fuso `America/Sao_Paulo` nos filtros e no mês | O mesmo da lista de compra (Purchasing 10 D4) e da Contagem |
| D7 | Fornecedor de outra empresa no filtro: lista vazia, sem `404` | É filtro de lista, não leitura de recurso; nada vaza (a FK composta impede a linha) |

## 8. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md): nota de revisão — `ListPurchasesQuery` com período e fornecedor; rota `summary`.
- `docs/purchasing/ACORDO.md` §4: `/overview/summary` virou `GET /purchases/summary` (nota, ao concluir).
- `docs/purchasing/SUMMARY.md`, `CHANGELOG.md`; [índice](../README.md).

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
