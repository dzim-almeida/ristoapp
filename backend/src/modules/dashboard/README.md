# `backend/src/modules/dashboard/` — Painel inicial do administrador

> Leituras do painel: o período, a visão financeira, o estoque de hoje, vendas e cardápio, produção e contagem, compras e pendências.

## Propósito

Módulo **só de leitura e só do admin**, sem tabela: não tem `database/` nem migração, e nenhuma rota escreve. Cada seção do painel tem a própria rota em `/api/v1/dashboard` e falha sozinha (decisão 37 do acordo). Os números saem dos outros módulos, sempre pelo `public.py` deles. O período (seletor e comparação) é resolvido aqui, em dias operacionais, para todas as rotas falarem do mesmo intervalo.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público (vazio: nenhum módulo consome o painel) |
| `router.py` | `APIRouter` do prefixo `/api/v1/dashboard`, só admin, que inclui os roteadores de `routers/` |
| `routers/` | Uma rota por seção: `context` (cabeçalho e período) |
| `schemas/` | Corpos de saída e a query do período: `period` (`PeriodMode`, `PeriodQuery`, `PeriodOut`) e `context` |
| `services/` | Casos de uso: `period` (resolvedor puro do período e da comparação), `instants` (instantes de um período de dias operacionais), `reads` (`load_period`: hoje, contagens completas e período, lido por toda rota) e `context` |
| `dependencies.py` | `AdminContext` e `admin_dependency`: só o admin (decisão 29) |
| `errors.py` | `period_invalid` (`DASHBOARD_PERIOD_INVALID`) |
| `constants.py` | Limites do período e da leitura das contagens |

## Dependências

- Camadas: `router → service`, sem repository: as leituras são dos outros módulos ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco).
- Depende de `auth`, `stock_count` e `sales`, sempre por `public.py` (os outros módulos entram com as seções).
- Quem usa, por `public.py`: nenhum módulo.

## Testes

`backend/tests/modules/dashboard/`. Rodar: `cd backend && uv run pytest tests/modules/dashboard`.

## Docs e specs

- [`docs/dashboard/ACORDO.md`](../../../../.agent/docs/dashboard/ACORDO.md): decisões do módulo
- [`specs/dashboard/`](../../../../.agent/specs/dashboard/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
