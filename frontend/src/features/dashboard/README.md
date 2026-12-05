# `frontend/src/features/dashboard/` — Painel (placeholder)

> Rota e tela provisória do painel inicial.

## Propósito

A tela mostra `ModuleUnderConstruction` até existir a spec do módulo, que troca só a view (NAV-01, R1). Não há lógica, service nem store.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `dashboardRoutes`. Rota filha do `MainLayout` (NAV-01), só admin (NAV-03): os outros papéis vão ao início deles pela guarda. |
| `views/` | `DashboardView.vue`: placeholder |

## Dependências

- Usa só `shared/layout` (`ModuleUnderConstruction`).
- Nenhuma outra feature importa esta.

## Testes

Sem testes próprios por enquanto. `frontend/src/router.test.ts` testa o roteador.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
- [`specs/nav/`](../../../../.agent/specs/nav/README.md): NAV-01 e NAV-03
