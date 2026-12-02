# Settings — Histórico de alterações

## 2026-12-02 — Settings 06 Notificações: preferências, Central e sino
**Módulos afetados:** settings, components (`shared/layout/MainLayout`: sino do `AppHeader` e `useUnreadNotifications`)
### Adicionado
- Configurações › Notificações (`/configuracoes/notificacoes`, admin e estoquista): uma linha por tipo, interruptor que grava na hora (volta e anuncia o erro se falhar), "Lotes vencidos" e "Estoque crítico" travados com o selo "Obrigatório".
- Central de Notificações (`/notificacoes`, fora de Configurações e do menu): filtros "Todas", "Não lidas" e "Lidas" com as contagens do resumo e o filtro na URL (`?filtro=nao-lidas`), lista paginada com ícone, selo do tipo, data ("Vence amanhã às 08:40", "Hoje, 07:55") e estado de leitura, "Marcar como lida" e "Marcar todas como lidas", vazios e erro com "Tentar de novo".
- Sino do cabeçalho para admin e estoquista: link para a Central, ponto vermelho e rótulo "Notificações ({n} não lidas)" com não lidas, estado ativo na Central; consulta na entrada, ao voltar o foco e a cada 60 s. O cozinheiro e o aparelho continuam com o sino desativado, sem consulta.
### Alterado
- A página inicial lê as preferências de notificação pela mesma consulta da página de preferências.
### Decisões
- Revisão 1 na Settings 06 (interruptor próprio, consulta única do resumo, singular, padrões do sistema sobre o Figma, volta de página vazia).
- Revisão (skill `code-review` §3): **✅ aprovado**. `npx vitest run`: 1997 passed; `vue-tsc` e lint limpos; axe sem violações nas stories das duas telas e do cabeçalho.

## 2026-12-02 — Settings 04 Página inicial de Configurações
**Módulos afetados:** settings
### Adicionado
- `SettingsHomeView` na rota índice de `/configuracoes`: título, card de resumo da conta (`AccountSummaryCard`) e os grupos de cards (`SettingsGroupGrid`) com `BaseNavCard`.
- Cards filtrados pelo cargo: só as rotas que existem e cujo `meta.roles` inclui o cargo; grupo vazio some. O grupo Restaurante leva o selo "Admin".
- `useSettingsStatuses`: uma `useQuery` por leitura (`/auth/me`, `/auth/sessions`, `/settings/notification-preferences`, `/settings/company`, `/settings/parameters`, `/team/members/summary`, `/operational/devices`), habilitada só para os cargos que abrem a página; falha ou carregamento deixam o card sem status.
- `home.schema.ts` e os tipos das leituras; `readLastPrintTest` exportado para o status da impressora.
### Decisões
- Revisão 1 na Settings 04 (Notificações só com a rota da Settings 06; tema sem leitura; singular para 1; avatar de 40 px; botão como caminho de teclado do resumo; cache compartilhado com a Settings 05).
- Revisão (skill `code-review` §3): **✅ aprovado**. `npx vitest run`: 1976 passed; `vue-tsc` e lint limpos; axe sem violações nas três stories.

## 2026-12-02 — Settings 05 Telas de Aparência, Impressora e dispositivo, Dados da Empresa e Parâmetros
**Módulos afetados:** settings, components (`BaseAlert` com tom `info`; `deviceHttp` com `skipDeviceHandlers`)
### Adicionado
- Aparência (`/configuracoes/aparencia`): Light escolhido; Dark e System "Em breve".
- Impressora e dispositivo (`/configuracoes/estacao`):
  - etiqueta de teste pela janela do navegador, com o último teste guardado no aparelho (`LAST_PRINT_TEST_KEY`);
  - estado do dispositivo operacional ("Pareado como …" ou "Parear este aparelho").
