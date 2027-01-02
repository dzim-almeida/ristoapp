# auth — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-11-17 — Guard sem sessão nas rotas do aparelho
**Módulos afetados:** auth (frontend), `App.vue`, operational (consumidor)
### Corrigido
- O guard de auth não chama `bootstrap`/`POST /auth/refresh` em rotas `meta.device`: o tablet da cozinha nunca abre a sessão de um usuário logado no mesmo navegador (decisão 34 do `operational`).
- `App.vue` não mostra "Verificando sua sessão" nem o aviso de sem conexão na área do aparelho.

## 2026-11-13 — Auth 17 Contrato público para o Modo Operacional
**Módulos afetados:** auth, operational (consumidor)
### Adicionado
- `get_active_member_by_user(session, *, company_id, user_id)` em `members.py` (consulta em `database/repository.py`): `MemberInfo` só com usuário, vínculo e empresa ativos; `None` sem dizer o motivo.
- `auth/public.py` reexporta `verify_origin`, `hash_password`, `verify_password` e a função nova.
- `tests/modules/auth/test_auth_operational_contract.py`.
### Alterado
- `tests/test_architecture.py` e `rules/backend-architecture.md` §4: `hash_password` e `verify_password` entram no contrato para o PIN (acordo do `operational`, decisão 16); `generate_temporary_password` continua fora.

## 2026-10-13 — SPEC-16 Conferir a senha do usuário logado (reautenticação)
**Módulos afetados:** auth (contrato público), inventory (consumidor futuro: Transactions 04)
### Adicionado
- `credentials.py` com `verify_user_password(session, *, user_id, company_id, password)`, exportada pelo `public.py` no bloco "Reauthentication (Auth 16)". Recusa pelo `get_session_context` (usuário, vínculo e empresa ativos, sem senha provisória pendente), `verify_dummy_password` quando a sessão não vale, senha vazia ou acima de 128 caracteres sem rodar o Argon2, rehash transparente na transação de quem chama. Sem `commit` e sem log.
- `tests/modules/auth/test_password_check.py`: 10 testes (casos 01 a 10; o 08 e o 09 no mesmo teste, com hash de custo menor).
- Fora da lista: `tests/test_architecture.py` — o caso 39 da Spec 13 fixa a lista exata do `public.py`; ganhou `AUTH_REAUTH_API`.

## 2026-10-02 — Spec 11 Revisão 6 (exemplos do cadastro)
**Módulos afetados:** auth (frontend), components (stories)
### Alterado
- Placeholders do cadastro de restaurante sem dados pessoais: `Ex: Helena Martins` e `helena@seurestaurante.com`, o mesmo restaurante de exemplo do cadastro de membro.
- Dados de teste, stories (`RegisterForm`, `BaseInput`, `Compositions`) e o exemplo de resposta do `README.md` trocados do mesmo jeito.

## 2026-10-01 — Spec 06 Revisão 5 (achado da verificação da Team 05)
**Módulos afetados:** auth (refresh)
### Alterado
- `repository.get_session_context` exige `must_change_password = false`: depois de uma nova senha provisória, o refresh responde `401 SESSION_INVALID` na hora, sem `409 REFRESH_RACE` e sem o alarme falso `refresh_token_reuse_detected`.
### Testes
- Três casos em `test_refresh.py` (token revogado dentro e fora dos 30 s; token válido de quem precisa trocar a senha).
### Documentação
- `docs/auth/README.md` §1: bloco de estado com o vínculo único da ADR-001 e o primeiro acesso com senha provisória (pedido do usuário).

## 2026-10-01 — SPEC-15 Tela de troca de senha no primeiro acesso
**Módulos afetados:** auth (frontend)
### Adicionado
- `schemas/{password,change-password}.schema.ts`, `composables/useChangePassword.ts`, `components/{ChangePasswordForm,TermsConsentLabel}.vue`, `views/ChangePasswordView.vue`, rota `/nova-senha`.
- Store: `passwordChallenge`, `startPasswordChallenge`, `clearPasswordChallenge`, `hasValidPasswordChallenge`. Service: `changePassword`. Constantes da etapa.
- 47 casos de teste (schemas, store, `useLogin`, `useChangePassword`, rota, componentes).
### Alterado
- `authService.login` devolve a união `LoginResponse`; `useLogin` leva à troca de senha; `TEMPORARY_PASSWORD_EXPIRED` no login.
- `readLoginPrefill` devolve `{ email, notice }`; o `LoginForm` mostra o aviso uma vez e o tira do `history.state`.
- `RegisterForm` usa `TermsConsentLabel` e `newPasswordSchema`; `/nova-senha` no `FALLBACK_PATHS`.
- Notas de revisão nas Specs 09, 10, 11 e 12.

