# Dashboard 06 — Compras e pendências: `GET /dashboard/purchases-pending`

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog (escrita em 2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (período, `uses_sales`) e 02 (`services/purchases.py`); Inventory 37 (`get_stock_position`); Stock-Count 29 (`get_count_pendings`); Sales 22 (`get_sales_status`); `list_expiry_alerts` do `inventory.public` (já existe na `feat/count-and-label`) |
| Bloqueia     | Dashboard 12 |
| Referência   | [Acordo do dashboard](../../docs/dashboard/ACORDO.md) decisões 26 a 28, 42, 49, 57 e 58; mapa dos campos: "Maiores compras" e "Pendências" |

> **Revisão 1 (2026-12-04) — decisões 57 e 58 do acordo:** entra a pendência "Validade a revisar" (`expiry_reviews`), e a lista que confere as compras pede os estornos.

---

## 1. Objetivo

A seção "Compras e Pendências" (decisão 26) tem dois cards. **"Maiores compras do período"** lista os 5 insumos de maior valor recebido, com a mesma base do card "Compras recebidas" (data de recebimento, estornos descontados; decisão 27). **"Pendências"** mostra só o que pede ação, **de hoje**, fora do seletor (decisão 28): contagens aguardando validação, contagens atrasadas, vendas atrasadas ("lançadas até DD/MM"), insumos com saldo sem custo e validade a revisar (decisão 57).

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/purchases-pending` com o período e os schemas da §5.
- Reaproveitar a soma líquida de compras da Dashboard 02 (`services/purchases.py`).

**Fora do escopo**
- Fornecedor: não existe em nenhum model (F10); fica para o módulo Compras.
- A tela de destino de cada pendência (já existem) e os filtros novos de Estoque (Inventory 41).
- Esconder a pendência zerada e escolher a mensagem "Nenhuma pendência": o backend devolve os números e `total`; o frontend desenha (decisões 28 e 49).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/purchases_pending.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/purchases_pending.py` | criar | `get_purchases_pending` (§6) |
| `backend/src/modules/dashboard/routers/purchases_pending.py` | criar | `GET /dashboard/purchases-pending` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_purchases_pending.py` | criar | Casos 1 a 26 (§10) |

Conferido no código (2026-12-03):
- `get_period_ledger_totals` devolve a soma por insumo, tipo e estorno; a compra entra como `MovementType.PURCHASE` e o estorno de compra vem com o tipo da original e sinal contrário (Dashboard 02 §6.3). `get_stock_items(session, ctx, item_ids)` devolve `StockItemInfo` (nome, unidade de exibição) em uma consulta.
- `SalesStatusOut` (Sales 09) traz `posted_until`, `rhythm`, `today`, `days_behind` e `overdue` (regra estrita: semanal com 9 dias não atrasa, com 10 atrasa; falso sem lançamento).
- `CountPendings` (Stock-Count 29) traz `awaiting_validation`, `overdue` e `last_complete_count_at`, os mesmos números de `GET /stock-count/overview`.
- `inventory.public.list_expiry_alerts(session, ctx)` devolve os avisos de validade ainda não vistos, os mesmos de `GET /production/expiry-alerts` (a rota de Produções só repassa a lista). Ela faz uma consulta por aviso para achar o lote da ordem.
- `StockPosition.items_without_cost` (Inventory 37) conta insumos com saldo positivo e sem custo médio, ativos e inativos, e é o total do filtro `without_cost=true` do Estoque.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/purchases-pending` | `admin` | `200` com `SuccessResponse[PurchasesPendingOut]` |

Query: a do período (Dashboard 01 §4), que só "Maiores compras" usa. Erros: `403 FORBIDDEN_ROLE`, `422 DASHBOARD_PERIOD_INVALID`.

## 5. Schemas

```python
class PurchaseRow(BaseModel):
    rank: int                      # 1 = largest
    stock_item_id: uuid.UUID
    name: str
    unit: str                      # display unit of the item
    value: Decimal                 # R$, 2 places, net of reversals
    share_percent: Decimal | None  # value / total_value x 100, 1 place

class PurchasesBlock(BaseModel):
    state: Literal["ready", "no_purchases"]   # no_purchases: "Nenhuma compra no período"
    total_value: Decimal                       # the same number as "Compras recebidas" (Dashboard 02)
    items_with_purchases: int                  # items with net value above zero
    top: list[PurchaseRow]                     # the 5 largest

class SalesPending(BaseModel):
    posted_until: date                         # "lançadas até DD/MM"
    days_behind: int
    rhythm: str                                # the configured rhythm of the sales

class PendingsBlock(BaseModel):
    as_of: datetime                            # now: "hoje"
    counts_awaiting_validation: int
    counts_overdue: int
    sales_overdue: SalesPending | None         # None: not overdue, or the restaurant never posted sales (decision 42)
    items_without_cost: int
    expiry_reviews: int                        # expiry alerts of label readings not yet seen (decision 57)
    total: int                                 # how many of the five are above zero (sales count as one when overdue)

class PurchasesPendingOut(BaseModel):
    generated_at: datetime
    period: PeriodOut
    uses_sales: bool
    purchases: PurchasesBlock
    pendings: PendingsBlock
```

## 6. Especificação técnica

`get_purchases_pending(session, ctx, query)` usa `load_period` (Dashboard 01) e lê em sequência.

### 6.1. Maiores compras

1. `totals = get_period_ledger_totals(session, ctx, start=start_at − 1 µs, end=end_at − 1 µs)`, o mesmo intervalo da Dashboard 02 (`[start_at, end_at)` pela data do fato).
2. `purchases_by_item(totals)`: soma de `value` das linhas `PURCHASE` por insumo, estornos incluídos (valor líquido).
3. `total_value`: a soma líquida de **todos** os insumos (igual ao card "Compras recebidas"); `items_with_purchases`: insumos com valor líquido **maior que zero**.
4. `top`: os 5 insumos de maior valor líquido positivo, por valor decrescente e depois `stock_item_id`; `rank` de 1 a 5. Os nomes e as unidades vêm de **uma** chamada a `get_stock_items` com os 5 ids. `share_percent = value / total_value × 100` (1 casa, meio para cima) com `total_value > 0`, senão `None`.
5. `state = no_purchases` quando `items_with_purchases == 0`; `top` vazio nesse caso.

Estorno de compra de um insumo cuja compra caiu em **outro** período deixa o valor líquido dele negativo neste; ele não aparece em `top`, mas entra em `total_value` (o card de compras faz a mesma soma, D2).

### 6.2. Pendências (hoje, ignoram o período)

- `get_count_pendings(session, ctx)` → `counts_awaiting_validation` e `counts_overdue`.
- `uses_sales` (Dashboard 01 §6.3). Com `uses_sales` e `get_sales_status(...).overdue` verdadeiro: `sales_overdue = SalesPending(posted_until, days_behind, rhythm)`. Quem nunca lançou venda, ou quem está em dia, recebe `sales_overdue = None` (decisões 28 e 42).
- `get_stock_position(session, ctx).items_without_cost` → `items_without_cost`.
- `len(list_expiry_alerts(session, ctx))` → `expiry_reviews`.
- `total`: quantas das cinco são maiores que zero (`counts_awaiting_validation`, `counts_overdue`, `sales_overdue`, `items_without_cost`, `expiry_reviews`); "Nenhuma pendência" é `total == 0`.

Cada número abre a tela dele (frontend): contagens (Visão Geral), Vendas, Estoque com `without_cost=true` (Inventory 41) e a fila de validade em Produções (Production 23). `as_of` é o relógio do servidor. Sem escrita nem commit; tudo por `ctx.company_id`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A soma líquida de compras fica em `services/purchases.py`, usada por esta rota e pela Dashboard 02 | Decisão 27: as "Maiores compras" têm a mesma base do card; uma função garante o mesmo número |
| D2 | `total_value` soma todos os insumos, inclusive os de valor líquido negativo; `top` só os positivos | O total precisa bater com o card "Compras recebidas" e com a lista de Movimentações; só o ranking esconde o negativo |
| D3 | Empate no `top` desempata por id | Evita ler nomes de todos os insumos só para desempatar; o empate exato em R$ é raro |
| D4 | `items_without_cost` conta os mesmos insumos do filtro `without_cost=true` | Decisão 11 do acordo: o número abre exatamente a população que ele conta |
| D5 | `sales_overdue` é objeto ou `None`, não booleano | O texto "lançadas até DD/MM" precisa da data e dos dias de atraso; `None` cobre "em dia" e "nunca lançou" |
| D6 | Sem pendência de lote vencido ou estoque abaixo do mínimo | Esses alertas já estão na seção "Estoque"; a decisão 28, revista pela 57, lista contagem, vendas, saldo sem custo e validade a revisar |
| D7 | `expiry_reviews` reusa a lista que a tela de Produções mostra, sem contrato novo de contagem | O número é o da fila que o atalho abre; a consulta por aviso é aceita porque a fila só tem os não vistos |

## 8. Ajustes em outras specs

- Nenhuma nota de revisão em spec concluída.

## 9. Critérios de aceite

- [ ] As maiores compras usam a mesma base do card "Compras recebidas": `total_value` é igual a `purchases.value` da Dashboard 02 para o mesmo período.
- [ ] O `top` lista até 5 insumos, do maior valor líquido para o menor, sem os de valor líquido zero ou negativo.
- [ ] As pendências refletem hoje e não mudam com o período; pendência zerada vem como 0 e `total` conta só as acima de zero.
- [ ] Quem nunca lançou venda não recebe `sales_overdue`; quem usa vendas e está atrasado recebe `posted_until`.
- [ ] `items_without_cost` é igual ao total de `GET /inventory/items?without_cost=true`.
- [ ] `expiry_reviews` é o tamanho da lista de `GET /production/expiry-alerts`.
- [ ] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [ ] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_purchases_pending.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Seis insumos com compras no período: `top` tem 5, do maior para o menor, com `rank` de 1 a 5, nome e unidade.
3. Duas compras do mesmo insumo somam numa linha só.
4. Compra estornada: o valor líquido cai e o insumo sai do `top` quando zera.
5. Compra recebida no período e lançada depois entra; compra lançada no período e recebida antes, não (data do fato).
6. Linha às 04:00 exatas do dia seguinte ao fim do período não entra; às 04:00 do primeiro dia, entra.
7. `total_value` é igual ao `purchases.value` de `GET /dashboard/financial` e à soma das linhas da lista de Movimentações com `movement_type=purchase&include_reversals=true` no mesmo período.
8. Estorno de compra de outro período: valor líquido negativo fora do `top`, mas dentro de `total_value`.
9. `share_percent` com uma casa; nulo com `total_value == 0`.
10. Sem compras: `state == no_purchases`, `top == []`, `total_value == 0`.
11. Saldo inicial, produção e baixa de contagem não entram nas compras.
12. `pendings.counts_awaiting_validation` e `counts_overdue` são iguais aos de `GET /stock-count/overview`.
13. Vendas atrasadas (ritmo semanal, último lançamento há 10 dias): `sales_overdue` com `posted_until`, `days_behind == 10` e `rhythm`; há 9 dias: `None`.
14. Nunca lançou venda: `sales_overdue` é `None` e `uses_sales == false`; depois de estornar o único lançamento, idem.
15. `items_without_cost` é igual ao total de `GET /inventory/items?without_cost=true` (insumo com saldo e sem custo conta; sem saldo, não).
16. `total` conta só as pendências acima de zero; tudo zerado dá `total == 0`.
17. As pendências não mudam quando o período muda; as maiores compras mudam.
18. Período `custom` inválido: `422 DASHBOARD_PERIOD_INVALID`.
19. Período parcial: as compras vão até agora.
20. Empresa B com compras, contagens, vendas e insumos sem custo não aparece em nenhum bloco.
21. Nomes e unidades do `top` vêm de uma só consulta de insumos.
22. Número de consultas limitado (livro, insumos, pendências de contagem, status de vendas, posição), sem laço por insumo.
23. Insumo inativo com compra no período entra no `top`.
24. Se `get_stock_items` não devolver um dos 5 ids (insumo apagado entre as leituras), a linha dele sai do `top` em vez de derrubar a rota.
25. Nenhuma escrita acontece na rota.
26. `as_of` é o relógio do servidor em UTC.
27. Dois avisos de validade não vistos e um visto: `expiry_reviews == 2`, e `total` conta a pendência uma vez.
28. Avisos da empresa B não entram em `expiry_reviews`.
