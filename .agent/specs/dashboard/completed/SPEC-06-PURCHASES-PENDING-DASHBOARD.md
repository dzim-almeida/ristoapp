# Dashboard 06 — Compras e pendências: `GET /dashboard/purchases-pending`

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07) |
| Camada       | Backend (FastAPI) |
| Dependências | Dashboard 01 (`load_cycles`, `pick_cycle`, `CycleQuery`, `CycleRef`); Inventory 43 (`get_level_counts`, `get_expiry_risks`, `get_stock_position`); `get_cycle_ledger_totals` e `get_stock_items` do `inventory.public` (já na CAL); Stock-Count 33 (`get_closings`, `get_count_pendings`) |
| Bloqueia     | Dashboard 12 |
| Referência   | [Acordo do dashboard](../../../docs/dashboard/ACORDO.md) decisões 26 a 28, 49, 85, 88, 98, 107, 109, 112, 116 e 121; frames D1 (`1913:1251`) e S3 (`1927:1453`) do Figma `uQ1EIUdvEy6pG1Uu570cXb` |

> **Revisão 3 (2026-12-07) — ADR-003, decisões 85, 88, 98, 107, 109 e 116 e frames D1 e S3:** era "Compras e pendências" por período de dias. (1) **"Maiores compras"** seguem o ciclo escolhido no menu do próprio card (`cycle`, a `CycleQuery` da Dashboard 01; frame S3: "Ciclo: 23/11 a 29/11"), lidas do livro pela janela do ciclo com `get_cycle_ledger_totals` (CAL) e **sem os saldos iniciais** (decisão 98). Sai o `services/purchases.py` da Dashboard 02 (ela lê as compras do `CycleSummary`). (2) **"Pendências"** é **de hoje** e traz, pelo frame: insumos zerados, lotes vencidos, contagens aguardando validação, contagens atrasadas, insumos com saldo sem custo e o aviso "Ciclo sem fechamento completo: faltam N insumos" (decisão 88). Saem **"Validade a revisar"** (decisão 107) e **"Vendas atrasadas"** (decisão 109), e com elas o `uses_sales` e o `SalesPending`. O texto anterior está no git: `git show 2f074a4:.agent/specs/dashboard/SPEC-06-PURCHASES-PENDING-DASHBOARD.md`.

> **Revisão 4 (2026-12-07) — implementação (B10 do roteiro):** (1) a rota reaproveita o `CycleQuery` da Dashboard 01 sem schema próprio; `CLOSINGS_LOOKUP` não é usado aqui (as pendências leem só `get_closings(limit=1)`). (2) **Fuso:** `get_expiry_risks` é chamado sem argumento (o padrão do `inventory` é o mesmo fuso, como na Dashboard 03, Revisão 3). (3) **Caso 18:** depois de estornar o fechamento completo mais novo, o mais novo passa a ser o estornado e a pendência some; o incompleto mais antigo não volta (a regra é "o fechamento mais novo, incompleto e não estornado"). (4) **Caso 21** usa um `monkeypatch` do `get_stock_items` devolvendo vazio; o total continua com o valor líquido de todos os insumos. (5) **Caso 23:** teto de 50 consultas (o `stock_count` faz consultas por ciclo em `load_cycles`). (6) **Fixture:** o `stock` do `conftest.py` do dashboard não traz mais a compra de R$ 400,00 do dia 3: cada teste de compras lança as suas.

---

## 1. Objetivo

A seção "Compras e pendências" tem dois cards:

- **"Maiores compras do período"** (no frame, "Maiores compras do ciclo" pelo ciclo do menu): os 5 insumos de maior valor recebido no ciclo, com o total igual ao card "Compras recebidas" (decisão 27).
- **"Pendências"**, **de hoje**: o que pede ação, com os mesmos números da faixa "Pede ação hoje" (decisão 116), e o aviso do fechamento incompleto.

## 2. Escopo

**Dentro do escopo**
- `GET /dashboard/purchases-pending` com a query do ciclo (§4) e os schemas da §5.
- As compras por insumo do ciclo, pelo livro (§6.1), e as pendências de hoje (§6.2).

