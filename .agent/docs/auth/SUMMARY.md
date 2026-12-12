# Auth — Resumo da implementação

_Última atualização: 2026-12-12 (Auth 18 a 21)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | `Settings` validado (`get_settings()`), com propriedades `migrations_database_url`, `cors_origins_list` e `refresh_cookie_params` | 01 |
| Backend | Engine async (psycopg3, `connect_timeout`, sem prepared statements) e dependência `get_db` | 01 |
| Backend | `GET /health` (fora do envelope), CORS com credenciais, `/docs` desligado em produção, `create_app()` | 01 |
| Backend | `Base` com `NAMING_CONVENTION`, `UUIDPrimaryKeyMixin`, `TimestampMixin` | 02 |
| Backend | Models `User`, `Company`, `CompanyMember`, `RefreshToken` e enum `CompanyRole`; migração `337a542d3fe4` | 02 |
| Backend | `alembic/env.py` síncrono, URL via `migrations_database_url`, `compare_type=True` | 02 |
| Backend | Senha Argon2id fora do event loop (`hash_password`, `verify_password` com rehash, `verify_dummy_password`) | 03 |
| Backend | Access token JWT (`create_access_token`, `decode_access_token` → `AccessTokenClaims` / `TokenError`) e refresh token opaco (SHA-256) | 03 |
| Backend | Cookie do refresh token (`set_refresh_cookie`, `clear_refresh_cookie`, `read_refresh_cookie`), de sessão ou persistente | 03 |
| Backend | Validadores `core/validators` (CNPJ alfanumérico, telefone, limites de senha) e tipos Pydantic `CNPJ`, `BRPhone`, `Password`, `NormalizedEmail`, `PersonName`, `TradeName` | 03 |
| Backend | `scripts/seed.py`: empresa + admin, idempotente, bloqueado em produção | 03 |
| Backend | `POST /api/v1/auth/register` (201 + cookie de sessão), `start_session` e `IssuedSession`, `AuthResponse` | 04 |
| Backend | Erros `EMAIL_ALREADY_REGISTERED` e `CNPJ_ALREADY_REGISTERED`, inclusive em cadastros simultâneos (nome da constraint) | 04 |
| Backend | `POST /api/v1/auth/login` com "Lembrar de mim", proteção contra enumeração (tempo e resposta iguais), empresa ativa mais antiga, rehash transparente, revogação do cookie anterior e limpeza de tokens expirados | 05 |
| Backend | `POST /api/v1/auth/refresh`: rotação com lock de linha, `409 REFRESH_RACE` (30 s entre abas), reuso revoga todas as sessões do usuário (log `refresh_token_reuse_detected`), revalidação de usuário/vínculo/empresa, sessão deslizante, `verify_origin` | 06 |; quem tem senha provisória pendente não renova a sessão (Revisão 5)
| Backend | `POST /api/v1/auth/logout`: `204` idempotente, revoga só o token do cookie, apaga o cookie, não exige access token | 07 |
| Backend | `SecurityContext` (JWT, sem consulta ao banco), `get_security_context`, `require_roles`, `CurrentContext`, `AdminContext`; erros `ACCESS_TOKEN_INVALID` (401 + `WWW-Authenticate`) e `FORBIDDEN_ROLE` (403) | 08 |
| Backend | Contrato público `public.py` e teste de arquitetura (`core` não importa `modules`; módulos só se importam pelo `public.py`) | decisão do usuário |
| Backend | `TenantMixin` e `AuditMixin` (FK `RESTRICT`, índice em `company_id`) para tabelas de negócio | 08 |
| Backend | `Cache-Control: no-store` em `/api/v1/auth/*` (middleware) e em todo `500` | 04 (antecipa 08 §6) |
| Backend | `users` com senha provisória (`must_change_password`, `temporary_password_expires_at`, `temporary_password_issued_at`, `temporary_password_issued_by`) e `uq_company_members_user_id` (um vínculo por usuário, ADR-001); migração `e74af3e26703` com conferência de duplicados | 13 |
| Backend | `generate_temporary_password()` (`XXXX-XXXX-XXXX`, alfabeto sem ambíguos, cerca de 59 bits) e validade de 7 dias | 13 |
| Backend | Contrato de membros para o `team` no `public.py` (implementação em `members.py`): DTOs, exceções de domínio e 12 funções sem `commit`, sempre filtradas por `company_id` | 13 |
| Backend | Login com etapa de troca de senha: `next_step` (`session` ou `change_password`), token de etapa (JWT `type: challenge`, 10 min, `purpose`, `rm`, `tpi`), `POST /api/v1/auth/change-password` com aceite dos termos, `TEMPORARY_PASSWORD_EXPIRED`, `STEP_TOKEN_INVALID`, `PASSWORD_REUSED` | 14 |
| Backend | Reautenticação no `public.py` (implementação em `credentials.py`): `verify_user_password` confere a senha do usuário logado e a validade da sessão na empresa, sem `commit` e sem log (usada pelo estorno de movimentações, Transactions 04) | 16 |
| Frontend | `shared/api/`: cliente Axios (`withCredentials`, Bearer, refresh transparente com uma única promessa compartilhada), ponte de sessão, `ApiError`/`toApiError`, `successEnvelope`/`paginatedEnvelope`, `queryClient` (retry só em rede e 5xx) | 09 |
| Frontend | `features/auth`: schemas zod das respostas, tipos derivados, `authService`, `useAuthStore` (sessão só em memória, lock entre abas, repetição no `REFRESH_RACE`, logout avisado às outras abas) | 09 |
| Frontend | Tela de login: `LoginView`, `LoginForm` (TanStack Form + zod, foco no primeiro erro, alerta anunciado), `useLogin` (senha fora do cache, `redirect` validado, `replace`), `AuthBrandPanel`, `AuthSplitLayout` | 10 |
| Frontend | Tela de cadastro: `RegisterView`, `RegisterForm` (máscaras de telefone e CNPJ alfanumérico, atalho "Fazer login" com o e-mail no estado do histórico), `PasswordStrengthMeter`, `useRegister`, `PublicLayout`; validadores `shared/utils/{cnpj,phone}` iguais aos do backend; build de produção exige `VITE_TERMS_URL`/`VITE_PRIVACY_URL` | 11 |
| Frontend | Rotas e guarda: `authRoutes` (`/login`, `/cadastro`, `/acesso-negado`, carregadas sob demanda), `router.ts` com `RouteMeta` tipado (`public`, `guestOnly`, `roles` herdado pelas filhas, `title`), rotas **protegidas por padrão**, `installAuthGuard` (sessão restaurada no F5 por `bootstrap()`, `redirect` validado, acesso negado por papel, login quando a sessão cai em qualquer aba, título da aba) | 12 |
| Frontend | `App.vue` com `SessionSplash` (após 150 ms), `SessionOfflineNotice` (tenta de novo sozinho no evento `online`) e anúncio da página para leitores de tela; `ForbiddenView`; `SessionPreviewView` **provisória** como `home` | 12 |
| Frontend | Etapa de troca de senha: `loginResponseSchema` (união por `next_step`), `authService.changePassword`, `passwordChallenge` só em memória na store, rota `/nova-senha` (`change-password`, `guestOnly` + `beforeEnter`), `useChangePassword` (aviso 60 s antes, volta ao login no fim), `ChangePasswordForm`, `ChangePasswordView`, aviso do histórico no login (`notice`), `password.schema.ts` e `TermsConsentLabel` compartilhados com o cadastro | 15 |
| Backend | `POST /api/v1/auth/me/password`: troca da própria senha com a senha atual; mantém a sessão do cookie e apaga as outras (sem cookie, todas; apagar, não revogar: ver o aprendizado de 2026-12-12); aviso por e-mail só ao admin; `422 INVALID_PASSWORD` e `422 PASSWORD_REUSED` | 18 |
| Backend | `auth/emails.py`: aviso "Sua senha do RistoApp foi alterada" e `send_auth_email` (background, a falha do provedor só vai ao log) | 18 |
| Backend | Recuperação de senha do admin por código de 6 dígitos: tabela `password_reset_codes` (HMAC, 15 min, 5 erros invalidam, 3 códigos por hora; migração `1af3ac05cf25`), `POST /auth/password-reset/{request,verify,confirm}`, token de etapa `reset_password`, e-mail do código; ao concluir apaga todas as sessões e invalida os outros códigos | 19 |
| Backend | `core/email` (`EmailSender`, motores `console`, `memory` e `resend`) e `EMAIL_BACKEND`, `EMAIL_FROM`, `RESEND_API_KEY` no `Settings` | CORE-03 |
| Frontend | Página `/minha-conta/senha` ("Alterar senha") para todos os papéis, no menu do usuário; a rota-mãe "Minha conta" passou ao `router.ts` | 20 |
| Frontend | `/recuperar-senha` em três passos (e-mail, código, senha nova), "Esqueci minha senha" do login levando a ela, aviso de sucesso no login (`noticeTone`); `VITE_PASSWORD_HELP_URL` removido | 21 |
| Frontend | Vitest + @vue/test-utils + jsdom + axios-mock-adapter (`npm run test`) | 09 |
| Testes | Suíte em dois modos (`TEST_DB=neon` padrão / `local`), schema via `alembic upgrade head`, fixtures `db_session` (rollback por teste) e `client` (`get_db` sobrescrito) | 01 (Revisão 5) |

