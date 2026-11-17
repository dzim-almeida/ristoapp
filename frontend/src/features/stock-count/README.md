# `frontend/src/features/stock-count/` — Contagem de estoque (placeholder)

> Rota e tela provisória da contagem de estoque.

## Propósito

A tela mostra `ModuleUnderConstruction` até existir a spec do módulo, que troca só a view (NAV-01, R1). Não há lógica, service nem store.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `stockCountRoutes`. Rotas filhas do `MainLayout` (NAV-01). |
| `views/` | `StockCountView.vue`: placeholder |

## Dependências

- Usa só `shared/layout` (`ModuleUnderConstruction`).
- Nenhuma outra feature importa esta.

## Testes

Sem testes próprios por enquanto. `frontend/src/router.test.ts` testa o roteador.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
- [`nav/README.md`](../../../../.agent/specs/nav/README.md): NAV-01
