# Auth — Histórico de alterações

> Entradas anteriores a 2026-09-25: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-29 — `develop` trazida para a `feat/auth`
**Módulos afetados:** auth (docs, migração)
### Alterado
- Merge da `develop` (compras, contagem de estoque, custo médio, specs condensadas) antes do PR. Conflitos só em docs: este CHANGELOG, o índice `learn/README.md` e as notas de revisão das Specs 02, 10 e 15, resolvidos mantendo os dois lados (texto condensado da `develop` mais as notas da série de recuperação e troca de senha).
- Migração de junção `f119b0841ec0`, sem operação: a `1af3ac05cf25` (Auth 19) e a ponta `3ae8ca4c588e` da `develop` saíam da mesma `6eefddedecbd`, e o `alembic upgrade head` dos testes recusaria as duas pontas.

## 2026-12-28 — E-mails no layout compartilhado (CORE-04)
**Módulos afetados:** auth (backend), core
### Alterado
- `password_changed_email` e `password_reset_code_email` passam a `compose_email`: cabeçalho com o logo, rodapé e pré-cabeçalho. Assunto, conteúdo, primeiro nome, horário de Brasília e destinatário iguais. "Não responda" sai do corpo e vai para o rodapé (que, com `EMAIL_REPLY_TO`, manda responder ao suporte). O código fica num `Highlight`, fora do assunto e do pré-cabeçalho (L11).
- Pré-cabeçalhos: "A senha da sua conta foi alterada em {data} às {hora}." e "Use o código para criar uma nova senha. Ele vale por 15 minutos.".
- Testes: casos 24 a 28 da CORE-04 em `test_auth_emails.py`; os casos 17 a 20 da Auth 18 sem edição.

## 2026-12-28 — Rodada final do frontend e critérios das Specs 20 e 21
**Módulos afetados:** auth (docs)
### Verificado
- Verificação completa do frontend depois do `c890f15`: `npm run test` (240 arquivos, 1925 testes), `vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` sem erros. Sem correção.
### Alterado
- Critérios de aceite das Specs 20 e 21 com a nota "adiada para o fim da série" atualizados pelo registro da verificação no navegador de 2026-12-12: marcados o outro aparelho que cai (Spec 20), o fluxo completo da recuperação e o F5 (Spec 21). Continuam abertos, com o motivo: recarregar a página e entrar com a senha nova e a antiga depois da troca (sem registro), o gerenciador de senhas, a sessão que cai depois da recuperação (registro só da troca) e o teclado numérico no celular.

## 2026-12-12 — Correções da verificação no navegador (Auth 18, 19 e 21)
**Módulos afetados:** auth (backend e frontend)
### Corrigido
- Auth 18 e 19: as outras sessões (troca logado) e todas as sessões (recuperação) passam a ser **apagadas** (`delete_user_tokens_except`) em vez de revogadas. Antes, o refresh do outro aparelho depois de 30 s disparava a detecção de roubo (Spec 06) e derrubava todas as sessões, a que devia ficar aberta incluída. Decisão do usuário.
- Auth 21: colar "482 913" no campo do código dava `48291` (o `maxlength` corta o texto antes do filtro); o campo trata o `paste` e usa o texto inteiro.
- `passwordsMatch` (Auth 20) com tipo de tupla explícito: o `as const` não passava no `vue-tsc`.
- `tests/scripts/test_seed.py` com as variáveis de e-mail de produção (CORE-03).
### Verificado no navegador (local, backend `console`)
- Fluxo completo da recuperação, troca da própria senha, sessão mantida e outras derrubadas, F5, reenvio de 60 s, código errado e esgotado, sem token em storage, URL ou histórico. Ver o resumo da sessão.

