# Spec 06 — Refresh com Rotação (RTR)

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 5                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 05                                             |
| Bloqueia     | Specs 07, 09, 12                                          |
| Referência   | RFC — Seções 3.2 (RTR), 4 (`POST /auth/refresh`), 7 (F5 e concorrência) |

> **Revisão 6 (2027-01-02), apagar e teto ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** muda a §6 e os casos 10 a 15. (1) O reuso detectado **apaga** todas as sessões do usuário (`delete_user_tokens_except`), em vez de revogar. (2) Um token válido com o acesso encerrado é **apagado**. (3) A sessão renovada tem teto de `SESSION_ABSOLUTE_DAYS`: passado ele, `SESSION_INVALID` e o token é apagado. A rotação segue revogando o token trocado, e é isso que a detecção de reuso usa. (4) Muda a §6.2: a linha do usuário é travada antes da linha do token (`users` antes de `refresh_tokens`).

> **Revisão 1 (2026-09-24) — envelope ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** `POST /refresh` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`. Os erros (`SESSION_INVALID`, `REFRESH_RACE`, `ORIGIN_NOT_ALLOWED`) saem em `{"success": false, "error": {...}}`. A chamada direta a `app_error_handler(request, exc)` da §6.8 continua válida (mesmo nome e assinatura em `src/core/errors.py`). Nos testes, ler `body["data"]` e `body["error"]["code"]`.
>
> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** o service **não** recebe `Request` nem `Response` (regra de backend §2). O router lê o cookie (`read_refresh_cookie`) e passa o valor cru; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`) e o router grava (`set_refresh_cookie`) ou apaga (`clear_refresh_cookie`) o cookie. O contrato HTTP não muda; trechos que passam `request`/`response` ao service valem como comportamento, não assinatura.
>
> **Revisão 3 (2026-09-24) — implementação:** consequência da R2: o service recebe o token cru e o `client_ip` (o router lê `X-Forwarded-For` ou o IP da conexão) e devolve `IssuedSession`; o router captura o `AppError`, monta a resposta de erro com `app_error_handler` e apaga o cookie em `SESSION_INVALID`. Os `Cache-Control` manuais da §6.8 não foram escritos: o middleware antecipado na Spec 04 cobre `/api/v1/auth/*`. O caso 16 usa sessões reais (com commit) no banco de testes (a conexão única com rollback não exercita o `FOR UPDATE` entre duas requisições); os registros criados são removidos ao final.
>
> **Revisão 4 (2026-10-01) — acesso encerrado não é corrida nem roubo ([Team 03](../../team/completed/SPEC-03-MEMBER-LIFECYCLE-TEAM.md), decisão do usuário):** com o token apresentado já revogado, o refresh confere antes o contexto da sessão (`get_session_context`). Se usuário, vínculo ou empresa não estão mais ativos, responde `401 SESSION_INVALID` direto, sem `REFRESH_RACE` e sem o tratamento de reuso (a desativação de um membro, Team 03, revoga as sessões dele de propósito).
>
> **Revisão 5 (2026-10-01) — nova senha provisória encerra a sessão ([Team 05](../../team/completed/SPEC-05-FRONT-ADD-MEMBER-TEAM.md), verificação ponta a ponta; decisão do usuário):** depois de `POST /team/members/{id}/temporary-password`, o refresh do funcionário respondia `409 REFRESH_RACE` por 30 s e depois `401` com o alarme `refresh_token_reuse_detected`, falso (o vínculo continuava ativo; a R4 não se aplicava). O `get_session_context` passa a exigir `users.must_change_password = false`: quem espera trocar a senha provisória não tem sessão (o login só dá a etapa de troca, Spec 14). Nos dois caminhos do refresh: token revogado → `401 SESSION_INVALID` sem alarme; token ainda válido → revogado e `401`. Testes em `test_refresh.py`.

## 1. Objetivo

`POST /api/v1/auth/refresh`, usado quando (1) o access token expira (o interceptor do frontend recebe `401` e pede outro) e (2) a página é recarregada (F5: o token some da memória e o frontend restaura a sessão pelo cookie). A cada uso o refresh token atual é revogado e um novo é emitido (*Refresh Token Rotation*). Token já revogado reapresentado encerra todas as sessões do usuário.

## 2. Decisão: `/auth/refresh` devolve o `AuthResponse` completo

