# CODEMAP — onde fica cada módulo

Mapa de **módulo → código → docs → specs**. Use quando você sabe só o nome do módulo (ou só a pasta de código) e precisa achar o resto. Cada pasta de código tem um `README.md` com os arquivos dela (`AGENT.md` §5).

Os caminhos aqui são conferidos por `python3 .agent/tools/check_harness.py --check codemap`: citar pasta que não existe ou deixar uma pasta de código, `docs/{module}/` ou `specs/{module}/` sem linha falha a checagem.

## Módulos de negócio

| Módulo | Backend | Frontend | Docs | Specs |
|--------|---------|----------|------|-------|
| `core` | `backend/src/core/` | — | `.agent/docs/core/` | `.agent/specs/core/` |
| `auth` | `backend/src/modules/auth/` | `frontend/src/features/auth/` | `.agent/docs/auth/` | `.agent/specs/auth/` |
| `team` | `backend/src/modules/team/` | `frontend/src/features/team/` | `.agent/docs/team/` | `.agent/specs/team/` |
| `inventory` | `backend/src/modules/inventory/` | `frontend/src/features/inventory/` | `.agent/docs/inventory/` | `.agent/specs/inventory/` |
| `transactions` | `backend/src/modules/inventory/` (`services/ledger.py`, `routers/movements.py`) | `frontend/src/features/movements/` | `.agent/docs/transactions/` | `.agent/specs/transactions/` |
| `tech-spec` | `backend/src/modules/recipes/` | `frontend/src/features/recipes/` | `.agent/docs/tech-spec/` | `.agent/specs/tech-spec/` |
| `production` | `backend/src/modules/production/` | `frontend/src/features/production/` | `.agent/docs/production/` | `.agent/specs/production/` |
| `operational` | `backend/src/modules/operational/` | `frontend/src/features/operational/` | `.agent/docs/operational/` | `.agent/specs/operational/` |
| `sales` | `backend/src/modules/sales/` | `frontend/src/features/sales/` | `.agent/docs/sales/` | `.agent/specs/sales/` |
| `stock-count` | `backend/src/modules/stock_count/` | `frontend/src/features/stock-count/` | `.agent/docs/stock-count/` | `.agent/specs/stock-count/` |
| `purchasing` | `backend/src/modules/purchasing/` (compra, entregas e recebimentos; Purchasing 01) e `backend/src/modules/inventory/` (fornecedores e vendedores: `supplier_*`, `suppliers`; Inventory 52) | `frontend/src/features/purchasing/` (Fornecedores em `/compras/fornecedores`: Purchasing 01–04 e 14; Compras em `/compras`: lista, Nova compra, Sugestão, recebimento e encerramento, Purchasing 05–09; base das listas de compra, Purchasing 14) | `.agent/docs/purchasing/` | `.agent/specs/purchasing/` |
| `dashboard` | `backend/src/modules/dashboard/` (só leitura; Dashboard 01) | `frontend/src/features/dashboard/` (tela provisória) | `.agent/docs/dashboard/` | `.agent/specs/dashboard/` |

Notas:

- `transactions` **não tem pasta própria no backend**: o motor de movimentações vive dentro de `inventory`. No frontend é a feature `movements`.
- `tech-spec` é o nome do módulo nos docs e nas specs. O código se chama `recipes` (backend e frontend).
- `production` tem três acordos na mesma pasta de docs: `ACORDO.md` (ordens de produção), `ACORDO-LOTES.md` (parte 3: lotes, validade e etiquetas) e `ACORDO-REVISAO.md` (revisão de satisfação). O `SUMMARY.md` e o `CHANGELOG.md` cobrem o módulo inteiro.
- `operational` usa também os blocos do aparelho de `frontend/src/shared/components/` (`OperatorGrid`, `OperatorStrip`, `PinInput`, `PinPad`).
- `sales` não grava no estoque desde a Sales 20: só guarda o esperado pelas fichas e o expõe à Contagem pelo `public.py`.
- `sales` aparece também em outras features sem importação: o estoque lê `GET /sales/status` com schema próprio (`features/inventory/composables/useSalesStatus.ts`) e Movimentações liga o lançamento de vendas pelo nome da rota `vendas-lancamento`.

## Infraestrutura do repositório

Módulos sem código de aplicação.

| Módulo | Onde | Docs | Specs |
|--------|------|------|-------|
| `ci` | `.github/workflows/ci.yml` (workflow) · `.agent/skills/pr-loop/` (loop de PR) | `.agent/docs/ci/` | `.agent/specs/ci/` |

## Frontend transversal

Código que não pertence a um módulo de negócio. `shared/` nunca importa de `features/`.

| Pasta | O que é | Docs | Specs |
|-------|---------|------|-------|
| `frontend/src/shared/components/` | Componentes `Base*` (design system) | `.agent/docs/components/` | `.agent/specs/components/` |
| `frontend/src/shared/layout/` | Layouts da aplicação (`MainLayout`, `DeviceLayout`...) | `.agent/docs/nav/` | `.agent/specs/nav/` |
| `frontend/src/shared/api/` | Cliente HTTP, envelopes, erros e ponte de sessão | `.agent/docs/auth/` | `.agent/specs/auth/` |
| `frontend/src/shared/composables/` | Impressão de etiquetas e detecção de toque | `.agent/docs/components/` | `.agent/specs/components/` |
| `frontend/src/shared/utils/` | CNPJ, decimal, telefone e QR de lote | `.agent/docs/components/` | `.agent/specs/components/` |

As rotas da área autenticada (`nav`) ficam em `frontend/src/router.ts` e nas features provisórias `frontend/src/features/dashboard/`, `frontend/src/features/purchasing/` e `frontend/src/features/settings/` (a `frontend/src/features/stock-count/` deixou de ser provisória na Stock-Count 07). Docs e specs: `.agent/docs/nav/` e `.agent/specs/nav/`.

## Dependências entre módulos do backend

Só por `public.py` do outro módulo (testado em `backend/tests/test_architecture.py`).

| Módulo | Depende de |
|--------|------------|
| `auth` | — |
| `team` | `auth` |
| `inventory` | `auth` |
| `recipes` | `auth`, `inventory` |
| `production` | `auth`, `inventory`, `recipes` |
| `operational` | `auth`, `inventory`, `production`, `recipes` |
| `sales` | `auth`, `inventory`, `recipes` |
| `stock-count` | `auth`, `inventory` |
| `purchasing` | `auth`, `inventory`, `stock-count` |
| `dashboard` | `auth`, `inventory`, `sales`, `stock-count`, `tech-spec` |

No frontend, as features só leem a sessão de `auth` (`store.ts` e `types.ts`). `settings` não importa as páginas que agrupa: o `router.ts` as junta.
