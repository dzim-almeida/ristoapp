# Dashboard — Histórico de alterações

## 2026-12-31 — Dashboard 01: módulo do Painel e `GET /dashboard/periods` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Módulo só de leitura, do Admin, com a regra dos períodos: mês do ciclo, ciclos fora por contagem incompleta, período anterior e ciclo em aberto.
- `GET /api/v1/dashboard/periods`: as opções do campo e o período escolhido, com as datas e o que ficou fora.