## 2026-12-12 — Auth 21 Tela de recuperação de senha (`/recuperar-senha`)
**Módulos afetados:** auth (frontend), infraestrutura (`.env.example`, Storybook)
### Adicionado
- Rota `/recuperar-senha` (`guestOnly`, `recover-password`) com três passos na mesma tela e o estado só em memória (F5 volta ao passo 1): e-mail (`PasswordResetEmailForm`, com o aviso "Funcionário? Peça ao administrador uma nova senha provisória."), código (`PasswordResetCodeForm`: `inputmode="numeric"`, `autocomplete="one-time-code"`, só dígitos, colar com espaço, "Reenviar código" a cada 60 s, "Usar outro e-mail") e senha nova (`PasswordResetPasswordForm`, com medidor de força e prazo de 10 min com aviso 60 s antes). Tela `PasswordResetView` e composable `usePasswordReset` (uma mutação com `gcTime: 0` e `reset()`; token da etapa só no composable).
- `authService.requestPasswordReset`, `verifyPasswordReset` e `confirmPasswordReset` (todas com `skipAuthRefresh`), schemas das respostas e dos formulários, constantes `RESET_*`.
- Aviso de sucesso no login: `noticeTone` (`neutral` ou `success`) no estado do histórico; depois de redefinir, o login abre com o e-mail preenchido e "Senha redefinida. Entre com a nova senha.".
- Testes: schemas (casos 01 a 11), serviço (12 e 13), composable (14 a 32), componentes (33 a 39), login (40 a 42), rota e tela (43 a 46).
### Alterado
- "Esqueci minha senha" no login leva sempre a `/recuperar-senha`.
- `parseRedirect` recusa `/recuperar-senha`.
- `readLoginPrefill` devolve também `noticeTone` (padrão `neutral`): os testes dele ganharam o campo.
- Storybook: rota `recover-password` no `preview.ts`.
### Removido
- `VITE_PASSWORD_HELP_URL` e `PASSWORD_HELP_URL` (`constants.ts`, `env.d.ts`, `.env.example`). Se a variável existir na Vercel, fica sem efeito.
### Decisões
- D1 a D8 aprovadas pelo usuário em 2026-12-12.
- Verificação no navegador (fluxo completo com o backend `console`, sessões que caem, teclado numérico no celular, F5) adiada para o fim da série.

## 2026-12-12 — Auth 20 Tela "Alterar senha" (usuário logado)
**Módulos afetados:** auth (frontend), operational (rota-mãe "Minha conta"), nav (`router.ts`)
### Adicionado
- Página `/minha-conta/senha` ("Alterar senha"), para qualquer papel, no menu do usuário acima de "Meu PIN": `OwnPasswordView`, `OwnPasswordForm` (senha atual, nova com medidor de força, confirmação, campo oculto `username` para o gerenciador de senhas), `useOwnPasswordChange` (`gcTime: 0` e `reset()`: nenhuma senha no cache), `ownPasswordFormSchema` e `authService.changeOwnPassword` (rota com Bearer, sem `skipAuthRefresh`).
- `ACCOUNT_PASSWORD_ROUTE_NAME` (`minha-senha`) e `authAccountRoutes`.
- Erros: `INVALID_PASSWORD` no campo "Senha atual" (só ela apagada), `PASSWORD_REUSED` em "Nova senha" (nova e confirmação apagadas), falha de rede ou servidor em alerta.
- Testes: schema (casos 01 a 08), serviço (09), composable (10 a 16), formulário (17 a 23) e tela, rota e menu (24 a 28).
### Alterado
- A rota-mãe `minha-conta` saiu de `operational/route.ts` e passou ao `router.ts` (`accountRoute`), com redirect para "Alterar senha" (antes, o admin que abrisse `/minha-conta` caía em "Acesso negado"). `operationalAccountRoutes` exporta só a página `meu-pin`.
- `confirmPasswordSchema` e `passwordsMatch` foram para `password.schema.ts`, e o primeiro acesso passou a usá-los (sem mudança de comportamento).
### Decisões
- D1 a D7 aprovadas pelo usuário em 2026-12-12 (inclusive mover a rota-mãe, que altera o `operational/route.ts`).
- Verificação no navegador (sessão que continua, outros aparelhos que caem, entrar com a senha nova, gerenciador de senhas) adiada para o fim da série.