## Arquivos principais
- `frontend/src/shared/api/`: `client.ts`, `session.ts`, `errors.ts`, `envelope.ts`, `query-client.ts`
- `frontend/src/features/auth/`: `schemas/session.schema.ts`, `types.ts`, `service.ts`, `store.ts`
- `frontend/src/main.ts`: composição, ponte de sessão e instalação da guarda (depois do Pinia, antes do `app.use(router)`)
- `frontend/src/router.ts`: cria o router, junta as rotas das features e tipa o `RouteMeta`
- `frontend/src/App.vue`: carregamento, sem conexão e anúncio de navegação
- `frontend/src/features/auth/route.ts`: rotas da feature e `installAuthGuard`
- `frontend/src/features/auth/{views,components,composables}/`: telas, blocos e casos de uso de autenticação
- `frontend/src/shared/layout/AuthSplitLayout.vue` e `PublicLayout.vue`: layouts das telas públicas
- `frontend/src/shared/utils/{cnpj,phone}.ts`: validação igual à do backend (Spec 03)
- `backend/src/core/config.py`: `Settings` e `get_settings()`
- `backend/src/core/database/session.py`: `engine`, `AsyncSessionLocal`, `get_db`
- `backend/src/core/health.py`: `GET /health`
- `backend/src/core/database/base.py`: `Base`, convenção de nomes e mixins
- `backend/src/modules/auth/database/model.py`: os 4 models de autenticação
- `backend/alembic/versions/337a542d3fe4_auth_create_auth_schema.py`: schema de autenticação
- `backend/src/modules/auth/security/`: `password.py`, `tokens.py`, `cookies.py`
- `backend/src/core/validators/`: `cnpj.py`, `phone.py`, `password.py`, `types.py`
- `backend/scripts/seed.py`: seed de desenvolvimento
- `backend/src/modules/auth/router.py`: rotas `/api/v1/auth/*`; grava e apaga o cookie
- `backend/src/modules/auth/service.py`: casos de uso de sessão (`register`, `login`, `refresh`, `logout`, `start_session`)
- `backend/src/modules/auth/database/repository.py`: consultas e inserts de auth
- `backend/src/modules/auth/public.py`: **contrato público** do módulo, o único arquivo que outros módulos importam
- `backend/src/modules/auth/members.py`: funções de membros do contrato (Spec 13), usadas pelo `team`
- `backend/src/modules/auth/{emails.py,security/reset_codes.py}`: e-mails do módulo e o código de recuperação em HMAC (Auth 18 e 19)
- `frontend/src/features/auth/{views/OwnPasswordView.vue,views/PasswordResetView.vue,composables/usePasswordReset.ts}`: troca da própria senha e recuperação (Auth 20 e 21)
- `backend/src/modules/auth/dependencies.py`: implementação de `SecurityContext`, `get_security_context`, `require_roles`, aliases e `verify_origin`
- `backend/src/modules/auth/{schema,errors,constants}.py`
- `backend/src/main.py`: `create_app()`, CORS, handlers e routers
- `backend/tests/conftest.py`: variáveis de teste, modos de banco e fixtures compartilhadas