## 2026-10-01 — Spec 06 Revisão 4 (pedida pela Team 03)
**Módulos afetados:** auth (backend), team
### Alterado
- `/auth/refresh`: token já revogado cujo usuário, vínculo ou empresa não estão mais ativos responde `401 SESSION_INVALID` direto, sem `REFRESH_RACE` nem alarme de reuso. Teste novo em `test_refresh.py` (dentro e fora da janela de 30 s).
- `test_members_contract.py` (caso 38) e `test_change_password.py` (caso 41) capturam o logger `src.modules.auth`, que tem `propagate: False`.

## 2026-10-01 — SPEC-14 Troca de senha no login
**Módulos afetados:** auth (backend)
### Adicionado
- Token de etapa em `security/tokens.py` (`ChallengePurpose`, `ChallengeClaims`, `create_challenge_token`, `decode_challenge_token`); `CHALLENGE_TOKEN_TTL_MINUTES` e `LoginStep`.
- `LoginSessionResponse`, `LoginChallengeResponse`, `LoginResponse` (união por `next_step`) e `ChangePasswordRequest`.
- `POST /api/v1/auth/change-password` (`service.change_password`, `repository.get_user_for_update`); erros `TEMPORARY_PASSWORD_EXPIRED`, `STEP_TOKEN_INVALID` e `PASSWORD_REUSED`.
- 41 testes: `test_challenge_token.py`, `test_change_password.py` e casos 09 a 19 em `test_login.py`.
### Alterado
- `/login`: com senha provisória pendente, devolve o token de etapa sem cookie; sem pendência, o `AuthResponse` ganha `next_step = "session"`. O cadastro continua sem `next_step`.
- Spec 05 (Revisão 4), `specs/auth/README.md` (§5, §6, §7) e `docs/auth/README.md`.
### Verificado
- Caso 39 provado: sem o `FOR UPDATE` do usuário, a troca e a exclusão simultâneas falham.

## 2026-10-01 — SPEC-13 Contrato de membros
**Módulos afetados:** auth (backend), team (consumidor do contrato)
### Adicionado
- Colunas de senha provisória em `users`, com `ck_users_temporary_password_expiry`, `ck_users_temporary_password_issued` e FK `fk_users_temporary_password_issued_by_users` (`SET NULL`); `uq_company_members_user_id`.
- Migração `e74af3e26703` (`auth: add member onboarding`), que para com mensagem clara se algum usuário tiver dois vínculos.
- `generate_temporary_password()` e `temporary_password_expires_at()` em `security/password.py`; constantes da senha provisória.
- `members.py` (DTOs, exceções e funções de membros) e consultas de membros no repository; reexportados pelo `public.py`.
- 50 testes: `test_temporary_password.py`, `test_members_contract.py` e casos novos em `test_models.py` e `test_architecture.py`.
### Alterado
- Spec 02 caso 10 invertido (vira a Spec 13 caso 05). Spec 05 casos 13 e 14 continuam, com a fixture `multi_company`, que remove a constraint dentro da transação do teste.
- `docs/auth/README.md`: resposta do `/auth/refresh` (`AuthResponse` no envelope). `rules/backend-architecture.md` §4: contrato atual do `auth`.
### Decisões
- Implementação em `members.py`, com o `public.py` só como vitrine (opção recomendada pela spec).
- Testes antigos de dois vínculos: inverter o da Spec 02 e manter os da Spec 05 com a constraint removida no teste (usuário).
### Verificado
- Migração: `upgrade`, `downgrade -1`, `upgrade` e `alembic check` no banco local, que estava no head anterior; o bloco de duplicados parou a migração com a mensagem da §4.3. Testes de lock provados (falham sem `FOR UPDATE`).