## 2026-12-12 — Auth 19 Recuperar a senha por código (admin)
**Módulos afetados:** auth (backend), core (consumidor do `core/email`)
### Adicionado
- Tabela `password_reset_codes` (`user_id` com `CASCADE`, `code_hash` HMAC-SHA256, `expires_at`, `failed_attempts` de 0 a 5, `verified_at`, `used_at`, `revoked_at`; sem `company_id`) e a migração `1af3ac05cf25`. Model `PasswordResetCode`.
- `POST /api/v1/auth/password-reset/request` (sempre `200 { expires_in: 900 }`; código só para admin ativo, com termos aceitos e empresa ativa; no máximo 3 por hora; e-mail em background), `/verify` (`{ email, code }` → token de etapa `reset_password` de 10 min; `422 RESET_CODE_INVALID` igual para todo motivo; 5 erros invalidam o código) e `/confirm` (`{ challenge_token, new_password }` → `200 { email }`; `401 STEP_TOKEN_INVALID`, `422 PASSWORD_REUSED`). Sem `verify_origin`.
- Ao confirmar: senha trocada, senha provisória pendente limpa, código usado, demais códigos invalidados, todas as sessões revogadas e aviso de senha alterada ao admin.
- `security/reset_codes.py` (`generate_reset_code`, `hash_reset_code`, `reset_codes_match`), `ChallengePurpose.RESET_PASSWORD` com `create_reset_challenge_token` e `decode_reset_challenge_token` (claim `rid`), `password_reset_code_email` (o assunto não traz o código) e as consultas e erros da recuperação.
- Logs `password_reset_requested`, `password_reset_code_failed` (com `attempts`), `password_reset_completed`, `password_reset_rate_limited` e `password_reset_email_failed`; só `user_id`, nunca e-mail nem código.
- Testes: `test_password_reset.py` (casos 01 a 30), `test_reset_codes.py` (31 a 37), casos 38 e 39 no `test_models.py` e caso 40 no `test_own_password_change.py`.
### Alterado
- `change_own_password` (Auth 18) invalida os códigos de recuperação abertos.
### Decisões
- D2 (só elegível quem aceitou os termos) e D3 (tempo de resposta do pedido aceito como está) aprovadas pelo usuário em 2026-12-11.
- Notas de revisão nas Specs 02, 10 e Auth 18.

## 2026-12-12 — Auth 18 Trocar a própria senha (logado)
**Módulos afetados:** auth (backend), core (consumidor do `core/email`)
### Adicionado
- `POST /api/v1/auth/me/password` (Bearer + `verify_origin`, `204`): troca a senha com a senha atual, mantém a sessão do cookie e revoga as outras (sem cookie, todas). Erros `422 INVALID_PASSWORD` (campo `current_password`, também para sessão que já não vale) e `422 PASSWORD_REUSED` (campo `new_password`, "diferente da senha atual").
- `service.change_own_password` (trava o usuário, confere a senha atual com `verify_user_password`, recusa a mesma senha), `repository.revoke_user_tokens_except`, `ChangeOwnPasswordRequest`, `invalid_current_password` e `password_same_as_current`.
- `auth/emails.py`: aviso "Sua senha do RistoApp foi alterada" (horário de Brasília) e `send_auth_email`, que roda em background e registra a falha do provedor sem levantá-la. O aviso vai só para admin, depois do commit.
- Log `password_changed` (só `user_id`) e `password_changed_notice_failed` (`user_id` e motivo).
- `tests/modules/auth/test_own_password_change.py` e `test_auth_emails.py`.
### Decisões
- `public.py` não mudou: nenhum outro módulo usa a rota.

## 2026-12-03 — Guard: papéis de cada rota do caminho (Inventory 34)
**Módulos afetados:** auth (frontend), inventory e movements (rotas)
### Corrigido
- O guard juntava os `roles` de todas as rotas do caminho: com a mãe `estoque` para admin e estoquista, a filha "Categorias" (só admin) abriria ao estoquista. Agora cada rota do caminho que declara `roles` precisa aceitar o papel do usuário (`hasRequiredRoles` em `features/auth/route.ts`), com casos por papel em `route.test.ts`.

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