A RFC previa só o `access_token`; aqui o refresh devolve o **mesmo `AuthResponse`** do login e do cadastro (`user` e `company`). Motivo: após F5 o frontend perde tudo da memória e sem `user`/`company` não mostraria nome, restaurante nem aplicaria permissões do `role`; a alternativa (`GET /auth/me`) custaria uma requisição a mais em todo F5. Efeito positivo: o `role` é relido do banco a cada refresh (mudança de papel vale no próximo refresh, 15–30 min, sem novo login).

## 3. Escopo

**Dentro:** rotação do refresh token; detecção de reuso com revogação de todas as sessões do usuário; tolerância a refresh simultâneo em várias abas; revalidação de usuário, vínculo e empresa a cada refresh; verificação de `Origin` nas rotas que usam o cookie; remoção do cookie nas respostas de sessão inválida.

**Fora:** logout (Spec 07); interceptor e fila de refresh no frontend (Spec 09); inicialização no F5 (Spec 12); tela de "sessões ativas" (futuro).

## 4. Arquivos afetados

`backend/src/modules/auth/`: `constants.py` (`REFRESH_REUSE_GRACE_SECONDS`), `errors.py` (`session_invalid`, `refresh_race`, `origin_not_allowed`), `dependencies.py` (criar: `verify_origin`), `router.py` (`POST /refresh`), `service.py` (`refresh()`), `database/repository.py` (consultas com lock e revogação em massa).

## 5. Contrato da API

### `POST /api/v1/auth/refresh`

**Request:** sem corpo; o refresh token vai no cookie `HttpOnly`. **Response `200`:** `AuthResponse` (formato do login) + `Set-Cookie` com o **novo** refresh token.

| Status | `code` | Quando | Cookie |
|--------|--------|--------|--------|
| `401` | `SESSION_INVALID` | Sem cookie, token desconhecido, expirado, reutilizado, ou usuário/vínculo/empresa desativados | **Removido** |
| `409` | `REFRESH_RACE` | Token rotacionado há poucos segundos por outra aba | **Mantido** |
| `403` | `ORIGIN_NOT_ALLOWED` | `Origin` presente e fora de `CORS_ORIGINS` | Mantido |

Todas as respostas (sucesso e erro) levam `Cache-Control: no-store`. **Frontend:** `200` → atualiza token, usuário e empresa; `401 SESSION_INVALID` → limpa a store e vai para `/login`; `409 REFRESH_RACE` → espera um instante e tenta **uma vez** de novo (Spec 09).

## 6. Especificação técnica

### 6.1. Fluxo do `service.refresh()`

Entrada: `session`, cookie cru (`read_refresh_cookie`), `device_info` (ver R2/R3 para a assinatura final). Passos:
1. Sem cookie → `session_invalid()`.
2. `get_refresh_token_for_update(session, hash_refresh_token(raw))` (lock de linha, §6.2); `None` → `session_invalid()`.
3. **Token revogado:** revogado há ≤ `REFRESH_REUSE_GRACE_SECONDS` → `refresh_race()`; senão `_handle_reuse` + `session_invalid()` (R4: antes disso confere `get_session_context`; contexto inativo → `401` direto, sem race nem reuso).
4. **Expirado** (`expires_at <= now`) → `session_invalid()`.
5. `get_session_context(session, token.user_id, token.company_id)`; `None` → `token.revoked_at = now`, `commit`, `session_invalid()`.
6. **Rotação:** `token.revoked_at = now`; `start_session(..., role=CompanyRole(member.role), persistent=token.is_persistent, device_info=...)` (herda `is_persistent`); `commit`; devolve o `AuthResponse`.

### 6.2. Lock de linha

`select(RefreshToken).where(token_hash == ...).with_for_update()`. Sem o `FOR UPDATE`, duas requisições com o mesmo token leriam "não revogado" juntas e **ambas** emitiriam token novo (duas sessões de uma só: a rotação seria anulada). Com o lock, a segunda espera o commit da primeira e vê o token revogado.

### 6.3. Várias abas abertas (`REFRESH_RACE`)

A fila de refresh do frontend (RFC §7.2) resolve **dentro de uma aba**; o cookie é compartilhado entre abas, e com duas abertas os access tokens expiram juntos e ambas pedem refresh com o mesmo cookie. Sem tratamento, a segunda seria confundida com reuso e **todas as sessões do usuário cairiam** (frequente na cozinha, com o painel em mais de uma aba).