**Fora do escopo**
- Fornecedor: não existe em nenhum model (F10); fica para o módulo Compras.
- O card "Compras recebidas" do topo (Dashboard 02) e as telas de destino (Inventory 47, Transactions 22).
- Esconder a pendência zerada e escolher a mensagem "Nenhuma pendência": o backend devolve os números e `total`; o frontend desenha (decisões 28 e 49).
- A faixa "Pede ação hoje": é a Dashboard 15, que lê os mesmos números por esta rota (decisão 116).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/schemas/purchases_pending.py` | criar | Schemas da §5 |
| `backend/src/modules/dashboard/services/purchases_pending.py` | criar | `get_purchases_pending` (§6) |
| `backend/src/modules/dashboard/routers/purchases_pending.py` | criar | `GET /dashboard/purchases-pending` |
| `backend/src/modules/dashboard/router.py` | alterar | Incluir o roteador |
| `backend/src/modules/dashboard/constants.py` | alterar | `CLOSINGS_LOOKUP = 50`, se ainda não existir (Dashboard 03 e 05) |
| `backend/src/modules/dashboard/README.md` | alterar | Linhas dos arquivos novos |
| `backend/tests/modules/dashboard/test_dashboard_purchases_pending.py` | criar | Casos 1 a 24 (§10) |

Conferido (2026-12-07), na CAL (`f1a1ef9`):
- `inventory.public.get_cycle_ledger_totals(session, ctx, *, breaks, item_ids=None)` devolve `CycleLedgerTotal(segment, item_id, movement_type, value)` com o valor **assinado**; a linha pertence ao segmento `(breaks[n-1], breaks[n]]` pela **data do fato**, e o estorno leva o **tipo da original**. Com `breaks = [corte inicial, corte final]`, o segmento 1 é o ciclo; o segmento 0 (tudo antes do corte inicial) não interessa aqui.
- `get_stock_items(session, ctx, item_ids)` devolve nome e unidade de exibição em uma consulta.
- Inventory 43: `get_level_counts` (`out_of_stock` só com mínimo, F12), `get_expiry_risks` (`expired`) e `get_stock_position` (`items_without_cost`, o total do filtro `without_cost=true`).
- Stock-Count 33: `get_count_pendings` devolve `awaiting_validation` e `overdue`, os mesmos de `GET /stock-count/overview`; `get_closings(limit)` devolve `complete`, `reversed` e `missing_items`.

## 4. Contrato da API

| Rota | Papéis | Resposta |
|------|--------|----------|
| `GET /dashboard/purchases-pending` | `admin` | `200` com `SuccessResponse[PurchasesPendingOut]` |

Query: `CycleQuery` (Dashboard 01 §5), com o `cycle` só do card de maiores compras; as pendências ignoram. Erros: `403 FORBIDDEN_ROLE`; `404 DASHBOARD_CYCLE_NOT_FOUND` com `field = "cycle"` (decisão 124); `422 VALIDATION_ERROR` para campo desconhecido.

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
    state: Literal["ready", "no_purchases", "no_cycle"]  # no_cycle: no closed cycle yet
    cycle: CycleRef | None                     # the cycle shown: the chosen one or the last
    is_last_cycle: bool
    total_value: Decimal                       # purchases of the cycle, without initial balances: the "Compras recebidas" of Dashboard 02
    items_with_purchases: int                  # items with net value above zero
    top: list[PurchaseRow]                     # the 5 largest
    # the shortcut "Ver movimentações" uses cycle.from_at and cycle.to_at with movement_type=purchase and include_reversals

class IncompleteClosing(BaseModel):
    execution_id: uuid.UUID
    code: str
    missing_items: int                         # "Ciclo sem fechamento completo: faltam 12 insumos"

class PendingsBlock(BaseModel):
    as_of: datetime                            # now: "hoje"
    items_out_of_stock: int                    # "Insumos zerados": with a minimum (decision 77)
    lots_expired: int                          # "Lotes vencidos"
    counts_awaiting_validation: int
    counts_overdue: int
    items_without_cost: int                    # "Insumos com saldo sem custo"
    incomplete_closing: IncompleteClosing | None
    total: int                                 # how many of the six are above zero

class PurchasesPendingOut(BaseModel):
    generated_at: datetime
    purchases: PurchasesBlock
    pendings: PendingsBlock
```

## 6. Especificação técnica

`get_purchases_pending(session, ctx, query)` usa `load_cycles` (Dashboard 01 §6.1) e lê em sequência. Não commita; tudo isola por `ctx.company_id`.

### 6.1. Maiores compras

