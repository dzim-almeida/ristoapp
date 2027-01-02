# Auth — Histórico de alterações

> Entradas anteriores a 2026-12-03: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2027-01-02 — Auth 25: limite de tentativas no login
**Módulos afetados:** auth (backend, migração)
### Adicionado
- `POST /auth/login` responde `423 LOGIN_BLOCKED`, com `locked_until` em `details`: a 10ª senha errada em 15 min bloqueia o e-mail por 1, 5, 15 e 60 min (o último se repete; 24 h sem tentativa volta ao primeiro). Mesmas respostas, consultas e Argon2 para e-mail existente e inexistente; bloqueado, a senha não é conferida. Senha certa ou senha nova (primeiro acesso, troca própria, recuperação, nova senha provisória) zera.
- Tabela `login_throttles` (só HMACs, sem `company_id`), migração `83eba6c1fd4e`. Linhas paradas há mais de 24 h saem a cada senha aceita, até 100 por vez.
- Logs `login_failed` e `login_blocked`, sem e-mail nem senha.
### Corrigido
- O login não segura conexão do banco durante o Argon2, e uma senha trocada durante a conferência não abre sessão.
- Um login em andamento durante uma desativação não abre mais sessão (pendência da Auth 24): o vínculo é lido depois da trava do usuário.
### Decisões
- Hash diferente depois do Argon2 é conferido de novo, sem trava: o rehash feito por outro login do mesmo usuário não vira `401` (Revisão 1 da Auth 25).
### Pendente
- `alembic downgrade` não executado. A tela de bloqueio é a Auth 29; até lá o login mostra a mensagem do servidor.
- Quem sabe o e-mail consegue bloquear a conta por alguns minutos: o aparelho confiável é a Auth 27.

## 2027-01-02 — Auth 24: sessões apagadas e teto de 90 dias
**Módulos afetados:** auth (backend, migração), team (comportamento e testes)
### Adicionado
- `SESSION_ABSOLUTE_DAYS` (padrão 90, de 30 a 365) e `refresh_tokens.session_started_at`, herdado na rotação. A validade do token e a do cookie respeitam o teto; depois dele, `SESSION_INVALID`. Migração `97bfa26ed333`: as sessões existentes contam a partir do `created_at` do token atual, ninguém é desconectado no deploy.
### Corrigido
- Um aparelho antigo, cuja sessão foi encerrada de propósito, não derruba mais as sessões novas: desativar, `revoke_member_sessions`, nova senha provisória, primeiro acesso, reuso detectado e acesso encerrado no `refresh` **apagam** as linhas de `refresh_tokens`. Rotação, login sobre um cookie e logout continuam revogando.
- Um `refresh` ou `login` em andamento no encerramento não deixa mais sessão aberta nem causa deadlock com a ação do admin: a linha do usuário é travada antes da linha do token (`FOR NO KEY UPDATE`).
### Pendente
- Anteriores a esta spec: um `login` em andamento numa desativação ainda abre a sessão (volta a valer na reativação), e um `logout` que cruza um `refresh` não encerra o token novo (Revisão 1 da Auth 24).
- Tokens que uma desativação ou nova senha anteriores ao deploy só revogaram continuam revogados até vencer: se um deles voltar depois de o acesso ser devolvido, ainda é lido como reuso.
- `alembic downgrade` não executado.

## 2027-01-02 — Auth 23: campos `extra` nos logs
**Módulos afetados:** core (vale para todos os módulos)
### Corrigido
- Os campos de `extra={...}` passam a sair na linha do log, em ordem alfabética (`| chave=valor`): `refresh_token_reuse_detected` com usuário, token, aparelho e IP, e `team_member_change_refused` com os ids.
### Decisões
- Valor em JSON, cortado em 300 caracteres: quebra de linha e caractere de controle vindos do cliente não criam linha. Chave sensível (`password`, `token`, `code`, `hash`, `email`..., sozinha ou como sufixo) sai como `"[redacted]"`; a regra continua sendo não passar isso no `extra`.

## 2027-01-02 — Auth 22: marcador de dono no vínculo
**Módulos afetados:** auth (backend, migração)
### Adicionado
- `company_members.is_owner` ([ADR-002](../team/adr/ADR-002-RESTAURANT-OWNER.md)): o banco aceita no máximo um dono por empresa (`uq_company_members_owner`) e só admin ativo (`ck_company_members_owner_is_active_admin`). Migração `39023720fef9`, com backfill: é dono o vínculo criado na mesma transação da empresa, se ainda for admin ativo; sem correspondência única, a empresa fica sem dono ([runbook](../team/RUNBOOK-OWNER.md)).
- `data.company.is_owner` em `register`, `login`, `change-password` e `refresh`, lido do vínculo (não vai no JWT). `MemberInfo.is_owner` no contrato de membros.
### Alterado
- Cadastro e seed criam o dono; `create_member_user` nunca. `start_session` passa a exigir `is_owner`.
### Pendente
- Nenhuma permissão mudou. Até a Team 06, rebaixar ou desativar o dono pelo `team` é recusado só pela constraint, como `500`: não publicar a Auth 22 sem a Team 06.
- `alembic downgrade` não executado (pede autorização).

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

