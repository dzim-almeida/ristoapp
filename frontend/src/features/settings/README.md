# `frontend/src/features/settings/` — Configurações (rota-pai das páginas)

> A página-mãe de Configurações, com as abas das páginas de outras features.

## Propósito

`settings` não importa nenhuma dessas páginas: o `router.ts` as junta e passa a `createSettingsRoutes`, que monta as abas (`meta.settingsTabs`) a partir do título e do caminho de cada página. Hoje as páginas vêm de `team` e `operational` (`router.ts`).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `createSettingsRoutes(pages)` e o tipo `SettingsTab` |
| `views/` | `SettingsView.vue`: o título e as abas das páginas filhas |

## Dependências

- Usa `shared/` e `vue-router`. Não importa de nenhuma outra feature.
- Quem usa: `router.ts` (composição). `operational` o importa só no teste de rotas.

## Testes

`frontend/src/router.test.ts` e o teste de rotas de `operational`. Rodar: `cd frontend && npx vitest run src/router.test.ts`.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
- [`team/README.md`](../../../../.agent/specs/team/README.md): Team 04 (abas de Configurações)
