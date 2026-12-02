# `frontend/src/features/settings/` — Configurações (rota-pai das páginas)

> A rota-mãe de Configurações: página inicial e páginas agrupadas (Minha Conta, Preferências, Estação de Trabalho, Restaurante).

## Propósito

`settings` não importa as páginas de outras features: o `router.ts` as junta e passa a `createSettingsRoutes`. Cada página declara o grupo (`meta.settingsGroup`), a ordem (`settingsOrder`), os papéis e a descrição; o `SettingsLayout` desenha a volta, o grupo, o título, as ações da página e as abas do grupo (NAV-03). Hoje as páginas vêm de `team` e `operational`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `createSettingsRoutes(pages)`: rota-mãe sem papéis, rota índice `configuracoes` e o grupo de cada página no breadcrumb |
| `constants.ts` | `SETTINGS_GROUPS`: rótulo e ordem de cada grupo; tipo `SettingsGroup` |
| `views/` | `SettingsLayout.vue`: cabeçalho da página do grupo e abas (`BaseRouteTabs`) |

## Dependências

- Usa `shared/` e `vue-router`. Não importa de nenhuma outra feature.
- Quem usa: `router.ts` (composição).

## Testes

`route.test.ts`, `views/SettingsLayout.test.ts`, e os testes de rotas de `team` e `operational`. Rodar: `cd frontend && npx vitest run src/features/settings`.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
- [`specs/settings/`](../../../../.agent/specs/settings/README.md): série de Configurações (NAV-03 e seguintes)
