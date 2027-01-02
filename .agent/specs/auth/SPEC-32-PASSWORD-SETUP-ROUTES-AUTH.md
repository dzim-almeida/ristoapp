# Auth 32 — Rotas de criação de senha por link

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | CORE-06, Auth 31 |
| Bloqueia     | Auth 33, Auth 34 |
| Referência   | [ADR-001](../../docs/auth/adr/ADR-001-EMAIL-LINK-ACCESS.md); [roteiro](./ROTEIRO-EMAIL-LINK-ACCESS.md) |

## 1. Objetivo

As três rotas que pedem, conferem e usam um link; os textos dos e-mails; e a regra "sem e-mail confirmado não há sessão".

## 2. Escopo

**Dentro:** `POST /auth/password-setup/{request,verify,confirm}`; e-mails dos três casos; bloqueio de quem não confirmou no login, no refresh, na etapa de senha provisória e na recuperação por código.

**Fora:** quem cria contas não confirmadas (Auth 33); tela (Auth 34).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/password_setup.py` | criar | Casos de uso das três rotas |
| `backend/src/modules/auth/router.py`, `schema.py`, `errors.py` | alterar | Rotas, schemas e `access_link_invalid` |
| `backend/src/modules/auth/emails.py` | alterar | Três e-mails (§5) |
| `backend/src/modules/auth/service.py` | alterar | `login` e `change_password` recusam quem não confirmou |
| `backend/src/modules/auth/database/repository.py` | alterar | `get_session_context` e `get_password_reset_candidate` exigem `email_verified_at` |
| `backend/src/modules/auth/README.md` | alterar | Arquivo novo |
| `.agent/rules/api-contract.md` | alterar | §1.5: exceção do fragmento |
| `backend/tests/modules/auth/test_password_setup.py` | criar | §9 |
| `backend/tests/modules/auth/test_{login,refresh,password_reset,auth_emails}.py` | alterar | §9 |

## 4. Contrato da API

Prefixo `/api/v1/auth`. Sem autenticação e sem `verify_origin` (a credencial vai no corpo, como no `/change-password`). `no-store` já cobre o prefixo.

| Rota | Corpo | Sucesso | Erros |
|------|-------|---------|-------|
| `POST /password-setup/request` | `{ email }` (`LookupEmail`) | **sempre** `200 { expires_in: 86400 }` | só `VALIDATION_ERROR` |
| `POST /password-setup/verify` | `{ token }` | `200 { email, name, requires_terms }` | `422 ACCESS_LINK_INVALID` |
| `POST /password-setup/confirm` | `{ token, password, accept_terms }` | `200 AuthResponse` e cookie de sessão (não persistente) | `422 ACCESS_LINK_INVALID`, `PASSWORD_REUSED` (`field: password`), `VALIDATION_ERROR` |

- `token`: texto de 1 a 200 caracteres. Formato errado é `ACCESS_LINK_INVALID`, não erro de validação. `password`: tipo `Password`. `accept_terms`: booleano, padrão `false`. `extra="forbid"`.
- `ACCESS_LINK_INVALID`: uma resposta para inexistente, vencido, usado, revogado, conta, vínculo ou empresa inativos. Mensagem: "Este link não vale mais. Peça um novo link para continuar."

## 5. E-mails

Todos com `Button` para `app_url("/definir-senha", fragment=f"token={token}")`. O assunto e o pré-cabeçalho nunca trazem token, nome ou nome do restaurante. Validade em horas calculada do link.

| Finalidade | Assunto | Corpo |
|------------|---------|-------|
| `signup` | Confirme seu e-mail — RistoApp | "Olá." · "Recebemos o cadastro de um restaurante no RistoApp com este e-mail. Para confirmar o e-mail e criar sua senha, use o botão abaixo." · **Criar minha senha** · validade · "Se você não fez este cadastro, ignore este e-mail." |
| `invite` | Crie sua senha de acesso — RistoApp | "Olá, {nome}." · "{restaurante} cadastrou você na equipe do RistoApp. Para entrar, crie sua senha." · **Criar minha senha** · validade · "Se você não trabalha neste restaurante, ignore este e-mail." |
| `reset` | Link para criar uma nova senha — RistoApp | "Olá, {nome}." · "O administrador de {restaurante} enviou um link para você criar uma nova senha." · **Criar nova senha** · validade · "Sua senha atual continua valendo até você criar a nova." |

Validade: "O link vale por {N} horas e só pode ser usado uma vez." O e-mail de `signup` **não** repete nome nem restaurante: o cadastro é público, e o texto digitado por um estranho chegaria à caixa de outra pessoa com a nossa marca.

## 6. Especificação técnica

### 6.1. `request`

1. Busca o usuário **não confirmado**, ativo, com vínculo e empresa ativos. Qualquer outro caso (inexistente, já confirmado, inativo): nada, mesma resposta.
2. Finalidade = a do link mais recente da conta; sem nenhum, `invite`.
3. `issue_access_link` com 24 h, `commit`, e-mail em `BackgroundTasks`. `AccessLinkRateLimitedError` → log `access_link_rate_limited` e mesma resposta.

### 6.2. `verify`

Acha o link pelo hash e confere com a mesma função do `confirm`, sem travar e **sem alterar nada**. `requires_terms = terms_accepted_at is None`.

### 6.3. `confirm`

1. Busca pelo hash, sem trava; inexistente → inválido, **antes do Argon2**.
2. Calcula o hash da senha nova fora de qualquer trava.
3. Trava o usuário, depois o link (`populate_existing`), e **confere tudo de novo**: dono, aberto, dentro da validade, usuário ativo, vínculo e empresa ativos.
4. Exige `accept_terms` se os termos faltam: `422 VALIDATION_ERROR`, `field: accept_terms`.
5. Usuário já confirmado: senha igual à atual → `422 PASSWORD_REUSED`. O link **não** é consumido nos passos 4 e 5.
6. Grava: `password_hash`; `email_verified_at` se nulo; termos se faltam; encerra a senha provisória pendente (`must_change_password = false`, `temporary_password_expires_at = null`); `used_at`.
7. Revoga os outros links e os códigos de recuperação abertos; apaga todas as sessões (`delete_user_tokens_except(..., None)`).
8. `start_session(persistent=False)`, `commit`, log `access_link_used` com `user_id` e `purpose`.

### 6.4. Quem não confirmou

- `login`: depois de conferir a senha, `email_verified_at` nulo → `INVALID_CREDENTIALS`, com o mesmo tempo de uma senha errada.
- `get_session_context`: exige `email_verified_at` não nulo. Cobre o refresh e `verify_user_password`.
- `change_password` (etapa antiga): não confirmado → `STEP_TOKEN_INVALID`.
- `get_password_reset_candidate`: exige confirmado.

## 7. Decisões

- **D0.** Ordem de travas em todo caminho do `auth`: usuário, depois o token (link, código ou sessão), como na Auth 24. `verify` e `request` não fogem dela: o primeiro não trava, o segundo trava só pela `issue_access_link`.
- **D1.** O link não é JWT nem usa token de etapa: a própria linha travada garante o uso único.
- **D2.** Sem aviso "sua senha foi alterada" ao fim: ele iria para a mesma caixa que recebeu o link.
- **D3.** Quem já confirmou não recebe link por `request`: o admin usa o código, e o funcionário pede ao admin (confirmada pelo dono do produto).
- **D4.** O tempo de resposta do `request` difere em poucos ms entre os casos, como no `password-reset/request` (Auth 19). Mantido.

## 8. Ajustes em outras specs

Notas de revisão em Spec 05 e 06 (confirmação exigida), Auth 14 e Auth 19 (candidato confirmado). `api-contract.md` §1.5: "Exceção única: o token de acesso por link vai no **fragmento** (`#token=`) de uma URL do frontend, nunca em path, query ou URL da API."

