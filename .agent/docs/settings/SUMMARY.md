# Settings — Resumo da implementação

_Última atualização: 2026-12-02 (série de Configurações concluída e integrada em `feat/settings`; verificação ponta a ponta pendente)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Módulo `src/modules/settings/` (só depende do `auth.public` e do `core`): preferência de tema por usuário (`GET/PATCH /settings/preferences`) | Settings 01 |
| Backend | Parâmetros operacionais por empresa, **versionados** (nunca reescritos): faixas de CMV e margem, markup padrão, estoque crítico (% do mínimo), "vence em breve" (horas); padrões iguais às constantes de antes; confirmação no primeiro salvamento; histórico com motivo (`/settings/parameters`, `/settings/parameters/history`, admin) | Settings 01 |
| Backend | `settings.public.get_parameters` e `get_parameters_at` (meta da época, decisão 27) | Settings 01 |
| Backend | Dados da Empresa pelo `auth.public` (`get_company`/`update_company`) com histórico JSONB e motivo (`/settings/company`, `/settings/company/history`, admin) | Settings 02 |
| Backend | Notificações in-app de admin e estoquista: tabela por destinatário, preferências (2 opcionais, 2 obrigatórias), Central, resumo, marcar lida/todas, retenção de 90 dias, varredura no máximo a cada 15 min por empresa pela interface `core/notifications.py` | Settings 03 |
| Outros módulos | `recipes` e `inventory` leem os parâmetros do `settings` (Tech-spec 17, Inventory 27); o `inventory` gera as notificações de estoque na gravação e registra a varredura de lotes (Inventory 28); `auth`: empresa com razão social, telefone e endereço, busca por CNPJ na BrasilAPI, `/auth/me`, troca de senha logado e sessões com `revoke_reason` (Auth 18–21) | — |
| Frontend | `UI 17` (`BaseNavCard`, `BaseRouteTabs`) e NAV-03: Configurações por grupos, página inicial para todos, abas do grupo, breadcrumb com grupo, `/minha-conta` → `/configuracoes/meu-pin`, rodapé com usuário e restaurante, menu do avatar | UI 17, NAV-03 |
| Frontend | Página inicial com resumo da conta e status por card | Settings 04 |
| Frontend | Aparência (Dark e System "em breve"), Impressora e dispositivo (teste pela janela do navegador, estado do pareamento), Dados da Empresa e Parâmetros com o diálogo de histórico | Settings 05 |
| Frontend | Preferências de notificação, Central (`/notificacoes`) e sino com contagem | Settings 06 |
| Frontend | Cadastro com busca por CNPJ, razão social e nome fantasia (Auth 22); telas de Minha Conta (Auth 23); ficha nova com o markup do restaurante (Tech-spec 18) | — |

## Arquivos principais
- `backend/src/modules/settings/`: `router.py`, `service.py` (tema e parâmetros), `company.py`, `notifications.py`, `public.py`, `database/{model,repository}.py`
- `backend/src/core/notifications.py`: `NotificationKind`, `NotificationEvent`, `NotificationSource` e o registro das fontes
- `frontend/src/features/settings/`: `route.ts` (grupos), `views/` (`SettingsLayout`, `SettingsHomeView`, Aparência, Estação, Empresa, Parâmetros, Notificações, Central)
- `frontend/src/shared/layout/MainLayout/useUnreadNotifications.ts` e `PageActions.vue`

## Como usar / integrar
- **Parâmetro novo:** coluna em `settings_parameter_versions` (migração) e no `OperationalParameters`; padrão em `DEFAULT_PARAMETERS`. Quem consome lê `get_parameters` uma vez por caso de uso, com o `company_id` do contexto.
- **Notificação nova:** um `NotificationKind` no `core`; quem gera chama `settings.public.notify` (sem `commit`) ou registra uma `NotificationSource` no `main.py`. Textos em PT-BR, nunca valores em R$.
- **Página nova em Configurações:** rota da feature com `meta.settingsGroup`, `settingsOrder`, `description` e `roles`; o `router.ts` junta em `createSettingsRoutes`.

## Pendências conhecidas
- **Verificação ponta a ponta no navegador** (roteiro §3): pendente no fechamento.
- **Suíte do backend no Neon:** não rodada (antes do PR, ou "não verificado").
- Tema escuro aplicado, Tablet e Dark no design, troca de e-mail, notificações do cozinheiro, impressão por Bluetooth e fuso horário: fora do escopo (acordo §7).
- `BaseSwitch` não existe: o interruptor das preferências é local da feature (candidato a componente de UI).
- A notificação de lote não leva ao lote (sem o insumo no evento).
- Commit intermediário `wip(settings)` na história da `feat/settings-front` (fora da regra de um commit por spec).
