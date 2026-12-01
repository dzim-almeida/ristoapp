# Specs de Configurações (`settings`) — RistoApp

Índice da série de Configurações: conta, preferências, estação de trabalho e restaurante. Decisões numeradas no [acordo do `settings`](../../docs/settings/ACORDO.md) (fechado em 2026-12-01); telas em [`figma/LINKS.md`](../../docs/settings/figma/LINKS.md).

A série cruza módulos. Cada spec fica na pasta do módulo dono do código (skill `spec` §2.4), e este índice reúne a série inteira na ordem de implementação.

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela.

---

## 1. Mapa da série

Todas as specs da série estão escritas e aprovadas (2026-12-01). Ordem de implementação no [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

### Backend

| # | Spec | Arquivo | Situação | O que entrega |
|---|------|---------|----------|---------------|
| 1 | Auth 18 | [`SPEC-18-COMPANY-PROFILE-AUTH.md`](../auth/SPEC-18-COMPANY-PROFILE-AUTH.md) | Backlog (aprovada) | Razão social obrigatória, nome fantasia opcional, telefone comercial e endereço; cadastro com os campos novos; `get_company`/`update_company` |
| 2 | Auth 19 | [`SPEC-19-CNPJ-LOOKUP-AUTH.md`](../auth/SPEC-19-CNPJ-LOOKUP-AUTH.md) | Backlog (aprovada) | Busca dos dados da empresa pelo CNPJ (BrasilAPI) com limite por IP |
| 3 | Auth 20 | [`SPEC-20-MY-ACCOUNT-AUTH.md`](../auth/SPEC-20-MY-ACCOUNT-AUTH.md) | Backlog (aprovada) | `GET/PATCH /auth/me` |
| 4 | Auth 21 | [`SPEC-21-PASSWORD-SESSIONS-AUTH.md`](../auth/SPEC-21-PASSWORD-SESSIONS-AUTH.md) | Backlog (aprovada) | Troca de senha logado e sessões; `revoke_reason` |
| 5 | Settings 01 | [`SPEC-01-PREFERENCES-PARAMETERS-SETTINGS.md`](./SPEC-01-PREFERENCES-PARAMETERS-SETTINGS.md) | Backlog (aprovada) | Módulo `settings`: tema por usuário, parâmetros por empresa versionados, histórico, `get_parameters`/`get_parameters_at` |
| 6 | Settings 02 | [`SPEC-02-COMPANY-SETTINGS.md`](./SPEC-02-COMPANY-SETTINGS.md) | Backlog (aprovada) | Dados da Empresa (admin) pelo `auth.public`, com histórico e motivo |
| 7 | Tech-spec 17 | [`SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md`](../tech-spec/SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md) | Backlog (aprovada) | Fichas técnicas leem markup e faixas de CMV e margem do `settings` |
| 8 | Inventory 27 | [`SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md`](../inventory/SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md) | Backlog (aprovada) | Estoque crítico e "vence em breve" vindos do `settings` |
| 9 | Settings 03 | [`SPEC-03-NOTIFICATIONS-SETTINGS.md`](./SPEC-03-NOTIFICATIONS-SETTINGS.md) | Backlog (aprovada) | Notificações (admin e estoquista): tabela, preferências, Central, contagem, 90 dias; interface de fonte de notificações no `core` |
| 10 | Inventory 28 | [`SPEC-28-NOTIFICATIONS-INVENTORY.md`](../inventory/SPEC-28-NOTIFICATIONS-INVENTORY.md) | Backlog (aprovada) | Gera as notificações de estoque na gravação e registra a varredura de validade |

### Frontend

| # | Spec | Arquivo | Situação | O que entrega |
|---|------|---------|----------|---------------|
| 11 | Auth 22 | [`SPEC-22-FRONT-REGISTER-COMPANY-AUTH.md`](../auth/SPEC-22-FRONT-REGISTER-COMPANY-AUTH.md) | Backlog (aprovada) | Tela de cadastro com busca pelo CNPJ, razão social e nome fantasia (**vai no PR do backend**: a Auth 18 muda o corpo do cadastro) |
| 12 | UI 17 | [`SPEC-17-SETTINGS-NAV-UI.md`](../components/SPEC-17-SETTINGS-NAV-UI.md) | Backlog (aprovada) | Componentes: card de navegação com status, abas do grupo |
| 13 | NAV-03 | [`SPEC-03-SETTINGS-NAV.md`](../nav/SPEC-03-SETTINGS-NAV.md) | Backlog (aprovada) | Nova navegação de Configurações, grupos, breadcrumb, `/minha-conta` → Configurações, `/notificacoes`, rodapé e menu do avatar |
| 14 | Settings 04 | [`SPEC-04-FRONT-HOME-SETTINGS.md`](./SPEC-04-FRONT-HOME-SETTINGS.md) | Backlog (aprovada) | Página inicial de Configurações com resumo da conta e status |
| 15 | Auth 23 | [`SPEC-23-FRONT-ACCOUNT-PAGES-AUTH.md`](../auth/SPEC-23-FRONT-ACCOUNT-PAGES-AUTH.md) | Backlog (aprovada) | Telas Meu Perfil, Senha e Segurança, Sessões Ativas e Termos e Privacidade |
| 16 | Settings 05 | [`SPEC-05-FRONT-PAGES-SETTINGS.md`](./SPEC-05-FRONT-PAGES-SETTINGS.md) | Backlog (aprovada) | Aparência, Impressora e dispositivo, Dados da Empresa e Parâmetros (com histórico) |
| 17 | Settings 06 | [`SPEC-06-FRONT-NOTIFICATIONS-SETTINGS.md`](./SPEC-06-FRONT-NOTIFICATIONS-SETTINGS.md) | Backlog (aprovada) | Notificações: preferências, Central e sino com contagem |
| 18 | Tech-spec 18 | [`SPEC-18-FRONT-DEFAULT-MARKUP-TECH-SPEC.md`](../tech-spec/SPEC-18-FRONT-DEFAULT-MARKUP-TECH-SPEC.md) | Backlog (aprovada) | Ficha nova abre com o markup padrão do restaurante (vai no PR do backend, junto da Tech-spec 17) |

## 2. Dependências

```mermaid
flowchart LR
  A18["Auth 18<br/>empresa"] --> A19["Auth 19<br/>busca CNPJ"]
  A18 --> A20["Auth 20<br/>minha conta"] --> A21["Auth 21<br/>senha e sessões"]
  S01["Settings 01<br/>tema e parâmetros"] --> S02["Settings 02<br/>empresa"]
  A18 --> S02
  S01 --> T17["Tech-spec 17"] --> T18["Tech-spec 18"]
  S01 --> I27["Inventory 27"]
  S01 --> S03["Settings 03<br/>notificações"] --> I28["Inventory 28"]
  I27 --> I28
  A18 & A19 --> A22["Auth 22<br/>tela de cadastro"]
  U17["UI 17"] --> N03["NAV-03"] --> S04["Settings 04<br/>página inicial"]
  A20 --> S04
  N03 --> A23["Auth 23<br/>telas da conta"]
  A20 & A21 --> A23
  N03 --> S05["Settings 05"]
  S01 & S02 --> S05
  N03 --> S06["Settings 06<br/>notificações"]
  S03 --> S06
```

## 3. Entrega

- Branch da série: `feat/settings`, saindo da `develop`, com um commit por spec concluída (`AGENT.md` §7).
- **Dois PRs para a `develop`:**
  1. backend (specs 1 a 10) **mais a Auth 22 e a Tech-spec 18**, que adapta a tela de cadastro ao corpo novo da Auth 18;
  2. o restante do frontend (specs 12 a 17).
- Escolha do usuário em 2026-12-01: adotar as recomendações do agente e parar só em decisão importante.

## 4. Referências

- [Acordo](../../docs/settings/ACORDO.md) · [README do módulo](../../docs/settings/README.md) · [Figma](../../docs/settings/figma/LINKS.md)
- Documento de origem: [`anexos/`](../../docs/settings/anexos/RistoApp_Configuracoes_Etapas_1_e_2.docx)
