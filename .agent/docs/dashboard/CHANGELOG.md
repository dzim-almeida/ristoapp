# Dashboard — Histórico de alterações

## 2026-12-05 — Dashboard 01 Módulo, período, comparação e `GET /dashboard/context`
**Módulos afetados:** dashboard (backend novo), `backend/src/main.py` (roteador e `NO_STORE_PREFIXES`)
### Adicionado
- Módulo `backend/src/modules/dashboard`, só leitura e só admin (`403 FORBIDDEN_ROLE` para os demais), sem tabela, com `Cache-Control: no-store`.
- Resolvedor puro do período (`services/period.py`): `last_interval` (padrão, com recuo para a semana atual sem intervalo e o dia de espera da primeira contagem), `day`, `week`, `fortnight`, `month` e `custom`, em dias operacionais e cortado em hoje; a comparação (janela anterior, mesmos primeiros dias do período civil anterior quando em andamento, ou o mesmo tamanho antes).
- `GET /dashboard/context`: período, comparação, instantes `[start_at, end_at)`, selo do CMV, estado das contagens, última contagem completa e `uses_sales`; `422 DASHBOARD_PERIOD_INVALID`.
### Decisões
- D2 e D3 da spec: o backend calcula o calendário a partir de `mode` e `anchor`, e não há rótulo (nota no P10 do acordo).