## 9. Critérios de aceite e casos de teste

- [ ] Dois `confirm` simultâneos com o mesmo link: um `200`, um `ACCESS_LINK_INVALID`, uma sessão.
- [ ] `request` responde igual (status, corpo, cabeçalhos) em todos os casos.
- [ ] Nenhum log da aplicação contém o token (motor `memory`).
- [ ] Suíte completa verde.

`test_password_setup.py`: 1. `request` não confirmado → e-mail com link que funciona. 2. Inexistente, confirmado, usuário, vínculo ou empresa inativos → `200` igual e nenhum e-mail. 3. 60 s e 3 por hora → `200`, sem e-mail. 4. Link novo invalida o anterior. 5. Finalidade do reenvio: `signup`, `invite` e sem histórico. 6. `verify` devolve os dados e não consome (duas vezes, depois `confirm`). 7. `verify` e `confirm` recusam, com corpo idêntico: inexistente, lixo, vencido, usado, revogado, usuário, vínculo e empresa inativos. 8. `confirm` de `signup`: confirma, abre sessão, cookie sem `Max-Age`, login com a senha nova. 9. `invite`: sem aceite → `422` e o link segue valendo; com aceite grava os termos. 10. `reset`: a senha antiga vale até o `confirm`, depois não; todas as sessões somem; a renovação de outro aparelho não dispara `refresh_token_reuse_detected`. 11. `reset` com a senha atual → `PASSWORD_REUSED`, link vale. 12. Senha provisória pendente termina pelo link. 13. Códigos de recuperação abertos caem. 14. Senha curta → `VALIDATION_ERROR`, link vale. 15. **Concorrência real** do uso único, provada sem a trava. 16. `confirm` contra desativação simultânea do membro: nunca sobra sessão. 16b. **Concorrência real**: `confirm` de um `reset` contra a renovação de um aparelho antigo: sem deadlock e sem sessão antiga viva no fim (ordem de travas da Auth 24: usuário antes de qualquer token). 17. `caplog`: nenhum registro com o token. 18. Campo extra recusado.

`test_login.py`: 19. Não confirmado com a senha certa → `INVALID_CREDENTIALS`. `test_refresh.py`: 20. Não confirmado → `SESSION_INVALID`. `test_password_reset.py`: 21. Admin não confirmado não recebe código. `test_auth_emails.py`: 22. Assuntos, textos, `href` com fragmento, escape do restaurante, `signup` sem nome nem restaurante.
