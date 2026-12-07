# Dashboard — Histórico de alterações

## 2026-12-07 — Dashboard 07 Base do painel no frontend (cabeçalho, seções e estados)
**Módulos afetados:** dashboard (frontend)
### Adicionado
- `features/dashboard`: cliente do `GET /dashboard/context` e de cada seção (`useDashboardSection` com a chave pelos filtros do card), cabeçalho com "Posição de", ciclos e último ciclo fechado, invólucro de seção com os quatro estados, erro com "Tentar novamente", esqueleto da primeira carga e acesso negado (frame S6) dentro do layout.
- Testes da base (utilitários, contrato, serviço, consultas, componentes, view e rota).
### Alterado
- A view do placeholder vira a página do painel, com as seis seções em paralelo; o conteúdo das seções segue nas specs 08 a 12 e 14.
### Decisões
- `retryOnce`: uma nova tentativa só para falha de rede ou de servidor; 4xx (como 403 `FORBIDDEN_ROLE`) é mostrado de imediato.
- Sem `BaseIconTile` vermelho: o tom `amber` é o mais próximo (divergência intencional, registrada na Dashboard 07).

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