## 2026-09-25 — SPEC-12 Rotas, guardas e inicialização da sessão
**Módulos afetados:** auth (frontend)
### Adicionado
- `route.ts` (`authRoutes`, `installAuthGuard`), `bootstrap()`/`bootstrapError` na store; `components/{SessionSplash,SessionOfflineNotice}.vue`; `views/{ForbiddenView,SessionPreviewView}.vue` (esta provisória).
- 47 testes novos (casos 01–31 da §11, mais retry do `App.vue`, rota desconhecida e logout na `home`).
### Alterado
- `router.ts`: rotas compostas explicitamente (sai o `import.meta.glob`), `RouteMeta` tipado, `export default`.
- `main.ts`: guarda instalada depois do Pinia e antes do `app.use(router)`.
- `App.vue`: carregamento, sem conexão e região `aria-live`.
### Decisões
- `watch` da guarda só reage a sessão que cai (`authenticated → anonymous`); retry com `force: true` e aviso visível até decidir (Revisão 1).
### Verificado
- Ponta a ponta no navegador com o backend local: cadastro → `/`, F5 mantém a sessão, rota protegida sem sessão → login com `redirect` → volta após entrar (e-mail, Tab, senha, Enter), redirecionamentos com sessão, logout em uma aba leva a outra ao login, axe sem violações nas telas novas.

## 2026-09-25 — Correção: validação dos formulários de login e cadastro (SPEC-10 e SPEC-11, Revisão 3)
**Módulos afetados:** auth (frontend)
### Corrigido
- Login e cadastro não enviavam no preenchimento real: o `onBlur` no nível do formulário gravava erros em todos os campos, que ficavam mesmo depois de corrigidos e bloqueavam o envio. Agora `onChange` + `onSubmit`, com o erro exibido depois de sair do campo ou tentar enviar.
- 4 testes novos simulando o preenchimento real (com `blur`).

## 2026-09-24 — SPEC-11 Tela de cadastro
**Módulos afetados:** auth (frontend), components
### Adicionado
- `views/RegisterView.vue`, `components/{RegisterForm,PasswordStrengthMeter}.vue`, `composables/useRegister.ts`, `schemas/register.schema.ts`, `utils.ts` (força da senha); `shared/layout/PublicLayout.vue`; `shared/utils/{cnpj,phone}.ts` (substituem o marcador `shared/utils.ts`).
- Constantes de registro (`REGISTER_FIELD_ORDER`, máscaras, links dos termos); `VITE_TERMS_URL`/`VITE_PRIVACY_URL`.
- Checagem no `vite.config.ts`: build de produção falha sem os links dos termos.
- Stories do formulário, do medidor e da página; 70 testes novos.
### Decisões
- Texto novo do quadro de ambiente, textos transcritos do Figma e tokens do medidor e do degradê (usuário).
- `RegisterFeedback.code` para o atalho "Fazer login" (Revisão 2).

## 2026-09-24 — SPEC-10 Tela de login
**Módulos afetados:** auth (frontend), components
### Adicionado
- `views/LoginView.vue`, `components/{LoginForm,AuthBrandPanel}.vue`, `composables/useLogin.ts`, `schemas/{login,redirect}.schema.ts`, `constants.ts`; `shared/layout/AuthSplitLayout.vue`; `shared/assets/login-panel.webp` (1280×2048, 96 KB).
- Stories do `LoginForm` (estados da §6.3), do `AuthBrandPanel` e da página inteira; 56 testes novos.
- `VITE_SUPPORT_URL` e `VITE_PASSWORD_HELP_URL` no `env.d.ts`.
### Alterado
- `.storybook/preview.ts`: rotas nomeadas `login`, `register`, `home`.
- `types.ts`: `BrandStat`.
### Decisões
- Foto a partir do original do usuário, recortada como no Figma; `<picture>` para não baixar no celular.
- Textos do painel e do rodapé transcritos do Figma (usuário). "Esqueci minha senha" via `VITE_PASSWORD_HELP_URL` (usuário).

## 2026-09-24 — SPEC-09 Base do frontend
**Módulos afetados:** auth (frontend)
### Adicionado
- `shared/api/`: `client.ts`, `session.ts`, `errors.ts`, `envelope.ts`, `query-client.ts`.
- `features/auth/`: `schemas/session.schema.ts`, `types.ts`, `service.ts`, `store.ts`; `src/env.d.ts`.
- Vitest, @vue/test-utils, jsdom, axios-mock-adapter; script `test`; bloco `test` no `vite.config.ts`.
- 61 testes (casos 01–44, mais envelope, rejeição de 409/422/5xx e `skipAuthRefresh` em todo o `authService`).
### Alterado
- `main.ts`: composição com a ponte de sessão.
### Removido
- Marcadores `shared/api.ts` e `features/auth/schemas.ts`.
### Corrigido
- `index.html` apontava para `/src/app/main.ts` (build e dev server quebrados desde a estrutura inicial).
### Decisões
- `envelope.ts` próprio e bloco `test` no `vite.config.ts` (usuário). `installAuthGuard` fica para a Spec 12.