## Como usar / integrar
- **Frontend, chamar a API:** um `service.ts` por feature usa `http` de `@/shared/api/client` com `http.post<unknown>` e valida com `successEnvelope(schema).parse(data).data`. Erro na tela: `toApiError(error)` → `code`, `message`, `fields`.
- **Frontend, sessão:** `useAuthStore()` (`user`, `company`, `role`, `hasRole`, `isAuthenticated`, `logout`). A store não navega: quem leva ao login quando a sessão cai é o `watch` da guarda.
- **Frontend, rota nova:** exportar as rotas da feature no `route.ts` dela e juntar no `router.ts`. Sem `meta`, a rota exige login; `meta.roles` restringe por papel (vale para as filhas); `meta.guestOnly` só para quem não está logado; `meta.title` vira "Título | RistoApp". A guarda de papéis é conveniência: a permissão real é do backend.
- **Frontend, formulários:** schema do TanStack Form em `onChange` + `onSubmit`, erro exibido com `meta.isBlurred` ou após tentativa de envio (Specs 10 e 11, Revisão 3).
- Configuração: sempre `get_settings()`; nunca `os.environ`.
- Banco numa rota: `db: AsyncSession = Depends(get_db)`.
- Model novo: herdar `UUIDPrimaryKeyMixin, TimestampMixin, Base` e importar o módulo no `alembic/env.py`.
- Schemas de entrada: tipos de `src.core.validators` (normalizam e validam; mensagens em PT-BR para a tela).
- Cookies: o service devolve `IssuedSession`, e o router grava o cookie com `_session_response` (regra de backend §2; decisão do usuário, Revisão 2 das Specs 04–07).
- Seed local: `docker compose exec backend uv run python -m scripts.seed --name ... --email ... --company ... [--cnpj ...]` (senha pedida sem eco).
- **Membros (módulo `team`):** `from src.modules.auth import public as auth` e as funções de membros. Elas recebem a `AsyncSession`, não fazem `commit` (o service do `team` controla a transação) e devolvem `MemberInfo`/`IssuedTemporaryPassword`. Membro de outra empresa → `None`/`False`. Erros esperados saem como `EmailAlreadyInUseError` e `MemberAlreadyVerifiedError`, que o `team` converte em `AppError`.
- **Rota protegida (outros módulos):** importar de `src.modules.auth.public`. `ctx: CurrentContext` (qualquer logado), `ctx: AdminContext`, ou `Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))`. Aliases de combinação de papéis ficam no `dependencies.py` do módulo que os usa.
- **Tabela de negócio:** `class X(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base)`; toda consulta filtra por `ctx.company_id`, registro de outra empresa responde `404`, escrita grava `company_id`/`created_by` do contexto (08 §5.2).
- Relacionamentos são `lazy="raise"`: carregar com `selectinload`.
- Testes de API: fixture `client` (`httpx.AsyncClient`) + `@pytest.mark.anyio`. Testes de banco: fixture `db_session`.

