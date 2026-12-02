# `frontend/src/shared/layout/` — Layouts da aplicação

> Os esqueletos de tela: área autenticada, aparelho compartilhado, páginas públicas e entrada.

## Propósito

O layout do aparelho reaproveita o `MainLayout` com a navegação própria do aparelho (`NAVIGATION_SCOPE`).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `MainLayout/` | Layout da área autenticada: cabeçalho, barra lateral (fixa e gaveta), rodapé, menu do usuário, `navigation.ts`, `useNavigation`, `PageActions` (ações da página ao lado do título do layout), `useSidebar`, `useUnreadNotifications` (contagem do sino de admin e estoquista, com schema próprio), `NotFoundView` e `ModuleUnderConstruction` |
| `DeviceLayout/` | Layout do aparelho compartilhado, sobre o `MainLayout`, com o cartão do aparelho na barra lateral |
| `PublicLayout.vue` | Páginas públicas: barra superior com marca e ações |
| `AuthSplitLayout.vue` | Tela dividida do login e do cadastro, com painel lateral só em telas largas |

## Dependências

- Usa `shared/components` e `shared/api` (o sino lê `GET /settings/notifications/summary`).
- Não importa de `features/`.
- Quem usa: `router.ts` e as rotas de cada feature.

## Testes

Testes e stories ao lado do código. Rodar: `cd frontend && npx vitest run src/shared/layout`.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas e navegação
- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): layout base (UI-03)
