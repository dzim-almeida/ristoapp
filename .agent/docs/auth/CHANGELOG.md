# Auth — Histórico de alterações

> Entradas anteriores a 2026-09-25: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-02 — Auth 23 Telas de Minha Conta (frontend)
**Módulos afetados:** auth, nav (`router.ts`)
### Adicionado
- Meu Perfil (`/configuracoes/perfil`): nome e telefone com "Salvar alterações" só com mudança, e-mail só leitura, vínculo com cargo, restaurante, data de entrada e status. O nome novo vai para a sessão (`setUserName`): rodapé e menu mudam na hora.
- Senha e Segurança (`/configuracoes/senha`): troca de senha logado (a sessão atual fica, com token novo) e "Esqueci minha senha" por cargo.
- Sessões Ativas (`/configuracoes/sessoes`): lista com "Sessão atual", "Encerrar sessão remota" e "Encerrar todas as demais", com confirmação.
- Termos e Privacidade (`/configuracoes/termos`): versão e data do aceite dos dois documentos, com "Consultar".
- `authService.getMe`, `updateMe`, `changeMyPassword`, `listSessions`, `endSession`, `endOtherSessions`; Meu Perfil e Senha no menu do avatar.
### Decisões
- Revisão 1 na Auth 23 (textos do Figma que a spec não trazia, padrões do sistema nos cards, verificação no navegador no fim da série).

## 2026-12-02 — Auth 22 Cadastro com busca pelo CNPJ (frontend)
**Módulos afetados:** auth
### Adicionado
- `authService.lookupCnpj` com o schema `cnpj-lookup.schema.ts`, e o `useCnpjLookup` (espera de 400 ms, resposta atrasada descartada, falha vira "indisponível").
- Avisos da busca no cadastro: encontrado (verde), indisponível (amarelo), não encontrado (neutro) e "Buscando os dados do CNPJ…"; ajuda com o endereço encontrado.
### Alterado
- O bloco "Dados da empresa" começa pelo CNPJ e pede "Razão social" (obrigatória) e "Nome fantasia (opcional)", preenchidos pela busca sem sobrescrever o que foi digitado.
- O corpo do cadastro leva `corporate_name`, `trade_name` (ou `null`) e o `address` da busca. Se a API recusar o endereço, o próximo envio vai sem ele.
### Decisões
- Revisão 1 na Auth 22 (avisos com o `BaseAlert` do sistema; verificação no navegador no fim da série).
## 2026-12-02 — Auth 21 Troca de senha logado e gestão das sessões
**Módulos afetados:** auth, team (motivo nas revogações)
### Adicionado
- `POST /api/v1/auth/me/password`: confere a senha atual, grava a nova, encerra as outras sessões e gira a atual (mantém o "Lembrar de mim"); erros `CURRENT_PASSWORD_INVALID` (400) e `PASSWORD_REUSED` (422).
- `GET /api/v1/auth/sessions` (até 50, com `device_label` legível e `is_current` pelo cookie), `DELETE /api/v1/auth/sessions/{session_id}` (`404 SESSION_NOT_FOUND`, `409 CANNOT_END_CURRENT_SESSION`) e `POST /api/v1/auth/sessions/end-others`.
- `refresh_tokens.revoke_reason` com `RevokeReason` e a constraint `ck_refresh_tokens_revoke_reason_valid` (migração `94508acac7a3`, sem preenchimento).
- `sessions.py` (`change_my_password`, `list_my_sessions`, `end_session`, `end_other_sessions`, `describe_device`); logs `password_changed`, `session_ended`, `other_sessions_ended` só com ids e contagem.
- `tests/modules/auth/test_my_password.py`, `test_my_sessions.py` e os casos 21–24 em `test_refresh.py`.
### Alterado
- Toda revogação grava o motivo (login, logout, rotação, contexto inválido, reuso, membro, senha provisória, senha trocada, encerrada pelo usuário).
- Reuso do refresh token só para token girado ou revogado antes da coluna; revogação intencional responde `401 SESSION_INVALID` sem derrubar as outras sessões (inclusive logo depois do logout, que antes dava `409 REFRESH_RACE`).
### Decisões
- Revisão (skill `code-review` §3): um achado importante corrigido (cookie expirado contava como sessão atual). `downgrade` não verificado (bloqueado pelo classificador). `TEST_DB=local uv run pytest`: 2234 passed.

