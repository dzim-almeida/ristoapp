# Dashboard — Histórico de alterações

## 2026-12-07 — Dashboard 15 Faixa "Pede ação hoje" (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: faixa entre o cabeçalho e os cards do topo, com os avisos de zerados, vencidos, contagens a validar, contagens atrasadas e fechamento incompleto (só os acima de zero), o estado de carregamento e o erro com "Tentar novamente" por consulta, e sem faixa quando não há aviso (`AlertStrip`, `useAlertStrip`, `buildAlerts`).
### Não verificado (passada final, pedido do usuário)
- Stories com axe e verificação visual (D1, S3, S5, R1, R2).
### Decisões
- Sem atalhos nesta etapa: os avisos não são links ainda.

## 2026-12-07 — Dashboard 12 Compras e pendências (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: consulta do `GET /dashboard/purchases-pending` com o ciclo local do card de compras, card "Maiores compras do período" (cinco maiores, com o `CycleSelect` da Dashboard 08), card "Pendências" (só as acima de zero e o aviso do fechamento incompleto) e a seção `PurchasesPendingSection`.
### Não verificado (passada final, pedido do usuário)
- Stories com axe e verificação visual (D1, R1, R2).
### Decisões
- Sem atalhos nesta etapa: as pendências não são links ainda.

## 2026-12-07 — Dashboard 11 Produção e contagens (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: consulta sem filtro do `GET /dashboard/production-count`, card "Desvio de rendimento" ("N de M" e barra de três faixas) e card "Confiabilidade do estoque" (sobras, contagens e custo faltante), na seção `ProductionCountSection`.
### Não verificado (passada final, pedido do usuário)
- Stories com axe e verificação visual (D1, R1, R2).
### Decisões
- Sem atalhos nesta etapa.

## 2026-12-07 — Dashboard 10 Vendas e cardápio (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: consulta do `GET /dashboard/sales-menu` com a categoria local da seção, card "Desempenho de vendas" (ranking, filtro de categoria, mais e menos vendidos, cobertura), card "CMV unitário do cardápio" (cinco fichas por CMV%, com a classificação e o aviso de custo incompleto) e o layout de quem nunca lançou venda ("CARDÁPIO", sem convite).
### Não verificado (passada final, pedido do usuário)
- Stories com axe e verificação visual (D1, R1, R2).
### Decisões
- Sem atalhos nesta etapa. A tabela do cardápio é `<table>` simples, e não `BaseTable` (divergência registrada na Dashboard 10, a confirmar na passada final).

## 2026-12-07 — Dashboard 09 Valor e saúde do estoque (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: consulta sem filtro do `GET /dashboard/stock` (`useStock`), rosca do valor por categoria em SVG próprio com legenda (até cinco linhas), card "Estoque abaixo do mínimo" (zerados e com saldo) e card "Riscos de vencimento" (vencidos, em 24 horas e 2 a 3 dias), e a seção `StockSection` com um erro para os três.
### Não verificado (passada final, pedido do usuário)
- Stories com axe (`StockSection.stories.ts`) e verificação visual (D1, S1, S2, R1, R2).
### Decisões
- Sem atalhos nesta etapa ("Ver … ›" e "Vencidos e a vencer ›" não entram).

## 2026-12-07 — Dashboard 14 Evolução por contagem (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: consulta sem filtro do `GET /dashboard/count-history`, seção com estados e nota, gráfico de oito posições (slots vazios, eixo, dica no mouse e no foco, Esc), detalhe por toque no celular (quatro colunas), e a geometria em `utils.ts` (eixo, alturas, rótulos).
### Não verificado (passada final, pedido do usuário)
- Stories com axe e verificação visual (D1, S1, S2, R1, R2).
### Decisões
- Sem atalhos nesta etapa. Eixo sem ciclo positivo com passo de R$ 1 mil (divergência, registrada na Dashboard 14).

## 2026-12-07 — Dashboard 08 Visão financeira (frontend, sem atalhos)
**Módulos afetados:** dashboard (frontend), components (`shared/assets/style.css`: tokens dos gráficos)
### Adicionado
- `features/dashboard`: quatro cards do topo, card "CMV do período" com a conta "Como o CMV foi calculado", card "Perdas por causa" (barra dividida pelo valor, seis causas), filtro de ciclo por card (`CycleSelect`), cartão do estado sem ciclo fechado e a seção `FinancialSection`.
- Tokens `--rs-chart-*` (decisão 62): um vermelho só para o CMV real.
- Testes: schema financeiro, formatação, variação, cartão do CMV (a conta fecha), seletor, perdas e a seção com os estados.
### Decisões
- Atalhos adiados (pedido do usuário): sem links "Ver … ›" nem `DESTINATIONS` nesta etapa.
- Divergência de processo: a Dashboard 08 foi implementada enquanto a Dashboard 07 segue em `active/` com pendências (stories e verificação visual); a decisão de ativar a 08 fica com a coordenadora.

## 2026-12-07 — Dashboard 07 Base do painel no frontend (cabeçalho, seções e estados)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: cliente do `GET /dashboard/context` e de cada seção (`useDashboardSection` com a chave pelos filtros do card), cabeçalho com "Posição de", ciclos e último ciclo fechado, invólucro de seção com os quatro estados, erro com "Tentar novamente", esqueleto da primeira carga e acesso negado (frame S6) dentro do layout.
- Testes da base (utilitários, contrato, serviço, consultas, componentes, view e rota).
### Alterado
- A view do placeholder vira a página do painel, com as seis seções em paralelo; o conteúdo das seções segue nas specs 08 a 12 e 14.
### Não verificado (adiado para a passada final, pedido do usuário)
- Stories com axe (`DashboardView.stories.ts`) e verificação visual contra os frames D1, S4, S5, S6, R1 e R2: **não verificado**.
### Decisões
- `retryOnce`: uma nova tentativa só para falha de rede ou de servidor; 4xx (como 403 `FORBIDDEN_ROLE`) é mostrado de imediato.
- Sem `BaseIconTile` vermelho: o tom `amber` é o mais próximo (divergência intencional, registrada na Dashboard 07).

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