**Janela de tolerância:** `REFRESH_REUSE_GRACE_SECONDS = 30` (`constants.py`).

| Token revogado há... | Interpretação | Resposta |
|----------------------|---------------|----------|
| Até 30 s | Outra aba acabou de rotacionar | `409 REFRESH_RACE`, cookie **mantido** |
| Mais de 30 s | Reuso suspeito (possível roubo) | Revoga tudo, `401 SESSION_INVALID`, cookie removido |

- A aba A grava o cookie novo; a aba B recebe `409`, espera e tenta de novo já com o cookie novo.
- O cookie **não** é removido no `409`: ele provavelmente já é o novo (da aba A); removê-lo derrubaria a sessão recém-renovada.
- A janela não abre brecha: dentro de 30 s o token revogado só gera `409`, nunca token novo; depois, o reuso é detectado.

### 6.4. Reuso detectado

`_handle_reuse`: `revoke_all_user_tokens(session, user_id)` + `commit` **antes** de lançar o erro (senão a exceção desfaz a revogação) + `logger.warning("refresh_token_reuse_detected", extra={user_id, token_id, device_info, client_ip})` (`client_ip` = `X-Forwarded-For` ou IP da conexão). `revoke_all_user_tokens`: `UPDATE refresh_tokens SET revoked_at = now(), updated_at = now() WHERE user_id = :id AND revoked_at IS NULL`.
- Encerra **todas** as sessões do usuário (todos os dispositivos e empresas): leitura da RFC para "invalidar toda a árvore"; sem rastreio de "família" por sessão, mais drástico, porém simples e seguro.
- `updated_at` é explícito: o `onupdate` do `TimestampMixin` não age em `UPDATE` em massa (Spec 02, D7).
- O log registra o evento, **nunca o token**; é o único sinal de roubo e deve ser fácil de achar nos logs do Render.

### 6.5. Revalidação da sessão

`get_session_context(session, user_id, company_id) -> tuple[User, CompanyMember, Company] | None`: join `User` → `CompanyMember` → `Company`, onde `User.id == user_id`, `Company.id == company_id`, `User.is_active`, `CompanyMember.is_active` e `Company.is_active` verdadeiros (e, desde a R5, `users.must_change_password = false`). A sessão continua na **mesma empresa** do token (`refresh_tokens.company_id`), não na "primeira" do login (a futura troca de empresa não volta ao início).

| Mudança feita pelo admin | Efeito no próximo refresh |
|--------------------------|---------------------------|
| Troca o `role` | Novo `role` no token e na resposta |
| Desativa o vínculo | `401`; o funcionário vai ao login e vê `NO_ACTIVE_COMPANY` |
| Desativa a empresa | `401` para todos os usuários da empresa |
| Desativa a conta | `401`; o login mostra `ACCOUNT_DISABLED` |

O refresh responde sempre `401 SESSION_INVALID` nesses casos, sem detalhar o motivo (a mensagem específica aparece no login).

### 6.6. Duração da sessão

O token novo recebe prazo **completo** a partir do refresh (sessão deslizante): `is_persistent = true` → agora + 30 dias (quem usa ao menos 1×/30 dias não refaz login); `false` → agora + 7 dias (cookie continua de sessão). **Alternativa não adotada:** manter o `expires_at` original (novo login a cada 7/30 dias mesmo para quem usa todo dia) atrapalharia a cozinha; se a política mudar, passar o `expires_at` do token atual ao `start_session`.

### 6.7. Verificação de `Origin` — `src/modules/auth/dependencies.py`

`/refresh` e `/logout` dependem só do cookie e ficam expostos a requisições de outros sites (CSRF), sobretudo com `SameSite=None` (Spec 01, opção A); o CORS impede **ler** a resposta, não a requisição chegar e rotacionar o token. `verify_origin(request)`: se o header `origin` existe e não está em `get_settings().cors_origins_list` → `origin_not_allowed()`.
- Navegadores atuais sempre enviam `Origin` em `POST`; sem `Origin` (curl, testes, Swagger local, que não carregam cookie de outro site) é aceito.
- Aplicado em `/refresh` e `/logout` (Spec 07); login e cadastro não precisam (não autenticam pelo cookie).

### 6.8. Router