## 2026-12-02 — Auth 20 Minha conta: ler e editar o próprio perfil
**Módulos afetados:** auth
### Adicionado
- `GET /api/v1/auth/me` e `PATCH /api/v1/auth/me` (qualquer cargo): perfil, cargo, data de entrada, empresa (`display_name`) e aceite dos termos; edição do nome e do telefone por substituição.
- `account.py` (`get_my_account`, `update_my_profile`), `repository.get_account` e os schemas `MyAccountOut`, `MyCompanyOut`, `MyTermsOut`, `UpdateMyProfileRequest`.
- Log `profile_updated` só com o `user_id`; sem mudança real, nada é escrito.
- `tests/modules/auth/test_my_account.py` (casos 1–15).
### Decisões
- Conta desativada depois do login responde `401 ACCESS_TOKEN_INVALID` (D2).
- Revisão (skill `code-review` §3): **✅ aprovado**, sem achados. `TEST_DB=local uv run pytest`: 2199 passed.

## 2026-12-02 — Auth 19 Busca dos dados da empresa pelo CNPJ (BrasilAPI)
**Módulos afetados:** auth, core (config)
### Adicionado
- `POST /api/v1/auth/cnpj-lookup` (pública): sempre `200` com `status` (`found`, `not_found`, `not_supported`, `unavailable`), razão social, nome fantasia e endereço no formato do `CompanyAddressIn`.
- `cnpj_lookup.py`: cliente da BrasilAPI com prazo total de 3 s, conversão dos campos (endereço tudo ou nada) e limite de 10 consultas por IP e 300 globais em 10 minutos, com log `cnpj_lookup_limited`.
- Tabela `auth_cnpj_lookups` (IP e momento, sem o CNPJ), migração `b6c965a18e09`; linhas com mais de 1 dia são apagadas a cada consulta.
- `CNPJ_LOOKUP_URL` e `CNPJ_LOOKUP_TIMEOUT_SECONDS` no `Settings` e no `.env.example`; `httpx` como dependência direta.
- `tests/modules/auth/test_cnpj_lookup.py` (casos 1–20 e o CEP numérico).
### Decisões
- Prazo total com `asyncio.timeout` além do `httpx.Timeout` (Revisão 1 da spec). `downgrade` não verificado (bloqueado pelo classificador).
- Revisão (skill `code-review` §3): **⚠️ aprovado com ressalvas**, uma sugestão (limites de tamanho repetidos das colunas). `TEST_DB=local uv run pytest`: 2180 passed.

## 2026-12-01 — Auth 18 Razão social, nome fantasia, telefone e endereço da empresa
**Módulos afetados:** auth, core (validadores), team (helper), settings (consumidor futuro)
### Adicionado
- `companies`: `phone` e as colunas `address_*` (CEP, logradouro, número, complemento, bairro, cidade, UF), com as constraints `ck_companies_phone_digits`, `ck_companies_address_zip_code_digits`, `ck_companies_address_state_valid` e `ck_companies_address_complete` (endereço tudo ou nada); `Company.display_name`. Migração `8ce04bd30f32`, que preenche a razão social com o nome fantasia.
- `core/validators/address.py` (`normalize_zip_code`, `is_valid_zip_code`, `BRAZIL_STATES`) e os tipos `CorporateName`, `ZipCode`, `StateCode` e `blank_to_none`.
- `CompanyAddressIn` e os campos `corporate_name`, `trade_name` opcional e `address` opcional no `POST /auth/register`.
- `company.py` no contrato público: `CompanyAddress`, `CompanyInfo`, `CompanyChanges`, `CompanyUpdate`, `get_company` e `update_company` (trava a linha, sem `commit`, `changed_fields` para o histórico).
- Testes: `test_address.py`, `test_company_contract.py` e os casos 7–21 nos arquivos existentes.
### Alterado
- `corporate_name` obrigatório e `trade_name` opcional. O `company.trade_name` das respostas de sessão é o nome exibido (fantasia ou razão social).
- `scripts/seed.py`: `--company` grava a razão social e o nome fantasia.
- `team/schema.py` importa `blank_to_none` do `core`.
### Decisões
- Revisão da spec com o que ficou fora da lista e o `downgrade` não verificado (recusado pelo classificador de permissões da sessão na nuvem).
- Revisão (skill `code-review` §3): **✅ aprovado**, sem achados. Verificado: aderência à spec e aos 27 casos automáticos; `Annotated[str, StringConstraints] | None` só no ramo do texto (aprendizado do Pydantic, `null` explícito testado); `FOR UPDATE` com `populate_existing`; nada de `commit` no contrato; contrato sem model do ORM (teste de arquitetura). `TEST_DB=local uv run pytest`: 2155 passed.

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