1. `pick = pick_cycle(loaded.summaries, query.cycle)` (levanta `DASHBOARD_CYCLE_NOT_FOUND`). Sem ciclo: `state = "no_cycle"`, `cycle` nulo, zeros e `top` vazio; nenhuma leitura do livro.
2. `rows = get_cycle_ledger_totals(session, ctx, breaks=[ref.start_cut_at, ref.end_cut_at])`; ficam as linhas com `segment == 1` e `movement_type == PURCHASE`, somadas por insumo (o valor líquido: o estorno de compra já vem com o tipo `PURCHASE` e o sinal contrário). O saldo inicial é outro tipo e **não** entra (decisão 98).
3. `total_value`: a soma líquida de **todos** os insumos (igual a `CycleSummary.purchases_value`, e ao card da Dashboard 02 quando o ciclo é o último); `items_with_purchases`: insumos com valor líquido **maior que zero**.
4. `top`: os 5 de maior valor líquido positivo, por valor decrescente e depois `stock_item_id`; `rank` de 1 a 5. Nomes e unidades de **uma** chamada a `get_stock_items` com os 5 ids; id que ela não devolve some do `top`. `share_percent = value / total_value × 100` (1 casa, meio para cima) com `total_value > 0`, senão `None`.
5. `state = "no_purchases"` quando `items_with_purchases == 0`.

Estorno de compra de um insumo cuja compra caiu em **outro** ciclo deixa o valor líquido dele negativo neste: ele não aparece em `top`, mas entra em `total_value` (D2).

### 6.2. Pendências (hoje, sem ciclo)

- `get_level_counts(...).out_of_stock`, `get_expiry_risks(session, ctx, timezone=DEFAULT_TIMEZONE).expired`, `get_stock_position(...).items_without_cost`.
- `get_count_pendings(...)` → `counts_awaiting_validation` e `counts_overdue`.
- `closings = get_closings(session, ctx, limit=1)`: se o mais novo tem `complete` falso e `reversed` falso, `incomplete_closing = IncompleteClosing(execution_id, code, missing_items)` (decisão 88); senão `None`.
- `total`: quantas das seis (`items_out_of_stock`, `lots_expired`, `counts_awaiting_validation`, `counts_overdue`, `items_without_cost`, `incomplete_closing`) são maiores que zero ou existem; "Nenhuma pendência" é `total == 0`.

Cada número abre a tela dele (frontend): Estoque com `stock_level=below_minimum_out_of_stock` e com `without_cost=true` (Inventory 47), Lotes com `status=expired` (Production 25), a Contagem (aguardando validação e atrasadas) e o relatório do fechamento incompleto. `as_of` é o relógio do servidor.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | As compras por insumo saem do livro pela janela do ciclo, e o total fecha com o `purchases_value` da contagem | O card de compras (Dashboard 02) lê o `CycleSummary`; aqui precisa-se do insumo, então lê-se `get_cycle_ledger_totals` com os mesmos cortes. Os dois usam a mesma regra de data do fato e de estorno (Stock-Count 33 §6.1), e o caso 6 fixa a igualdade |
| D2 | `total_value` soma todos os insumos, inclusive os de valor líquido negativo; `top` só os positivos | O total precisa bater com o card "Compras recebidas" e com a lista de Movimentações; só o ranking esconde o negativo |
| D3 | Empate no `top` desempata por id | Evita ler nomes de todos os insumos só para desempatar; o empate exato em R$ é raro |
| D4 | `items_out_of_stock` e `lots_expired` vêm das leituras da Dashboard 03 | Decisão 116: a faixa e as Pendências têm os mesmos números; uma só fonte (Inventory 43) |
| D5 | `items_without_cost` é o mesmo total do filtro `without_cost=true` | Decisão 11 do acordo: o número abre exatamente a população que ele conta |
| D6 | O fechamento incompleto sai de `get_closings(limit=1)` e some quando o mais novo é completo ou estornado | Decisão 88: a pendência é do fechamento mais novo; um completo depois dele a resolve |
| D7 | Sem "Validade a revisar" e sem "Vendas atrasadas" | Decisões 107 e 109 |

## 8. Ajustes em outras specs

- **Dashboard 02:** não reaproveita nada desta spec (as compras do ciclo vêm do `CycleSummary`).
- **Dashboard 15:** lê `items_out_of_stock`, `lots_expired`, `counts_awaiting_validation`, `counts_overdue` e `incomplete_closing` desta rota (decisão 116).
- **Acordo, §4:** a rota deixa de devolver `period`, `uses_sales`, `sales_overdue` e `expiry_reviews`.

## 9. Critérios de aceite