## 2026-09-24 — Contrato público `public.py`
**Módulos afetados:** auth (regra de backend)
### Adicionado
- `src/modules/auth/public.py`: reexporta `SecurityContext`, `CurrentContext`, `AdminContext`, `get_security_context`, `require_roles` e `CompanyRole`.
- `tests/test_architecture.py`: `core` nunca importa `modules`; módulos só se importam pelo `public.py`; superfície do contrato do `auth`.
### Alterado
- `rules/backend-architecture.md` §1, §2, §4 e §7; `AGENT.md` §5; Spec 08 (Revisão 4).
### Decisões
- Nome `public.py` (e não `api.py`, que se confundiria com o cliente HTTP do frontend e com as rotas). Sem models do ORM e sem `commit` no contrato (usuário, 2026-09-24).

## 2026-09-24 — SPEC-08 SecurityContext, RBAC e isolamento
**Módulos afetados:** core, auth
### Adicionado
- `SecurityContext`, `get_security_context`, `require_roles`, `CurrentContext`, `AdminContext` em `src/modules/auth/dependencies.py`.
- Erros `ACCESS_TOKEN_INVALID` e `FORBIDDEN_ROLE`.
- `TenantMixin` e `AuditMixin` em `src/core/database/base.py`.
- `tests/modules/auth/test_dependencies.py` (casos 01–17, mais combinações de papéis e o esquema Bearer no OpenAPI).
### Decisões
- Middleware `no-store` já existia desde a Spec 04 (Revisão 2).
- Model de teste com metadata própria, criado dentro da transação do teste (Revisão 3).

## 2026-09-24 — SPEC-07 Logout
**Módulos afetados:** auth
### Adicionado
- `POST /api/v1/auth/logout` (`service.logout`), com `verify_origin`.
- `tests/modules/auth/test_logout.py` (casos 01–11).
### Alterado
- `revoke_refresh_token_by_hash` grava `updated_at` explicitamente (07 §5.2).

## 2026-09-24 — SPEC-06 Refresh com rotação (RTR)
**Módulos afetados:** auth
### Adicionado
- `POST /api/v1/auth/refresh` (`service.refresh`, `_handle_reuse`), com `AuthResponse` completo.
- `dependencies.py` com `verify_origin`; `REFRESH_REUSE_GRACE_SECONDS`.
- Erros `SESSION_INVALID`, `REFRESH_RACE`, `ORIGIN_NOT_ALLOWED`.
- Repository: `get_refresh_token_for_update`, `get_session_context`, `revoke_all_user_tokens`.
- `tests/modules/auth/test_refresh.py` (casos 01–22). O caso 16 usa sessões reais e uma pausa após a leitura do token: sem o `FOR UPDATE` ele falha (`[200, 200]`).
### Decisões
- O router passa o `client_ip` ao service e apaga o cookie só em `SESSION_INVALID` (Revisões 2 e 3).

## 2026-09-24 — SPEC-05 Login
**Módulos afetados:** auth
### Adicionado
- `POST /api/v1/auth/login` (`LoginRequest`, `service.login`).
- Erros `INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`, `NO_ACTIVE_COMPANY`.
- Repository: `get_user_by_email`, `get_first_active_membership`, `revoke_refresh_token_by_hash`, `delete_expired_refresh_tokens`.
- `tests/modules/auth/test_login.py` (casos 01–23, mais senha ausente).
### Decisões
- O router lê o cookie anterior e o passa ao service (Revisão 2).

