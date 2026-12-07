# `backend/src/modules/dashboard/` — Painel inicial do administrador

> Leituras do painel: o período, a visão financeira, o estoque de hoje, vendas e cardápio, produção e contagem, compras e pendências.

## Propósito

Módulo **só de leitura e só do admin**, sem tabela: não tem `database/` nem migração, e nenhuma rota escreve. Cada seção do painel tem a própria rota em `/api/v1/dashboard` e falha sozinha (decisão 37 do acordo). Os números saem dos outros módulos, sempre pelo `public.py` deles. O painel não tem filtro de período: cada seção fala do **último ciclo fechado** (ou do ciclo que o filtro do card escolheu, entre os 8 últimos), e o ciclo é escolhido aqui, uma vez, para todas as rotas falarem do mesmo.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público (vazio: nenhum módulo consome o painel) |
| `router.py` | `APIRouter` do prefixo `/api/v1/dashboard`, só admin, que inclui os roteadores de `routers/` |
| `routers/` | Uma rota por seção: `context` (os ciclos do filtro, o último fechamento e a hora da leitura) `financial` (cards do topo, CMV do período e perdas por causa) e `history` (evolução do CMV por ciclo) `stock` (estoque de hoje) `sales_menu` (vendas e cardápio) `production_count` (rendimento das ordens e confiabilidade da contagem) e `purchases_pending` (maiores compras do ciclo e pendências de hoje) |
| `schemas/` | Corpos de saída e a query do ciclo: `common` (`Variation`, `NoComparison`, `RevisionNote`), `cycle` (`CycleQuery`, `CycleRef`), `context`, `financial`, `history`, `stock`, `sales_menu`, `production_count` e `purchases_pending` |
| `services/` | Casos de uso: `cycles` (`pick_cycle` e `cycle_ref`, puras), `reads` (`load_cycles`, lido por toda rota), `variation` (variação e nota de revisão, puras), `context`, `financial`, `history`, `stock`, `sales_menu`, `production_count` e `purchases_pending` |
| `dependencies.py` | `AdminContext` e `admin_dependency`: só o admin (decisão 29) |
| `errors.py` | `cycle_not_found` (`DASHBOARD_CYCLE_NOT_FOUND`) |
| `constants.py` | `SELECTOR_CYCLES` (8), `CYCLES_LOOKUP` (9) e `CLOSINGS_LOOKUP` (50) |

## Dependências

- Camadas: `router → service`, sem repository: as leituras são dos outros módulos ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco).
- Depende de `auth`, `stock_count`, `inventory`, `sales`, `recipes` e `production`, sempre por `public.py` (os outros módulos entram com as seções).
- Quem usa, por `public.py`: nenhum módulo.

## Testes

`backend/tests/modules/dashboard/`. Rodar: `cd backend && uv run pytest tests/modules/dashboard`.

## Docs e specs

- [`docs/dashboard/ACORDO.md`](../../../../.agent/docs/dashboard/ACORDO.md): decisões do módulo
- [`specs/dashboard/`](../../../../.agent/specs/dashboard/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