- Dados da Empresa (`/configuracoes/empresa`, admin): CNPJ só leitura, razão social, nome fantasia, telefone e endereço tudo ou nada, com motivo e "Histórico de alterações".
- Parâmetros Operacionais (`/configuracoes/parametros`, admin): aviso de confirmação, metas de CMV e margem, markup padrão, estoque crítico e "vence em breve", com motivo e "Histórico de auditoria".
- `ChangeHistoryDialog`: uma linha por campo alterado, em PT-BR e formatado, motivo e paginação.
### Decisões
- Revisões 1 a 3 na Settings 05 (o 401 do aparelho não abre o pareamento; tom `info` do alerta; textos do Figma e padrões do sistema).
## 2026-12-02 — Settings 03 Notificações (admin e estoquista)
**Módulos afetados:** settings, core (`notifications.py`), auth (`list_active_user_ids`)
### Adicionado
- `core/notifications.py`: `NotificationKind`, `MANDATORY_KINDS`, `NotificationEvent`, o protocolo `NotificationSource` e o registro das fontes (preenchido pelo `main.py`).
- Tabelas `settings_notifications` (índice único parcial por lote), `settings_notification_preferences` e `settings_notification_sweeps`; migração `84d15badc2ab`.
- `settings.public.notify`: entrega aos admins e estoquistas ativos, respeitando as preferências, numa instrução, sem `commit`.
- Rotas `GET /settings/notifications`, `GET /settings/notifications/summary`, `POST /settings/notifications/{id}/read`, `POST /settings/notifications/read-all` e `GET/PATCH /settings/notification-preferences` (`NotifiedContext`: admin e estoquista); erros `NOTIFICATION_NOT_FOUND` e `NOTIFICATION_MANDATORY`.
- Varredura na leitura da Central e do sino, no máximo uma por empresa a cada 15 min (linha de controle com upsert condicional), e retenção de 90 dias.
- `auth.public.list_active_user_ids`.
- Testes: `tests/core/test_notifications_registry.py`, `tests/modules/settings/test_notifications.py` e o caso 25 em `test_members_contract.py`.
### Decisões
- Revisão (skill `code-review` §3): **✅ aprovado**, uma sugestão (o pedido simultâneo espera a varredura terminar). `downgrade` não verificado (bloqueado pelo classificador). `TEST_DB=local uv run pytest`: 2351 passed.

## 2026-12-02 — Settings 02 Dados da Empresa (admin)
**Módulos afetados:** settings, auth (`public.py` exporta `CompanyAddressIn`)
### Adicionado
- `GET/PATCH /api/v1/settings/company` e `GET /api/v1/settings/company/history` (admin): razão social, nome fantasia, telefone e endereço pelo formulário inteiro; CNPJ só leitura; `404 COMPANY_NOT_FOUND` com a empresa inativa.
- Tabela `settings_company_changes` (pares antes e depois em JSONB, quem, quando e motivo), migração `85a0a8e2482a`; edição e histórico na mesma transação.
- `company.py` (`get_company_view`, `update_company`, `list_company_history`); log `company_updated` com ids e nomes de campos.
- `tests/modules/settings/test_company.py` (casos 1–16).
### Alterado
- `FieldChangeOut` (valores anuláveis) substitui o `ParameterChangeOut` e serve aos dois históricos.
### Decisões
- Empresa inativa no `GET` conferida pelo `get_active_member_by_user` do `auth.public`, sem mudar o `CompanyInfo` (Revisão 1 da spec).
- Revisão (skill `code-review` §3): **✅ aprovado**. `downgrade` não verificado (bloqueado pelo classificador). `TEST_DB=local uv run pytest`: 2303 passed.

## 2026-12-02 — Settings 01 Módulo `settings`: tema e parâmetros operacionais
**Módulos afetados:** settings (novo), core (logging), main.py
### Adicionado
- Módulo `backend/src/modules/settings/` com `public.py`, `router.py`, `schema.py`, `service.py`, `errors.py`, `constants.py`, `database/` e `README.md`; registrado no `main.py` (router e `NO_STORE_PREFIXES`), no `alembic/env.py` e no `core/logging.py` (`logs/settings.log`).
- Tabelas `settings_user_preferences` (tema por usuário) e `settings_parameter_versions` (versões imutáveis por empresa); migração `a3bb2e7353d9`.
- `GET/PATCH /api/v1/settings/preferences` (qualquer cargo), `GET/PATCH /api/v1/settings/parameters` e `GET /api/v1/settings/parameters/history` (admin), com `422 INVALID_PARAMETER_RANGES` e as mensagens de limite em PT-BR.
- Contrato público: `OperationalParameters`, `get_parameters`, `get_parameters_at`. Padrões iguais às constantes atuais do `recipes` e do `inventory` (teste do caso 27).
- Testes em `tests/modules/settings/` (casos 1–27).
### Decisões
- `OperationalParameters` fica em `constants.py` (junto do `DEFAULT_PARAMETERS`) e é reexportado pelo `public.py`, para o `constants.py` não importar o `public.py` (ciclo).
- "Agora" vem do relógio da aplicação, não do `now()` do Postgres, que fica fixo na transação.
- Revisão (skill `code-review` §3): **✅ aprovado**. `downgrade` não verificado (bloqueado pelo classificador). `TEST_DB=local uv run pytest`: 2280 passed.