## Pendências conhecidas
- **Recuperação por e-mail (acordo, P1 a P6; com o usuário):** registrar o domínio próprio, criar a conta no Resend e verificar o domínio (SPF, DKIM, DMARC), configurar `EMAIL_BACKEND=resend`, `EMAIL_FROM` e `RESEND_API_KEY` no Render **antes do deploy** (em produção o `Settings` não sobe sem eles), testar a entrega no Gmail e no Outlook, incluir o Resend na Política de Privacidade e acompanhar o limite de 100 e-mails por dia do plano gratuito.
- **Verificação no navegador da série (feita em 2026-12-12, local, backend `console`):** pendem só o que exige o mundo real: teclado numérico e gerenciador de senhas no celular, o aviso de 60 s antes do fim do passo 3 (10 min de espera; coberto por teste), e o menu do cozinheiro (coberto por teste).
- Login e "Crie sua senha": conferir manualmente o preenchimento por gerenciadores de senha (Spec 10 §12, Spec 15 §11).
- Deploy: `frontend/vercel.json` criado (proxy `/api/*` para o Render e rewrite das rotas para `/index.html`). **Trocar `https://backend.invalid` pela URL do backend no Render** antes do deploy; o endereço reservado garante que nada vá para um servidor alheio enquanto isso.
- Trocar a `SessionPreviewView` pela home do `inventory` (Spec 12 §8.5); o import no `router.ts` está marcado como `PROVISÓRIO`.
- Foto do painel: licença de uso a confirmar; o original de 18 MB saiu de `src` e não vai para o Git.
- Termos de Uso e Política de Privacidade: publicar e configurar `VITE_TERMS_URL`/`VITE_PRIVACY_URL` (o build de produção falha sem elas) e alinhar com `TERMS_VERSION`. Até lá, deploys **só de teste** usam as páginas provisórias `frontend/public/{termos,privacidade}.html` ("em elaboração"); não abrir para clientes com elas.
- `cpf-cnpj-validator` segue no `package.json` sem uso (pode ser removido).
- Textos a revisar: "Login Administrativo" (Spec 10 §10.1); estatísticas do painel só com números confirmados.
- Mudança de papel ou desativação vale no próximo refresh (até 15–30 min): o contexto não consulta o banco (08 §4.1).
- Validar a matriz de permissões (08 §7) com quem opera o restaurante; RLS no Postgres é defesa futura (08 §8).
- O access token continua válido até expirar depois do logout (07 §6); o aviso às outras abas é da Spec 09.
- "Sair de todos os dispositivos" fica fora do MVP (07 §6).
- E-mails em domínios de uso especial (`.local`, `.test`, `localhost`) são recusados pelo `NormalizedEmail`. Use domínios comuns em testes e exemplos.
- Rate limiting de login e cadastro (03 §9): spec futura.
- O `backend/.env` de cada desenvolvedor precisa de `DATABASE_URL`, `SECRET_KEY` e `CORS_ORIGINS` (ver `.env.example`). O `DATABASE_URL_DEVELOP*` antigo não é mais lido.
- Modelo de domínio em produção (01 §7): **opção C** escolhida pelo usuário em 2026-09-25 (proxy na Vercel; `VITE_API_BASE_URL` indefinida, `REFRESH_COOKIE_SAMESITE=lax`, `REFRESH_COOKIE_SECURE=true`, `CORS_ORIGINS` com o domínio da Vercel). Migrar para a B quando houver domínio próprio. Valores comentados nos `.env.example`.