- [x] `total_value` é igual a `purchases_value` do mesmo ciclo (Dashboard 02), sem saldos iniciais.
- [x] O `top` lista até 5 insumos, do maior valor líquido para o menor, sem os de valor líquido zero ou negativo.
- [x] A rota responde pelo ciclo escolhido no menu e `cycle` fora dos últimos 8 dá `404`.
- [x] As pendências refletem hoje e não mudam com o ciclo; pendência zerada vem como 0 e `total` conta só as acima de zero.
- [x] `items_out_of_stock`, `lots_expired` e `items_without_cost` são iguais aos totais das listas de destino.
- [x] `incomplete_closing` aparece só quando o fechamento mais novo é incompleto e não estornado.
- [x] Nada de outra empresa entra; estoquista e cozinheiro recebem `403 FORBIDDEN_ROLE`.
- [x] Suíte completa do backend e `python3 .agent/tools/check_harness.py` verdes.

## 10. Casos de teste

**`tests/modules/dashboard/test_dashboard_purchases_pending.py`**

1. Admin: `200`; estoquista e cozinheiro `403 FORBIDDEN_ROLE`; sem token `401`; `Cache-Control: no-store`.
2. Seis insumos com compras no ciclo: `top` tem 5, do maior para o menor, com `rank` de 1 a 5, nome e unidade.
3. Duas compras do mesmo insumo somam numa linha só.
4. Compra estornada no ciclo: o valor líquido cai e o insumo sai do `top` quando zera.
5. Compra recebida no ciclo e lançada depois entra; compra lançada no ciclo e recebida antes, não (data do fato).
6. `total_value` é igual a `purchases_value` do `CycleSummary` e a `top.purchases.value` de `GET /dashboard/financial` para o mesmo ciclo.
7. Linha datada exatamente no corte final entra no ciclo; no corte inicial, não.
8. Saldo inicial, produção e baixa de contagem não entram nas compras.
9. Estorno de compra de outro ciclo: valor líquido negativo fora do `top`, mas dentro de `total_value`.
10. `share_percent` com uma casa; nulo com `total_value == 0`.
11. Sem compras no ciclo: `state == no_purchases`, `top == []`, `total_value == 0`.
12. Sem ciclo fechado: `state == no_cycle`, `cycle` nulo; as pendências continuam.
13. `cycle` de um ciclo mais antigo: o card muda (`is_last_cycle == false`), as pendências não; `cycle` fora dos últimos 8, de outra empresa ou inexistente: `404 DASHBOARD_CYCLE_NOT_FOUND`.
14. `pendings.counts_awaiting_validation` e `counts_overdue` são iguais aos de `GET /stock-count/overview`.
15. `items_out_of_stock` é igual ao total de `GET /inventory/items?stock_level=below_minimum_out_of_stock`; zerado sem mínimo não conta.
16. `lots_expired` é igual ao total de `GET /inventory/lots?status=expired`.
17. `items_without_cost` é igual ao total de `GET /inventory/items?without_cost=true`.
18. Último fechamento incompleto e não estornado: `incomplete_closing` com `missing_items`; completo, estornado ou depois de um completo mais novo: `None`.
19. `total` conta só as pendências acima de zero (o fechamento incompleto conta 1); tudo zerado dá `total == 0`.
20. As pendências não mudam quando o `cycle` muda; as maiores compras mudam.
21. Se `get_stock_items` não devolver um dos 5 ids (insumo apagado entre as leituras), a linha sai do `top` em vez de derrubar a rota.
22. Empresa B com compras, contagens e insumos sem custo não aparece em nenhum bloco.
23. Número de consultas limitado (ciclos, livro, insumos, níveis, validade, posição, pendências de contagem, fechamentos), sem laço por insumo.
24. Nenhuma escrita acontece na rota; `as_of` é o relógio do servidor em UTC.

## 11. Perguntas

| # | Pergunta | Recomendação |
|---|----------|--------------|
| P1 | O subtítulo do frame diz "Recebido no ciclo, sem estornos · total de R$ 12.100,00", mas o total é o **líquido** (compras menos estornos, como o card do topo e a lista de Movimentações) | **Trocar o texto** para "Recebido no ciclo, estornos descontados": "sem estornos" sugere que eles foram ignorados, e o número os desconta. Pede um ajuste curto no frame |
| P2 | "Insumos zerados" nas Pendências conta só os com mínimo (F12 e decisão 77), como o card da Dashboard 09 | **Sim**: é o mesmo número da faixa e do card (decisão 116); o rótulo do frame é o mesmo |

> **Perguntas decididas em 2026-12-07:** o usuário aceitou as recomendações da tabela acima; elas valem como decisões 125 a 136 do acordo (§O).