`POST /refresh` com `response_model=AuthResponse` e `dependencies=[Depends(verify_origin)]`; define `Cache-Control: no-store`; em `AppError`, **monta a resposta de erro ele mesmo** com `app_error_handler(request, exc)` (o handler cria resposta nova; o cookie apagado no `response` injetado se perderia), define `Cache-Control: no-store` e, se `exc.code == "SESSION_INVALID"`, `clear_refresh_cookie(error_response)`.

### 6.9. Erros — `src/modules/auth/errors.py`

`session_invalid()` → `401 SESSION_INVALID` "Sua sessão expirou. Faça login novamente."; `refresh_race()` → `409 REFRESH_RACE` "A sessão foi renovada em outra aba. Tente novamente."; `origin_not_allowed()` → `403 ORIGIN_NOT_ALLOWED` "Origem da requisição não permitida.".

## 7. Critérios de aceite

- [x] Refresh com cookie válido retorna `200`, `AuthResponse` completo e `Set-Cookie` com um token **diferente** do enviado.
- [x] Depois do refresh, o token antigo tem `revoked_at` preenchido e o novo existe no banco.
- [x] O token novo herda `is_persistent` e `company_id` do antigo.
- [x] Com `is_persistent = true`, o cookie novo tem `Max-Age`; com `false`, continua sem `Max-Age`.
- [x] O `role` retornado é o atual do banco, mesmo que tenha mudado depois do login.
- [x] Sem cookie, com token desconhecido ou expirado: `401 SESSION_INVALID` e cookie removido.
- [x] Token revogado há até 30 segundos: `409 REFRESH_RACE`, cookie mantido, nenhuma sessão revogada.
- [x] Token revogado há mais de 30 segundos: todas as sessões do usuário revogadas, `401 SESSION_INVALID`, cookie removido e evento registrado no log.
- [x] Usuário, vínculo ou empresa desativados: token revogado, `401 SESSION_INVALID`, cookie removido.
- [x] Duas requisições simultâneas com o mesmo token resultam em um `200` e um `409`, nunca em dois `200`.
- [x] `Origin` fora da lista: `403 ORIGIN_NOT_ALLOWED`, nada alterado no banco.
- [x] Todas as respostas têm `Cache-Control: no-store`.
- [x] Nenhum log contém o refresh token em texto ou o hash dele.

## 8. Casos de teste

Arquivo: `tests/modules/auth/test_refresh.py`. Mesmo setup das Specs 04 e 05. Para simular o tempo, gravar `revoked_at` e `expires_at` diretamente no banco com valores no passado.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Cookie válido | `200`, `AuthResponse`, novo `Set-Cookie` |
| 02 | Conferir banco após o caso 01 | Token antigo revogado, novo token com mesmo `company_id` |
| 03 | Token original com `is_persistent = true` | Novo token `is_persistent = true`, cookie com `Max-Age` |
| 04 | Token original com `is_persistent = false` | Novo token `is_persistent = false`, cookie sem `Max-Age` |
| 05 | `role` alterado no banco após o login | Resposta e JWT com o novo `role` |
| 06 | Sem cookie | `401 SESSION_INVALID`, cookie removido |
| 07 | Cookie com valor aleatório | `401 SESSION_INVALID`, cookie removido |
| 08 | Token com `expires_at` no passado | `401 SESSION_INVALID` |
| 09 | Token revogado há 5 segundos | `409 REFRESH_RACE`, sem `Set-Cookie`, outras sessões intactas |
| 10 | Token revogado há 5 minutos | `401`, todas as sessões do usuário revogadas |
| 11 | Caso 10 — conferir log | Evento `refresh_token_reuse_detected` com `user_id`, sem o token |
| 12 | Caso 10 — sessões de outro usuário | Intactas |
| 13 | Usuário desativado | `401`, token revogado |
| 14 | Vínculo desativado | `401`, token revogado |
| 15 | Empresa desativada | `401`, token revogado |
| 16 | Duas requisições simultâneas com o mesmo cookie | Uma `200`, outra `409` |
| 17 | Refresh em sequência: token A → B → C | Cada refresh funciona com o cookie devolvido pelo anterior |
| 18 | Reapresentar A depois de 1 minuto (após A → B → C) | `401`, B e C também revogados |
| 19 | `Origin: https://site-malicioso.com` | `403 ORIGIN_NOT_ALLOWED`, token não rotacionado |
| 20 | `Origin` igual a uma das `CORS_ORIGINS` | `200` |
| 21 | Sem header `Origin` | `200` |
| 22 | Qualquer resposta | `Cache-Control: no-store` |