## 2026-09-24 — SPEC-04 Cadastro de restaurante
**Módulos afetados:** core, auth
### Adicionado
- `POST /api/v1/auth/register`, com `RegisterRequest`, `AuthResponse`, `start_session` e `IssuedSession`.
- `src/modules/auth/{constants,errors}.py`, `repository.py` (checagens e inserts).
- Middleware `Cache-Control: no-store` para `/api/v1/auth/*` em `create_app()`.
- `tests/modules/auth/test_register.py` (casos 01–23, mais a corrida no CNPJ).
### Alterado
- `src/core/errors.py`: o `500` genérico envia `Cache-Control: no-store`.
- `src/main.py`: router de auth registrado.
### Decisões
- O service não conhece `Request`/`Response`: o router lê e grava o cookie (usuário; Revisão 2 das Specs 04–07).
- Middleware da Spec 08 §6 antecipado (usuário).

## 2026-09-24 — SPEC-03 Utilitários de segurança, validadores e seed
**Módulos afetados:** core, auth
### Adicionado
- Dependências `pyjwt` e `pwdlib[argon2]`.
- `src/modules/auth/security/` (`password.py`, `tokens.py`, `cookies.py`).
- `src/core/validators/` (`cnpj.py`, `phone.py`, `password.py`, `types.py`, `__init__.py`).
- `scripts/seed.py` e `scripts/__init__.py`.
- Testes: `tests/modules/auth/test_security.py`, `tests/core/validators/test_{cnpj,phone,types}.py`, `tests/scripts/test_seed.py` (casos 01–47 e extras).
### Alterado
- `docker-compose.yml`: volume `./backend/scripts:/app/scripts`.
### Decisões
- Limites de senha em `core/validators/password.py`, para `core` não importar de `modules` (usuário).
- Arquivos de teste de tipos e seed espelhando `src/` e `scripts/` (usuário).
- Erros do seed impressos sem o valor digitado, para não ecoar a senha.

## 2026-09-24 — SPEC-02 Modelagem e migrações
**Módulos afetados:** core, auth
### Adicionado
- Models `User`, `Company`, `CompanyMember`, `RefreshToken` e `CompanyRole` em `src/modules/auth/database/model.py` (substituem o `User` inicial).
- Migração `337a542d3fe4` (revisa `4622fa727f96`).
- `tests/modules/auth/test_models.py` (casos 01–20, mais o default do `id` no banco e o aceite dos termos sem data).
### Alterado
- `src/core/database/base.py`: `NAMING_CONVENTION`, `UUIDPrimaryKeyMixin`, `TimestampMixin`.
- `alembic/env.py`: síncrono, models importados direto, `compare_type=True`, loggers preservados em execução in-process.
- `alembic.ini`: `sqlalchemy.url` vazia.
- `tests/conftest.py`: `alembic upgrade head` por sessão; no modo `neon`, recriação do `public` da branch efêmera.
### Decisões
- `users` sem dados em todos os ambientes: colunas `NOT NULL` adicionadas direto (usuário).
- Rename condicional da PK `users_pkey` → `pk_users`, mantido no downgrade.

## 2026-09-24 — SPEC-01 Configuração e estrutura base
**Módulos afetados:** core, auth
### Adicionado
- `src/core/health.py` (`GET /health`).
- `tests/core/test_config.py` (casos 01–12 e 17, mais obrigatórias e cache) e `tests/core/test_app.py` (casos 13–16).
- Fixtures `db_session` e `client` em `tests/conftest.py`.
### Alterado
- `src/core/config.py`: `Settings` completo com validações de segurança; `get_settings()` com cache.
- `src/core/database/session.py`: engine async a partir de `DATABASE_URL`, `get_db` (substitui `get_async_session`).
- `src/main.py`: `create_app()`, CORS com credenciais, docs desligados em produção, router `/health`.
- `alembic/env.py`: URL via `get_settings().migrations_database_url`.
- `docker-compose.yml`: `SECRET_KEY`, `CORS_ORIGINS` e cookie de desenvolvimento no serviço `backend`.
- `.env.example` com as variáveis novas.
- `tests/conftest.py`: variáveis de teste fixas, modos `neon`/`local`, `anyio_backend` de sessão com `SelectorEventLoop` no Windows.
- `tests/test_db_manager.py`: sem `TestSettings()` na importação (o `.env.test` só é exigido no modo `neon`).
### Removido
- `tests/modules/auth/test_user.py` (model antigo; aprovado pelo usuário).
### Decisões
- Testes em dois modos, Neon como padrão e `local` para os ciclos de TDD; recriação do schema só na branch efêmera (usuário, Revisão 5).
- Alias global `settings` não mantido: seus usos foram migrados para `get_settings()`.
