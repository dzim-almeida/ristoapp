# `frontend/src/features/settings/` — Configurações (rota-pai das páginas)

> A rota-mãe de Configurações: página inicial e páginas agrupadas (Minha Conta, Preferências, Estação de Trabalho, Restaurante).

## Propósito

`settings` não importa as páginas de outras features: o `router.ts` as junta e passa a `createSettingsRoutes`. Cada página declara o grupo (`meta.settingsGroup`), a ordem (`settingsOrder`), os papéis e a descrição; o `SettingsLayout` desenha a volta, o grupo, o título, as ações da página e as abas do grupo (NAV-03). Hoje as páginas vêm de `team` e `operational`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `route.ts` | `createSettingsRoutes(pages)`: rota-mãe sem papéis, rota índice `configuracoes` (`SettingsHomeView`), o grupo de cada página no breadcrumb e `notificationRoutes` (Central em `/notificacoes`, fora de Configurações) |
| `constants.ts` | `SETTINGS_GROUPS` (rótulo e ordem dos grupos), `HOME_CARDS` (cards da página inicial por grupo), `NOTIFICATION_KINDS` (textos, ícones e selos de cada tipo de notificação), `settingsKeys`, `LAST_PRINT_TEST_KEY`, UFs e nomes dos campos do histórico |
| `service.ts` | `settingsService`: leituras de status da página inicial, notificações (lista, leitura e preferências), preferências, parâmetros, empresa, históricos e o aparelho pareado (`deviceHttp` com `skipDeviceHandlers`) |
| `schemas/` | Respostas e formulários: leituras da página inicial (`home.schema`), notificações e o filtro da Central na URL (`notifications.schema`), preferências, parâmetros, empresa, histórico e aparelho |
| `types.ts` | Tipos derivados dos schemas e corpos dos `PATCH` |
| `utils.ts` | Formatação do histórico, do último teste de impressão e das datas da Central de Notificações |
| `composables/` | `useSettingsStatuses` (status dos cards da página inicial), `useNotificationPreferences`, `useNotifications`, `useNotificationActions`, `usePreferences`, `useLastPrintTest`, `useDeviceStatus`, `useCompany`, `useParameters`, `useChangeHistory` e `useNotice` |
| `components/` | `AccountSummaryCard`, `SettingsGroupGrid`, `NotificationPreferenceRow` (com o interruptor), `NotificationItem`, `ThemeOptions`, `LabelTestCard`, `DeviceStatusCard`, `CompanyForm`, `ParametersForm` e `ChangeHistoryDialog` |
| `views/` | `SettingsLayout.vue` (cabeçalho da página do grupo e abas), `SettingsHomeView.vue` (página inicial), `NotificationPreferencesView.vue`, `NotificationCenterView.vue` e as páginas Aparência, Impressora e dispositivo, Dados da Empresa e Parâmetros, com testes e stories |

## Dependências

- Usa `shared/` e `vue-router`. De outra feature, só a sessão (`features/auth/store`), como permite a regra do frontend.
- Quem usa: `router.ts` (composição).

## Testes

`route.test.ts`, `views/SettingsLayout.test.ts`, e os testes de rotas de `team` e `operational`. Rodar: `cd frontend && npx vitest run src/features/settings`.

## Docs e specs

- [`nav/SUMMARY.md`](../../../../.agent/docs/nav/SUMMARY.md): rotas da área autenticada
- [`specs/settings/`](../../../../.agent/specs/settings/README.md): série de Configurações (NAV-03 e seguintes)
