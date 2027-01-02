# Specs de Autenticação — RistoApp

Índice das specs de autenticação e isolamento multi-tenant, a partir da RFC "Arquitetura de Autenticação e Multi-Tenancy (N:N)". Encontre a tarefa, o arquivo ou o conceito nas tabelas e abra **só a spec e a seção indicadas**. Os componentes visuais (`shared/components/`) têm série própria, fora deste índice.

Sumário: [1 Mapa](#1-mapa-das-specs) · [2 Dependências](#2-dependências-e-ordem-de-implementação) · [3 Por tarefa](#3-roteamento-por-tarefa) · [4 Por arquivo](#4-roteamento-por-arquivo-do-repositório) · [5 Endpoints](#5-endpoints-da-api) · [6 Erros](#6-códigos-de-erro) · [7 Variáveis](#7-variáveis-de-ambiente-e-constantes) · [8 Decisões](#8-decisões-transversais) · [9 Pendências](#9-pendências) · [10 Convenções](#10-convenções-destas-specs)

---

## 1. Mapa das specs

> As Specs 13, 14 e 15 fazem parte da série da gestão de equipe. Ordem de implementação: [roteiro do `team`](../team/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | O que entrega |
|------|---------|--------|---------------|
| 01 | [`SPEC-01-CONFIG-AUTH.md`](./completed/SPEC-01-CONFIG-AUTH.md) | Backend | Variáveis de ambiente validadas, conexão async com o PostgreSQL (psycopg3/Neon), CORS, parâmetros do cookie, `/health` |
| 02 | [`SPEC-02-MODELS-AUTH.md`](./completed/SPEC-02-MODELS-AUTH.md) | Backend | Tabelas `users`, `companies`, `company_members`, `refresh_tokens`; convenção de nomes; Alembic |
| 03 | [`SPEC-03-UTILS-AUTH.md`](./completed/SPEC-03-UTILS-AUTH.md) | Backend | Hash Argon2id, JWT, refresh token opaco, cookie, validadores (CNPJ alfanumérico, telefone, senha), seed |
| 04 | [`SPEC-04-TENANT-AUTH.md`](./completed/SPEC-04-TENANT-AUTH.md) | Backend | `POST /auth/register`, padrão de erro `AppError`, `AuthResponse`, `start_session` |
| 05 | [`SPEC-05-LOGIN-AUTH.md`](./completed/SPEC-05-LOGIN-AUTH.md) | Backend | `POST /auth/login`, "Lembrar de mim", proteção contra enumeração, escolha da empresa |
| 06 | [`SPEC-06-REFRESH-AUTH.md`](./completed/SPEC-06-REFRESH-AUTH.md) | Backend | `POST /auth/refresh` com rotação, detecção de reuso, tolerância entre abas, verificação de `Origin` |
| 07 | [`SPEC-07-LOGOUT-AUTH.md`](./completed/SPEC-07-LOGOUT-AUTH.md) | Backend | `POST /auth/logout` idempotente |
| 08 | [`SPEC-08-SECURITY-CONTEXT-AUTH.md`](./completed/SPEC-08-SECURITY-CONTEXT-AUTH.md) | Backend | `SecurityContext`, `require_roles`, `TenantMixin`/`AuditMixin`, regras de isolamento por `company_id` |
| 09 | [`SPEC-09-FRONT-CONFIG.md`](./completed/SPEC-09-FRONT-CONFIG.md) | Frontend | Cliente Axios, interceptor com fila de refresh, store Pinia, política do zod, camadas do frontend |
| 10 | [`SPEC-10-FRONT-LOGIN-SCREEN-AUTH.md`](./completed/SPEC-10-FRONT-LOGIN-SCREEN-AUTH.md) | Frontend | Tela de login, `useLogin`, validação do `redirect` |
| 11 | [`SPEC-11-FRONT-REGISTER-SCREEN-AUTH.md`](./completed/SPEC-11-FRONT-REGISTER-SCREEN-AUTH.md) | Frontend | Tela de cadastro, máscaras, medidor de força da senha, termos |
| 12 | [`SPEC-12-FRONT-GUARDS-SESSION-AUTH.md`](./completed/SPEC-12-FRONT-GUARDS-SESSION-AUTH.md) | Frontend | Rotas, guardas, restauração da sessão no F5, sem conexão, acesso negado |
| 13 | [`SPEC-13-MEMBERS-CONTRACT-AUTH.md`](./completed/SPEC-13-MEMBERS-CONTRACT-AUTH.md) | Backend | **Concluída.** Colunas de senha provisória, um vínculo por usuário, senha provisória e funções do `public.py` para o módulo `team` ([ADR-001](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)) |
| 14 | [`SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md`](./completed/SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md) | Backend | **Concluída.** Login com `next_step`, token de etapa, `POST /auth/change-password` com termos, senha provisória vencida |
| 15 | [`SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md`](./completed/SPEC-15-FRONT-PASSWORD-CHANGE-AUTH.md) | Frontend | **Concluída.** Login com `next_step`, token de etapa em memória, tela "Crie sua senha" (`/nova-senha`) com confirmação e termos |
| 16 | [`SPEC-16-PASSWORD-CHECK-AUTH.md`](./completed/SPEC-16-PASSWORD-CHECK-AUTH.md) | Backend | **Concluída.** (série do `transactions`, [roteiro](../transactions/ROTEIRO-IMPLEMENTACAO.md)). `verify_user_password` no `public.py`: confere a senha do usuário logado para o estorno |

---

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| 17 | [`SPEC-17-OPERATIONAL-CONTRACT-AUTH.md`](./completed/SPEC-17-OPERATIONAL-CONTRACT-AUTH.md) | Backend | Concluída | `verify_origin`, `hash_password`, `verify_password` e `get_active_member_by_user` no `public.py` |

### Série da recuperação e troca de senha (planejada)

Specs do [acordo](../../docs/auth/ACORDO.md) fechado em 2026-12-11. Ordem: CORE-03 → 18 → 19 → 20 → 21 (acordo §5). Branch `feat/auth`.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| [CORE-03](../core/completed/SPEC-03-EMAIL-CORE.md) | — | Backend | Concluída | `core/email` com os motores `console`, `memory` e `resend` |
| 18 | [`SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md`](./completed/SPEC-18-OWN-PASSWORD-CHANGE-AUTH.md) | Backend | Concluída | `POST /auth/me/password`: troca logado, mantém a sessão atual, aviso por e-mail ao admin |
| 19 | [`SPEC-19-PASSWORD-RESET-AUTH.md`](./completed/SPEC-19-PASSWORD-RESET-AUTH.md) | Backend | Concluída | `password_reset_codes` e `POST /auth/password-reset/{request,verify,confirm}` (só admin, código de 6 dígitos por e-mail) |
| 20 | [`SPEC-20-FRONT-OWN-PASSWORD-CHANGE-AUTH.md`](./completed/SPEC-20-FRONT-OWN-PASSWORD-CHANGE-AUTH.md) | Frontend | Concluída (verificação no navegador pendente) | Página "Alterar senha" (`/minha-conta/senha`) para todos os papéis; rota-mãe "Minha conta" no `router.ts` |
| 21 | [`SPEC-21-FRONT-PASSWORD-RESET-AUTH.md`](./completed/SPEC-21-FRONT-PASSWORD-RESET-AUTH.md) | Frontend | Concluída (verificação no navegador pendente) | Fluxo `/recuperar-senha` em três passos, link "Esqueci minha senha" do login e saída do `VITE_PASSWORD_HELP_URL` |

### Série da segurança do login e do dono (Lote 1)

Ordem, decisões confirmadas e o que fica fora: [roteiro](./ROADMAP-LOGIN-SECURITY-OWNER.md). Inclui a [Team 06 e a Team 07](../team/README.md). Numeração: Auth 22 a 30 reservadas a esta série (a 30 está livre); Auth 31 a 36 são do Lote 2.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| 22 | [`SPEC-22-OWNER-MARKER-AUTH.md`](./completed/SPEC-22-OWNER-MARKER-AUTH.md) | Backend | Concluída (2027-01-02) | `company_members.is_owner`, backfill e `company.is_owner` nas respostas de sessão |
| 23 | [`SPEC-23-LOG-EXTRA-AUTH.md`](./completed/SPEC-23-LOG-EXTRA-AUTH.md) | Backend | Concluída (2027-01-02) | Campos `extra` nos logs, com segredos mascarados |
| 24 | [`SPEC-24-SESSION-END-AUTH.md`](./completed/SPEC-24-SESSION-END-AUTH.md) | Backend | Concluída (2027-01-02) | Sessões encerradas por exclusão e teto absoluto de 90 dias |
| 25 | [`SPEC-25-LOGIN-THROTTLE-AUTH.md`](./completed/SPEC-25-LOGIN-THROTTLE-AUTH.md) | Backend | Concluída (2027-01-02) | `login_throttles`, `423 LOGIN_BLOCKED` e conexão liberada durante o Argon2 |
| 26 | [`SPEC-26-REAUTH-THROTTLE-AUTH.md`](./SPEC-26-REAUTH-THROTTLE-AUTH.md) | Backend | Backlog | `423 REAUTH_BLOCKED` em toda rota que pede a senha de novo |
| 27 | [`SPEC-27-TRUSTED-DEVICE-AUTH.md`](./SPEC-27-TRUSTED-DEVICE-AUTH.md) | Backend | Backlog | Cookie assinado de aparelho confiável, com balde próprio |
| 28 | [`SPEC-28-PASSWORD-RESET-LIMITS-AUTH.md`](./SPEC-28-PASSWORD-RESET-LIMITS-AUTH.md) | Backend | Backlog | Código de recuperação não é cancelado por pedido novo; limites por IP e geral |
| 29 | [`SPEC-29-FRONT-BLOCKED-AUTH.md`](./SPEC-29-FRONT-BLOCKED-AUTH.md) | Frontend | Backlog | Mensagem de bloqueio nas telas que pedem senha |

## 2. Dependências e ordem de implementação

```mermaid
flowchart LR
  S01[01 Configuração] --> S02[02 Modelagem]
  S02 --> S03[03 Segurança]
  S03 --> S04[04 Cadastro]
  S04 --> S05[05 Login]
  S05 --> S06[06 Refresh]
  S06 --> S07[07 Logout]
  S03 --> S08[08 RBAC e isolamento]
  S06 --> S08

  S04 & S05 & S06 & S07 & S08 --> S09[09 Base frontend]
  S09 --> S10[10 Tela de login]
  S10 --> S11[11 Tela de cadastro]
  S10 & S11 --> S12[12 Rotas e guardas]
```

**Fases sugeridas:**

| Fase | Specs | Resultado verificável |
|------|-------|-----------------------|
| 1. Fundação | 01, 02, 03 | Banco migrado, seed cria um admin, testes unitários de segurança passando |
| 2. API de sessão | 04, 05, 06, 07 | Cadastro, login, refresh e logout testáveis pelo Swagger (`/docs`) |
| 3. Proteção | 08 | Rotas de negócio podem exigir login e papel; padrão de isolamento pronto para o `inventory` |
| 4. Frontend base | 09 | Cliente HTTP e store testados com mocks |
| 5. Telas | 10, 11, 12 | Fluxo completo no navegador: cadastro → login → F5 → logout |

---

## 3. Roteamento por tarefa

### Ambiente e infraestrutura

| Preciso... | Onde |
|------------|------|
| Configurar o `.env` do backend | 01 §5 |
| Rodar localmente (Docker ou manual) | 01 §7 · 02 §6.4 |
| Entender os cuidados com o Neon (SSL, pooler, prepared statements) | 01 §6.2 |
| Decidir domínios de produção (afeta o cookie) | 01 §7 — **pendente** |
| Rodar migrações no deploy do Render | 02 §6.4 |
| Configurar o rewrite da Vercel para o F5 | 12 §5.1 |
| Criar um usuário admin para testes | 03 §10 |

### Banco de dados

| Preciso... | Onde |
|------------|------|
| Entender as 4 tabelas de autenticação | 02 §5.2 · SQL de referência em 02 §7 |
| Saber por que uma decisão de modelagem foi tomada (D1–D14) | 02 §4 |
| Criar uma **tabela de negócio** (ex.: `inventory`) | 08 §5.1 (mixins) · 08 §5.2 (regras) |
| Gerar e revisar uma migração | 02 §6.3 |

### Segurança no backend

| Preciso... | Onde |
|------------|------|
| Gerar ou verificar hash de senha | 03 §5 |
| Saber a política de senha | 03 §5.1 |
| Emitir ou validar o access token | 03 §6 |
| Gravar ou apagar o cookie do refresh token | 03 §7 |
| Validar CNPJ, telefone, e-mail ou senha em um schema Pydantic | 03 §8.3 |
| **Proteger uma rota** e exigir papel | 08 §4.2 |
| Garantir que uma consulta só veja dados do restaurante | 08 §5.2 |
| Revisar um PR que mexe em consultas de negócio | 08 §5.3 (checklist) |

### Fluxos de sessão

| Preciso entender... | Backend | Frontend |
|---------------------|---------|----------|
| O cadastro | 04 §6.4 | 11 §6 |
| O login e a ordem das verificações | 05 §6.1 | 10 §5 |
| Qual empresa o usuário acessa (MVP) | 05 §6.2 | — |
| Por que o F5 não desloga | 06 §2 | 12 §6 |
| A rotação e a detecção de roubo de token | 06 §6.4 | — |
| O que acontece com duas abas abertas | 06 §6.3 | 09 §7.4 (F4, F5) |
| O "Lembrar de mim" | 03 §7 · 05 §4 · 06 §6.6 | 10 §6.2 |
| O logout e o aviso às outras abas | 07 | 09 §7.4 (F6) · 12 §7 |
| Quanto tempo um papel alterado leva para valer | 06 §6.5 · 08 §4.1 | — |

### Frontend

| Preciso... | Onde |
|------------|------|
| Saber em qual camada/pasta criar um arquivo | 09 §3 (regra de pastas e dependências) |
| Decidir se uso zod ou só TypeScript | 09 §4 |
| Chamar a API | 09 §6.3 · 09 §7.3 (validar a resposta) |
| Tratar um erro da API em uma tela | 09 §6.2 (`toApiError`) · 10 §5 (`toFeedback`) |
| Criar um formulário novo | 10 §6.1 (TanStack Form) · 10 §5 (feedback de erros) |
| Criar uma rota ou tela protegida | 12 §4 (`meta`) · 12 §7 (guarda) |
| Restringir uma tela por papel | 12 §4 (`roles`, herdado pelas filhas) |
| Voltar à tela original após o login | 10 §4.2 · 12 §7 |
| Mostrar dados do usuário ou da empresa logada | 09 §7.4 (`useAuthStore`) |
| Substituir a tela provisória da `home` | 12 §8.5 |

---

## 4. Roteamento por arquivo do repositório

### Backend (`backend/`)

| Arquivo | Specs |
|---------|-------|
| `src/core/config.py` · `database/session.py` · `core/health.py` | 01 §6.1 · 01 §6.2 · 01 §6.3 |
| `src/core/database/base.py` | 02 §5.1 · 08 §5.1 |
| `src/core/errors.py` · `src/core/schemas.py` | [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md) (substitui 04 §5) |
| `src/core/validators/` | 03 §8 |
| `src/main.py` | 01 §6.4 · 04 §6.6 · 08 §6 |
| `modules/auth/database/model.py` | 02 §5.2 |
| `modules/auth/database/repository.py` | 04 §6.3 · 05 §6.2–6.3 · 06 §6.2, §6.4, §6.5 · 07 §5.2 |
| `modules/auth/security/password.py` · `tokens.py` · `cookies.py` | 03 §5 · 03 §6 · 03 §7 |
| `modules/auth/schema.py` | 04 §6.2 · 05 §5 |
| `modules/auth/service.py` | 04 §6.4 · 05 §6.1 · 06 §6.1 · 07 §5.1 |
| `modules/auth/router.py` | 04 §6.5 · 05 §6.4 · 06 §6.8 · 07 §5.3 |
| `modules/auth/dependencies.py` | 06 §6.7 · 08 §4 |
| `modules/auth/errors.py` | 04 §5.1 · 05 §6.5 · 06 §6.9 · 08 §4.3 |
| `modules/auth/constants.py` | 04 §6.1 · 06 §6.3 |
| `alembic/env.py` · `scripts/seed.py` | 02 §6.2 · 03 §10 |

### Frontend (`frontend/src/`)

| Arquivo | Specs |
|---------|-------|
| `main.ts` · `router.ts` · `App.vue` | 09 §8 · 12 §9.1 · 12 §4, §5.1 · 12 §8.1 |
| `env.d.ts` | 09 §5 · 10 §9 · 11 §9 |
| `shared/api/client.ts` · `session.ts` · `errors.ts` · `query-client.ts` | 09 §6.3 · 09 §6.1 · 09 §6.2 · 09 §6.4 |
| `shared/utils/cnpj.ts`, `phone.ts` | 11 §4 |
| `shared/layout/AuthSplitLayout.vue` · `PublicLayout.vue` | 10 §8 · 11 §11 |
| `features/auth/types.ts` · `service.ts` · `store.ts` | 09 §7.2 · 09 §7.3 · 09 §7.4 · 12 §6 |
| `features/auth/route.ts` | 12 §5 · 12 §7 |
| `features/auth/constants.ts` · `utils.ts` | 10 §9 · 11 §9 · 11 §7.1 |
| `features/auth/schemas/session.schema.ts` · `login.schema.ts` · `redirect.schema.ts` · `register.schema.ts` | 09 §7.1 · 10 §4.1 · 12 §9.2 · 10 §4.2 · 11 §5 |
| `features/auth/composables/useLogin.ts` · `useRegister.ts` | 10 §5 · 11 §6 |
| `features/auth/components/LoginForm.vue` · `AuthBrandPanel.vue` | 10 §6 · 10 §7 |
| `features/auth/components/RegisterForm.vue` · `PasswordStrengthMeter.vue` | 11 §8 · 11 §7 |
| `features/auth/components/SessionSplash.vue` · `SessionOfflineNotice.vue` | 12 §8.2 · 12 §8.3 |
| `features/auth/views/LoginView.vue` · `RegisterView.vue` · `ForbiddenView.vue` | 10 §10 · 11 §12 · 12 §8.4 |
| `features/auth/views/SessionPreviewView.vue` | 12 §8.5 — **provisória** |

---

## 5. Endpoints da API

Todos sob `/api/v1/auth`. Respostas com `Cache-Control: no-store` (08 §6). Todo corpo segue o envelope da [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md): sucesso `{ "success": true, "data": ... }` e erro `{ "success": false, "error": {...} }`.

| Método e rota | Autenticação | Resposta de sucesso | Spec |
|---------------|--------------|---------------------|------|
| `POST /register` | Nenhuma | `201` `AuthResponse` + cookie | 04 §4 |
| `POST /login` | Nenhuma | `200` com `next_step`: `session` = `AuthResponse` + cookie; `change_password` = `challenge_token` + `expires_in`, sem cookie | 05 §4 · 14 §4.1 |
| `POST /change-password` | Token de etapa no corpo | `200` `next_step = session` + `AuthResponse` + cookie | 14 §4.2 |
| `POST /refresh` | Cookie + `Origin` | `200` `AuthResponse` + novo cookie | 06 §5 |
| `POST /logout` | Cookie + `Origin` | `204` + cookie removido | 07 §4 |

`AuthResponse` (mesmo formato no cadastro, no login com `next_step = session`, na troca de senha e no refresh, dentro de `data`): `access_token`, `token_type`, `user { id, name, email }`, `company { id, trade_name, role }` — 04 §6.2 · validado no frontend em 09 §7.1.

Rotas de negócio usam o header `Authorization: Bearer <access_token>` e as dependências da 08 §4.

---

## 6. Códigos de erro

Formato de todos os erros: `{ "success": false, "error": { "code", "message", "field", "details" } }` — [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md) §4.

### Emitidos pelo backend

| Código | Status | Quando | Spec | Reação do frontend |
|--------|--------|--------|------|--------------------|
| `EMAIL_ALREADY_REGISTERED` | 409 | Cadastro com e-mail existente | 04 §5.1 | Erro no campo + atalho para o login (11 §6) |
| `CNPJ_ALREADY_REGISTERED` | 409 | Cadastro com CNPJ existente | 04 §5.1 | Erro no campo (11 §6) |
| `INVALID_CREDENTIALS` | 401 | E-mail inexistente ou senha errada | 05 §6.5 | Alerta, apaga a senha, **não** tenta refresh (10 §5) |
| `ACCOUNT_DISABLED` | 403 | Conta desativada (senha correta) | 05 §6.5 | Alerta (10 §5) |
| `NO_ACTIVE_COMPANY` | 403 | Sem vínculo ativo com empresa ativa | 05 §6.5 | Alerta (10 §5) |
| `TEMPORARY_PASSWORD_EXPIRED` | 403 | Senha provisória correta, mas vencida (login ou troca) | 14 §6.5 | Alerta com a mensagem; na troca, volta ao login (15 §8.2) |
| `STEP_TOKEN_INVALID` | 401 | Token de etapa ausente, vencido, de outro propósito, já usado ou de senha provisória regerada | 14 §6.3 | Volta ao login; **não** tenta refresh (15 §7.1) |
| `PASSWORD_REUSED` | 422 | Nova senha igual à provisória (`field = new_password`) | 14 §6.5 | Erro no campo (15 §8.2) |
| `SESSION_INVALID` | 401 | Refresh impossível (sem cookie, expirado, reuso, conta ou empresa desativada) | 06 §6.9 | Limpa a sessão e vai para o login (09 §7.4 · 12 §7) |
| `REFRESH_RACE` | 409 | Token rotacionado por outra aba há menos de 30 s | 06 §6.3 | Repete o refresh uma vez (09 §7.4) |
| `ORIGIN_NOT_ALLOWED` | 403 | `Origin` fora de `CORS_ORIGINS` | 06 §6.7 | — (indica configuração errada ou ataque) |
| `ACCESS_TOKEN_INVALID` | 401 | Access token ausente, expirado ou inválido | 08 §4.3 | Refresh transparente e repete a requisição (09 §6.3) |
| `FORBIDDEN_ROLE` | 403 | Papel sem permissão | 08 §4.3 | Mostra o erro; **não** tenta refresh |
| `VALIDATION_ERROR` | 422 | Corpo ou query inválidos (erros por campo em `error.details`) | [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md) §4.4 | Erros por campo (09 §6.2) |

### Gerados só no frontend (`toApiError`, 09 §6.2)

| Código | Quando |
|--------|--------|
| `NETWORK_ERROR` | Sem resposta do servidor |
| `INVALID_RESPONSE` | Resposta de sucesso fora do contrato (falha no schema zod) |
| `UNKNOWN` | Qualquer outro caso |

---

## 7. Variáveis de ambiente e constantes

### Backend (`backend/.env`) — 01 §5

| Variável | Padrão | Observação |
|----------|--------|------------|
| `ENVIRONMENT` | `development` | `development`, `test`, `production` |
| `DATABASE_URL` | — | Obrigatória; `postgresql+psycopg://` |
| `DATABASE_URL_MIGRATIONS` | `DATABASE_URL` | URL sem pooler do Neon, só para o Alembic |
| `SECRET_KEY` | — | Obrigatória; 32+ caracteres em produção |
| `JWT_ALGORITHM` | `HS256` | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | 15 a 30 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Sessão sem "Lembrar de mim" |
| `REFRESH_TOKEN_REMEMBER_DAYS` | `30` | Sessão com "Lembrar de mim" |
| `SESSION_ABSOLUTE_DAYS` | `90` | 30 a 365; teto de uma sessão, por mais que seja renovada (24) |
| `CORS_ORIGINS` | — | Obrigatória; nunca `*` |
| `REFRESH_COOKIE_NAME` / `_PATH` / `_SECURE` / `_SAMESITE` / `_DOMAIN` | ver 01 §5 | Dependem da decisão de domínio (01 §7) |

### Frontend (`frontend/.env`)

| Variável | Obrigatória | Spec |
|----------|-------------|------|
| `VITE_API_BASE_URL` | Sim (vazia se usar proxy da Vercel) | 09 §5 |
| `VITE_SUPPORT_URL` | Não (sem ela, os links de suporte somem) | 10 §9 |
| `VITE_TERMS_URL` | Sim em produção (build falha sem ela) | 11 §9 |
| `VITE_PRIVACY_URL` | Sim em produção (build falha sem ela) | 11 §9 |

### Constantes de código

| Constante | Valor | Onde | Regra |
|-----------|-------|------|-------|
| `TERMS_VERSION` | `"2026-09"` | 04 §6.1 | Muda sempre que o texto dos termos mudar |
| `REFRESH_REUSE_GRACE_SECONDS` | `30` | 06 §6.3 | Janela de tolerância entre abas |
| `CHALLENGE_TOKEN_TTL_MINUTES` | `10` | 14 §6.1 | Validade do token de etapa da troca de senha |
| `TEMPORARY_PASSWORD_TTL_DAYS` | `7` | 13 §5 | Validade da senha provisória |
| `USER_AGENT_MAX_LENGTH` | `255` | 04 §6.1 | Igual à coluna `device_info` |
| `PASSWORD_MIN_LENGTH` / `MAX` | `8` / `128` | 03 §5 · 11 §5 | Backend e frontend devem ser iguais |

### Dependências novas

| Onde | Pacotes | Spec |
|------|---------|------|
| Backend | `pyjwt`, `pwdlib[argon2]` | 03 §3 |
| Frontend (dev) | `vitest`, `@vue/test-utils`, `jsdom`, `axios-mock-adapter` | 09 §9 |

---

## 8. Decisões transversais

Regras que valem para o sistema inteiro, não só para a autenticação.

| Decisão | Onde está definida |
|---------|--------------------|
| O `company_id` vem sempre do token, nunca do cliente | 08 §5.2 (Regra 1) |
| Registro de outra empresa responde `404`, não `403` | 08 §5.2 (Regra 3) |
| Histórico de negócio usa `ON DELETE RESTRICT`: empresas e usuários são desativados, nunca excluídos | 08 §5.1 (I1, I2) |
| Todos os models têm `created_at` e `updated_at` | 02 §4 (D13) |
| Erros de negócio com `code` estável | [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md) §4.6 |
| Toda resposta usa o envelope `success` / `data` / `error` (e `meta` na paginação) | [CORE-01](../core/completed/SPEC-01-API-RESPONSES-CORE.md) |
| Access token só em memória; nunca em `localStorage` | 09 §7.4 (F1) |
| Cache do vue-query limpo ao sair | 09 §7.4 (F3) |
| Zod só em fronteiras de entrada (formulários, respostas da API, URL) | 09 §4 |
| Camada com um arquivo vira arquivo; com vários, vira pasta | 09 §3 |
| `shared` nunca importa `features` | 09 §3.1 |
| Rotas do frontend protegidas por padrão | 12 §4 |
| A guarda de papéis do frontend é conveniência; a permissão real é do backend | 12 §7 |
| Validações do frontend nunca mais restritas que as do backend | 09 §4.1 · 10 §4.1 · 11 §5 |

---

## 9. Pendências

### Antes do lançamento

| Pendência | Responsável | Spec |
|-----------|-------------|------|
| ~~Escolher o modelo de domínio em produção (A, B ou C)~~ Opção C escolhida (2026-09-25) | Técnico | 01 §7 |
| Publicar Termos de Uso e Política de Privacidade e alinhar com `TERMS_VERSION` | Jurídico / produto | 11 §9 · 04 §6.1 |
| Aprovar o novo texto do quadro "Ambiente exclusivo" | Produto | 11 §10 |
| Confirmar (ou manter ocultas) as estatísticas do painel de login | Negócio | 10 §7 |
| Confirmar a licença da foto do painel de login | Design | 10 §7 |
| Definir o canal de suporte (`VITE_SUPPORT_URL`) | Operação | 10 §9 |
| Revisar o título "Login Administrativo" | Produto | 10 §10.1 |
| Validar a matriz de permissões com quem opera o restaurante | Negócio | 08 §7 |
| Trocar `backend.invalid` pela URL do Render no `frontend/vercel.json` (rewrites já criados) | Técnico | 12 §5.1 · 01 §7 |
| Trocar a `SessionPreviewView` pela home do `inventory` | Técnico | 12 §8.5 |

### Fora do MVP (registrado para depois)

| Item | Onde foi registrado |
|------|---------------------|
| Recuperação de senha e confirmação de e-mail | 02 §2 · 10 §9 |
| Rate limiting de login e cadastro | 03 §9 |
| Seleção e troca de empresa | 05 §6.2 |
| "Sair de todos os dispositivos" | 07 §6 |
| Limpeza periódica de refresh tokens expirados | 05 §6.3 |
| Row-Level Security no Postgres | 08 §8 |
| Testes ponta a ponta (Playwright) | 10 §11 |

---

## 10. Convenções destas specs

- **Estrutura comum:** objetivo, escopo (dentro e fora), arquivos afetados, especificação técnica, critérios de aceite e casos de teste. Para implementar, siga as seções na ordem; para revisar, comece pelos critérios de aceite.
- **Revisões:** o campo `Status` indica a revisão atual e uma nota no topo resume o que mudou.
- **Ajustes cruzados:** quando uma spec altera outra, a alteração é aplicada nas duas (a 12 §9 lista os ajustes que fez nas Specs 09, 10 e 11).
- **Referências:** "05 §6.1" = Spec 05, seção 6.1.
- **A RFC continua sendo a origem.** Divergências dela são explicadas na própria spec (ex.: refresh devolvendo `AuthResponse` completo em 06 §2; papéis tipados em 08 §4).
