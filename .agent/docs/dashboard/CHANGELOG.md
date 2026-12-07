# Dashboard — Histórico de alterações

## 2026-12-07 — Dashboard 06 Compras e pendências: `GET /dashboard/purchases-pending`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/purchases-pending` (`cycle` opcional, só do card de compras): as 5 maiores compras do ciclo escolhido, lidas do livro pela janela do ciclo (`get_cycle_ledger_totals`, sem os saldos iniciais e com o estorno descontado; o total é o `purchases_value` do ciclo) e as pendências de hoje (insumos zerados com mínimo, lotes vencidos, contagens aguardando validação e atrasadas, insumos com saldo sem custo, fechamento incompleto e o `total` das acima de zero).
- `schemas/purchases_pending.py`, `services/purchases_pending.py` e `routers/purchases_pending.py`.
### Alterado
- O `stock` do `conftest.py` dos testes do dashboard deixou de lançar uma compra.

## 2026-12-07 — Dashboard 05 Produção e contagem: `GET /dashboard/production-count`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/production-count` (sem parâmetro): o rendimento das ordens concluídas no último ciclo fechado (`yield`: total, abaixo do planejado, rendimento baixo, um pouco abaixo e no planejado, na janela `(corte anterior, corte]` pelos `from_at` e `to_at` do ciclo; `no_orders` e `no_cycle`) e a confiabilidade do estoque (`reliability`: o fechamento completo e não estornado mais novo, as sobras encontradas do ciclo que ele fecha, os insumos contados e os sem custo; `no_closing`).
- `schemas/production_count.py`, `services/production_count.py` e `routers/production_count.py`.

## 2026-12-07 — Dashboard 04 Vendas e cardápio: `GET /dashboard/sales-menu`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/sales-menu` (`category`: `all`, `resale` ou o id de uma categoria de ficha): "Desempenho de vendas" do último ciclo fechado (janela de vendas pela `sales_window_of`, cobertura, estado `ready`, `partial`, `no_sales` ou `no_window`, os 5 mais e os 5 menos vendidos em unidades, "N fichas ativas sem venda" só com cobertura integral e fora de "Revenda") e o CMV unitário do cardápio (as 5 fichas de maior CMV% com `health` e os contadores de todas as fichas ativas e das de custo incompleto); `uses_sales` e as categorias do filtro; `performance` nulo sem venda lançada ou sem ciclo.
- `schemas/sales_menu.py`, `services/sales_menu.py` e `routers/sales_menu.py`.

## 2026-12-07 — Dashboard 03 Estoque de hoje: `GET /dashboard/stock`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/stock` (sem parâmetro, sem ciclo): o valor registrado por categoria (com `share_percent`, a cobertura de custo e a data do último fechamento completo e não estornado), o "abaixo do mínimo" (zerados com mínimo e com saldo) e os riscos de vencimento (vencidos, em 24 h, em 2 a 3 dias e o total a vencer), tudo pelas leituras da Inventory 43 e `get_closings`; cada número abre a mesma população da lista de destino.
- `schemas/stock.py`, `services/stock.py`, `routers/stock.py` e `CLOSINGS_LOOKUP` em `constants.py`.

## 2026-12-07 — Dashboard 13 (reescrita) Evolução por ciclo: `GET /dashboard/count-history`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/count-history` (sem parâmetro): os últimos 8 ciclos fechados do mais antigo ao mais novo, cada um com o CMV (`value`, pode ser negativo), a variação sobre o ciclo vizinho anterior (a barra mais antiga compara com o nono) ou o motivo de não haver, o selo "revisado em" (`revision`) e o `CycleRef`; só o mais novo tem `is_last_cycle`. Sem ciclo, `cycles` vazio. Só as duas leituras de `load_cycles`.
- `schemas/history.py`, `services/history.py` e `routers/history.py`.

## 2026-12-07 — Dashboard 02 (reescrita) Visão financeira: `GET /dashboard/financial`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/financial` (`cmv_cycle` e `losses_cycle` opcionais): os quatro cards do topo no último ciclo fechado (CMV, estoque no fim, compras sem os saldos iniciais e perdas, cada um com a variação contra o ciclo anterior ou o motivo de não haver), o card "CMV do período" (conta que fecha, ciclo anterior, "revisado em") e o card "Perdas por causa" (seis categorias, perdas antigas sem valor à parte), cada card de menu com o próprio ciclo; `incomplete_closing` quando o último fechamento está incompleto; `state = "no_cycle"` sem ciclo fechado.
- `make_variation`, `compare`, `compare_losses` e `revision_note` (`services/variation.py`, puras; a Dashboard 13 reaproveita), `schemas/common.py` e `schemas/financial.py`.
### Alterado
- `pick_cycle` ganhou o parâmetro `field` e passou a recusar com `404` um ciclo pedido quando não há ciclo nenhum.

## 2026-12-07 — Dashboard 01 (reescrita) Ciclos fechados e `GET /dashboard/context`
**Módulos afetados:** dashboard (backend)
### Adicionado
- `GET /dashboard/context` (sem parâmetro): `generated_at`, `cycles` (os últimos 8 ciclos fechados, do mais novo ao mais antigo, com `execution_id` e `code` do fechamento final, dias, cortes, `from_at` e `to_at` com +1 µs e `revised_at`) e `latest_closing` (o último fechamento, completo ou não, estornado ou não).
- `CycleQuery` e `CycleRef` (`schemas/cycle.py`), `pick_cycle` e `cycle_ref` (`services/cycles.py`, puras; `previous` só para ciclo vizinho, com o motivo em `no_previous`), `load_cycles` (`services/reads.py`), reaproveitados pelas rotas das outras seções.
- `404 DASHBOARD_CYCLE_NOT_FOUND` (campo `cycle`) no lugar do `DASHBOARD_PERIOD_INVALID`.
### Removido
- O período por dias (`period.py`, `instants.py`, `schemas/period.py`), a comparação por janela, o selo do CMV, o dia declarado e o estado das contagens: já tinham saído no merge da CAL; o painel não tem filtro de período.

## 2026-12-05 — Dashboard 01 Módulo, período, comparação e `GET /dashboard/context`
**Módulos afetados:** dashboard (backend novo), `backend/src/main.py` (roteador e `NO_STORE_PREFIXES`)
### Adicionado
- Módulo `backend/src/modules/dashboard`, só leitura e só admin (`403 FORBIDDEN_ROLE` para os demais), sem tabela, com `Cache-Control: no-store`.
- Resolvedor puro do período (`services/period.py`): `last_interval` (padrão, com recuo para a semana atual sem intervalo e o dia de espera da primeira contagem), `day`, `week`, `fortnight`, `month` e `custom`, em dias operacionais e cortado em hoje; a comparação (janela anterior, mesmos primeiros dias do período civil anterior quando em andamento, ou o mesmo tamanho antes).
- `GET /dashboard/context`: período, comparação, instantes `[start_at, end_at)`, selo do CMV, estado das contagens, última contagem completa e `uses_sales`; `422 DASHBOARD_PERIOD_INVALID`.
### Decisões
- D2 e D3 da spec: o backend calcula o calendário a partir de `mode` e `anchor`, e não há rótulo (nota no P10 do acordo).
