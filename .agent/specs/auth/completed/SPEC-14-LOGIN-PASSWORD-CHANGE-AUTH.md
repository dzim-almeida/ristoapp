# Spec 14 — Troca de senha no login

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Specs 01 a 08, Spec 13 |
| Bloqueia     | Spec 15, Team 02 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 5, 16, 17, 19; Spec 05 (login) |

> **Revisão 2 (2027-01-02), sessões apagadas ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** o passo 6 da troca **apaga** as sessões antigas (`delete_user_tokens_except(..., None)`), em vez de revogar (caso 38).

> **Revisão 1 (2026-10-01) — implementação:** (1) a nota da §8 entrou na Spec 05 como **Revisão 4** (a R3 ficou com a mudança de testes da Spec 13); (2) o router ganhou o auxiliar `_login_session_response`, usado pelo `/login` e pelo `/change-password`, ao lado do `_session_response` do cadastro (que continua sem `next_step`, §5); (3) no caso 27, o teste recua em 1 minuto a emissão da primeira senha, porque o `tpi` tem resolução de segundos e o teste emite as duas senhas no mesmo segundo.

## 1. Objetivo

Impedir que funcionário com senha provisória receba sessão normal antes de trocá-la. O login ganha **uma etapa**: (1) `POST /auth/login` confere a senha; se `must_change_password = true`, **não** abre sessão: devolve `next_step = "change_password"` e um **token de etapa**; (2) `POST /auth/change-password` recebe o token de etapa, a nova senha e o aceite dos termos, grava a senha, encerra a pendência e **só então** abre a sessão, com cookie. Quem não tem pendência entra como hoje, com `next_step = "session"`.

## 2. Escopo

**Dentro:** novo formato da resposta do login (`next_step`), compatível com o frontend atual para quem não tem pendência; token de etapa (criação, validação, validade, uso único na prática); `POST /auth/change-password` com aceite dos termos; recusa da senha provisória vencida (`TEMPORARY_PASSWORD_EXPIRED`); novos códigos de erro.

**Fora:** tela de troca, store e schema do frontend (Spec 15); troca voluntária de senha de usuário logado ("alterar minha senha": outra rota, com a senha atual); seleção de empresa (ADR-001 §5; o `purpose` do token deixa espaço); rate limiting (Spec 03 §9).

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `backend/src/modules/auth/constants.py` | alterar (`CHALLENGE_TOKEN_TTL_MINUTES`, `LoginStep`) |
| `backend/src/modules/auth/security/tokens.py` | alterar (`create/decode_challenge_token`, §6.1) |
| `backend/src/modules/auth/schema.py` | alterar (`LoginSessionResponse`, `LoginChallengeResponse`, `ChangePasswordRequest`, §5) |
| `backend/src/modules/auth/service.py` | alterar (`login()` com a etapa; `change_password()`, §6.2, §6.3) |
| `backend/src/modules/auth/router.py` | alterar (`response_model` do `/login`; `POST /change-password`, §6.4) |
| `backend/src/modules/auth/errors.py` | alterar (novos códigos, §6.5) |
| `backend/src/modules/auth/database/repository.py` | alterar (`get_user_for_update`, §6.3) |
| `backend/tests/modules/auth/test_login.py` | alterar (leitura de `data.next_step` nos casos existentes) |
| `backend/tests/modules/auth/test_challenge_token.py`, `test_change_password.py` | criar |
| `specs/auth/completed/SPEC-05-LOGIN-AUTH.md` | alterar (nota de revisão, §8) |
| `specs/auth/README.md` | alterar (§5 endpoints e §6 códigos de erro) |
| `docs/auth/README.md` | alterar (exemplo do `/auth/login` e nova rota) |

## 4. Contrato da API

### 4.1. `POST /api/v1/auth/login`

**Request:** sem mudança (Spec 05 §4).

**`200` sem pendência** (`next_step = "session"`): `{ success: true, data: { next_step: "session", access_token, token_type: "bearer", user: {id, name, email}, company: {id, trade_name, role} } }` (o `AuthResponse` de hoje com um campo a mais) e o mesmo `Set-Cookie`.

**`200` com troca pendente** (`next_step = "change_password"`), **sem** `Set-Cookie` e sem access token: `{ success: true, data: { next_step: "change_password", challenge_token, expires_in: 600 } }`. `challenge_token`: token de etapa (§6.1), só serve ao `/auth/change-password`; `expires_in`: segundos até vencer (`CHALLENGE_TOKEN_TTL_MINUTES × 60`).

**Erros:** os da Spec 05 §4, mais `403 TEMPORARY_PASSWORD_EXPIRED` (senha provisória correta, mas vencida): "Sua senha provisória expirou. Peça uma nova ao administrador do restaurante."

- **Envelope de sucesso** (decisão 19, opção a): a etapa pendente não é erro; o fluxo segue no caminho de sucesso do frontend, sem `toApiError`.
- **Resposta de sessão "plana"** (`AuthResponse` com `next_step` ao lado, não num campo `session`): o schema zod atual do frontend (Spec 09 §7.1) descarta campos desconhecidos, então o login sem pendência **continua funcionando sem mexer no frontend** até a Spec 15. Uma resposta `change_password` antes da Spec 15 cairia em `INVALID_RESPONSE` no frontend, mas não acontece na prática (nenhum pendente existe antes da Team 02).

### 4.2. `POST /api/v1/auth/change-password`

| Campo | Tipo | Regra |
|-------|------|-------|
| `challenge_token` | `str` | Obrigatório, até 2.048 caracteres |
| `new_password` | `Password` (Spec 03 §8.3) | Política da Spec 03 §5.1 (8 a 128, não só espaços) |
| `accept_terms` | `Literal[True]` | Igual ao cadastro (Spec 04 §4) |

**Sem header `Authorization`:** o token de etapa vai no corpo, não como Bearer, para nunca ser confundido com access token (nem pelo backend nem pelo interceptor). **`200`:** o mesmo da sessão do login (`next_step = "session"` + `AuthResponse`), com `Set-Cookie`: terminar a etapa é igual a um login sem pendência para o frontend.

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `401` | `STEP_TOKEN_INVALID` | Token de etapa ausente, malformado, vencido, de outro propósito, ou que não corresponde mais ao estado do usuário (§6.3) | "Sua etapa de acesso expirou. Entre novamente." |
| `403` | `TEMPORARY_PASSWORD_EXPIRED` | A senha provisória venceu entre o login e a troca | Igual ao login |
| `403` | `ACCOUNT_DISABLED` | Conta desativada no meio da etapa | Igual à Spec 05 |
| `403` | `NO_ACTIVE_COMPANY` | Vínculo ou empresa desativados no meio da etapa | Igual à Spec 05 |
| `422` | `PASSWORD_REUSED` | Nova senha igual à provisória | "A nova senha precisa ser diferente da senha provisória." (`field = "new_password"`) |
| `422` | `VALIDATION_ERROR` | Corpo inválido, senha fora da política, termos não aceitos | CORE-01 §4.4 |

## 5. Schemas — `schema.py`

- `LoginSessionResponse(AuthResponse)`: `next_step: Literal["session"] = "session"`.
- `LoginChallengeResponse(BaseModel)`: `next_step: Literal["change_password"] = "change_password"`, `challenge_token: str`, `expires_in: int`.
- `LoginResponse = Annotated[LoginSessionResponse | LoginChallengeResponse, Field(discriminator="next_step")]`.
- `ChangePasswordRequest` (`extra="forbid"`): `challenge_token: str` (`min_length=1`, `max_length=2048`), `new_password: Password`, `accept_terms: Literal[True]`.
- O `AuthResponse` da Spec 04 **não muda**: o cadastro continua sem `next_step`. `LoginStep` (`"session"`, `"change_password"`) fica em `constants.py` (service e testes não repetem as strings).

## 6. Especificação técnica

### 6.1. Token de etapa — `security/tokens.py`

`CHALLENGE_TOKEN_TYPE = "challenge"`; `CHALLENGE_REQUIRED_CLAIMS = ["sub","type","purpose","rm","tpi","iat","exp"]`; `ChallengePurpose(StrEnum)`: `CHANGE_PASSWORD = "change_password"`; `ChallengeClaims` (congelado): `user_id`, `purpose`, `remember_me`, `temporary_password_issued_at: datetime`; `create_challenge_token(*, user_id, purpose, remember_me, temporary_password_issued_at) -> str`; `decode_challenge_token(token, *, purpose) -> ChallengeClaims`.

| Claim | Conteúdo | Motivo |
|-------|----------|--------|
| `sub` | `user_id` | Quem está na etapa |
| `type` | `"challenge"` | O `decode_access_token` exige `"access"` (Spec 03 §6): token de etapa **nunca** passa pelo `SecurityContext`; o `decode_challenge_token` exige `"challenge"`: access token não serve aqui |
| `purpose` | `"change_password"` | Token de etapa só serve à rota do seu propósito |
| `rm` | `remember_me` do login | A sessão aberta no fim respeita "Lembrar de mim" (decisão 5) |
| `tpi` | `temporary_password_issued_at` (epoch em segundos) | Amarra o token à senha provisória **atual**: se o admin gerar outra, os tokens antigos morrem (§6.3) |
| `iat`, `exp` | Agora e agora + `CHALLENGE_TOKEN_TTL_MINUTES` | Validade de **10 minutos** |

Mesma `SECRET_KEY`, mesmo algoritmo e `leeway` do access token; `algorithms=[...]` sempre explícito. **Sem `cid` nem `role`** (empresa e cargo vêm do banco no fim da etapa). **Uso único na prática, sem tabela de tokens:** após a troca `must_change_password` vira `false` e o mesmo token é recusado (§6.3); sem `jti`. **Sem dado pessoal no token** (nem nome nem e-mail).

### 6.2. `service.login()` — o que muda

Os passos 1 a 3 da Spec 05 §6.1 continuam (usuário inexistente, senha errada, conta desativada, sem empresa ativa). Entre a checagem da empresa e a manutenção de sessões entra o passo **3b**: se `user.must_change_password`: `temporary_password_expires_at <= now(UTC)` → `temporary_password_expired()`; `new_hash` → `user.password_hash = new_hash`; `commit`; devolve `LoginChallengeResponse(challenge_token=create_challenge_token(user_id, purpose=CHANGE_PASSWORD, remember_me=data.remember_me, temporary_password_issued_at=user.temporary_password_issued_at), expires_in=CHALLENGE_TOKEN_TTL_MINUTES * 60)`.

| Regra | Motivo |
|-------|--------|
| A etapa vem **depois** de senha, conta e empresa | Igual à Spec 05: só quem sabe a senha descobre o estado da conta; e não adianta trocar a senha de quem não teria acesso a restaurante nenhum |
| Vencida → `403` **depois** de a senha conferir | Decisão 16; senha errada continua `401 INVALID_CREDENTIALS`, vencida ou não |
| **Sem** revogar o cookie anterior e **sem** criar refresh token | Nenhuma sessão nasce nesse caminho; a sessão de outra pessoa no navegador continua até alguém sair ou entrar de verdade |
| O service devolve um DTO e o router decide o cookie | Regra de backend §2 (R2 das Specs 04–07): `IssuedSession` no caminho de sessão, `LoginChallengeResponse` no da etapa; o router só grava cookie no primeiro |

### 6.3. `service.change_password()`

`change_password(session, data: ChangePasswordRequest, device_info) -> IssuedSession`:
1. **Token primeiro** (sem banco com token inválido): `decode_challenge_token(..., purpose=CHANGE_PASSWORD)`; `TokenError` → `step_token_invalid()` (`from None`).
2. **Hash antes de qualquer lock** (Argon2 lento): `hash_password(data.new_password)`.
3. **Trava o usuário** (`repository.get_user_for_update`) e confere que a etapa ainda faz sentido: usuário inexistente, `must_change_password = false`, `temporary_password_issued_at` nulo ou diferente de `claims.temporary_password_issued_at` (comparação em segundos) → `step_token_invalid()`; `not is_active` → `account_disabled()`; `temporary_password_expires_at <= now` → `temporary_password_expired()`; `get_first_active_membership` vazio → `no_active_company()`.
4. **Nova senha diferente da provisória:** `verify_password(new_password, user.password_hash)` confere → `password_reused()`.
5. **Persiste:** `password_hash = new_hash`; `must_change_password = False`; `temporary_password_expires_at = None`; `terms_accepted_at = now`; `terms_version = TERMS_VERSION`.
6. **Sessões antigas fora, nova dentro:** `revoke_all_user_tokens`; `start_session(user, company, role=CompanyRole(member.role), persistent=claims.remember_me, device_info)`; `commit`; devolve o `IssuedSession`.

| Ponto | Regra |
|-------|-------|
| `get_user_for_update` | `SELECT ... FROM users WHERE id = :id FOR UPDATE`; fecha a corrida com a exclusão de pendente (Spec 13 `delete_pending_member`) e com nova senha gerada pelo admin ao mesmo tempo |
| Token "fora do estado" | Usuário excluído, troca já feita ou senha provisória regenerada depois do login: tudo `401 STEP_TOKEN_INVALID`, sem detalhar o motivo (o frontend manda ao login, onde a mensagem certa aparece) |
| `tpi` em segundos | O JWT guarda epoch inteiro; o banco guarda microssegundos |
| Senha igual à provisória | `422 PASSWORD_REUSED`; usa o hash atual, custa um Argon2 a mais só neste caminho |
| `temporary_password_issued_at`/`issued_by` | **Não** são apagados (histórico da última emissão, Spec 13 §4.1); a `ck_users_temporary_password_expiry` exige `expires_at` nulo quando a pendência acaba |
| Termos | `terms_accepted_at = now` e `terms_version = TERMS_VERSION` (decisão 17); a `ck_users_terms_consistency` exige os dois juntos |
| Revogar sessões | Exigido pelo plano (§20 de `docs/team/archive/PLANO-ORIGINAL.md`): um pendente não deveria ter sessões, mas o admin pode ter gerado senha nova para alguém logado (a Spec 13 já revoga); revogar de novo é barato e fecha qualquer sobra |
| `start_session` sem `response` | Assinatura atual (R2 das Specs 04–07): o service devolve `IssuedSession` e o router grava o cookie |
| Rehash | Não se aplica (o hash novo já usa os parâmetros atuais) |
| Log | Evento `password_changed_first_access` com `user_id`, nunca senha nem token |

**Sem `verify_origin`:** ele protege rotas que dependem **só do cookie** (Spec 06 §6.7); aqui a credencial é o token de etapa no corpo, que outro site não lê nem adivinha.

### 6.4. Router

`POST /login` (`response_model=SuccessResponse[LoginResponse]`): `service.login(db, read_refresh_cookie(request), data, get_device_info(request))`; `IssuedSession` → `_session_response(result, LoginSessionResponse(**result.auth.model_dump()))` (R1: `_login_session_response`), senão `JSONResponse(SuccessResponse(data=result).model_dump(mode="json"))`. `POST /change-password` (`response_model=SuccessResponse[LoginSessionResponse]`): `service.change_password(db, data, get_device_info(request))` → `_session_response(...)`. Referência de comportamento; a assinatura exata segue o `_session_response` existente. As duas rotas estão sob `/api/v1/auth/*`, cobertas pelo middleware `Cache-Control: no-store`.

### 6.5. Erros — `errors.py`

| Fábrica | Status | `code` | `field` |
|---------|--------|--------|---------|
| `temporary_password_expired()` | `403` | `TEMPORARY_PASSWORD_EXPIRED` | `null` |
| `step_token_invalid()` | `401` | `STEP_TOKEN_INVALID` | `null` |
| `password_reused()` | `422` | `PASSWORD_REUSED` | `new_password` |

Mensagens na §4. O nome provisório "token de etapa inválido" do acordo (§4.3) fica fechado como `STEP_TOKEN_INVALID`.

### 6.6. Atenção com o interceptor do frontend (para a Spec 15)

`401 STEP_TOKEN_INVALID` **não** é access token expirado. Como com `/auth/login` (Spec 05 §6.6), o interceptor do Axios (Spec 09) não pode tentar refresh quando o `401` vier de `/auth/change-password`; a Spec 15 acrescenta essa rota à lista.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Resposta de sessão "plana" com `next_step` | Mantém o frontend atual funcionando até a Spec 15 (§4.1) |
| D2 | Token de etapa no corpo, não no header `Authorization` | Nunca é tratado como access token, nem pelo backend nem pelo interceptor |
| D3 | Validade de 10 minutos | Teto do acordo (5–10 min); dá tempo de pensar numa senha e ler os termos num tablet |
| D4 | Uso único pelo estado do usuário (`must_change_password` + `tpi`), sem `jti` | Sem tabela nova; regerar a senha mata tokens antigos |
| D5 | Senha nova diferente da provisória | Evita "trocar" pela mesma senha que o admin conhece |
| D6 | O fim da etapa devolve a mesma resposta de sessão do login | O frontend trata os dois finais com o mesmo código |
| D7 | Nenhuma sessão nasce no caminho da etapa | Decisão 5: enquanto houver pendência, não existe sessão normal |

## 8. Ajustes em outras specs e docs

- **Spec 05** ganha a nota: "> **Revisão 3 (data) — etapa de troca de senha ([Spec 14](./SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md)):** o `200` do login passa a trazer `next_step`. Com `session`, o corpo é o `AuthResponse` mais `next_step`; com `change_password`, vem o token de etapa e nenhum cookie. Nova ordem das checagens em 14 §6.2." (entrou como R4, ver R1).
- **`specs/auth/README.md`:** §5 com o novo `200` do `/login` e a linha do `/change-password`; §6 com `TEMPORARY_PASSWORD_EXPIRED`, `STEP_TOKEN_INVALID` e `PASSWORD_REUSED`; §7 com `CHALLENGE_TOKEN_TTL_MINUTES`.
- **`docs/auth/README.md`:** exemplo do `/login` com `next_step` e seção do `/change-password` (README do time; a aprovação desta spec vale como aprovação).

## 9. Critérios de aceite

- [x] Login de usuário sem pendência responde `200` com `next_step = "session"`, o mesmo `AuthResponse` de antes e o mesmo cookie.
- [x] O frontend atual (sem a Spec 15) continua entrando normalmente com um usuário sem pendência.
- [x] Login de pendente com a senha certa responde `200` com `next_step = "change_password"`, `challenge_token` e `expires_in = 600`, **sem** `Set-Cookie` e sem nenhum refresh token novo no banco.
- [x] Login de pendente com a senha errada responde `401 INVALID_CREDENTIALS`, com o mesmo tempo de resposta dos outros `401`.
- [x] Senha provisória vencida e correta responde `403 TEMPORARY_PASSWORD_EXPIRED`; vencida e errada responde `401`.
- [x] O token de etapa é recusado como Bearer em qualquer rota protegida (`401 ACCESS_TOKEN_INVALID`).
- [x] Um access token é recusado no `/change-password` (`401 STEP_TOKEN_INVALID`).
- [x] `/change-password` válido grava o hash novo, zera a pendência e a validade, grava os termos, revoga sessões antigas e abre a sessão com o "Lembrar de mim" do login.
- [x] O mesmo token de etapa usado duas vezes: a segunda vez responde `401 STEP_TOKEN_INVALID`.
- [x] Token de etapa emitido antes de o admin gerar outra senha responde `401 STEP_TOKEN_INVALID`.
- [x] Nova senha igual à provisória responde `422 PASSWORD_REUSED` e nada muda no banco.
- [x] Conta, vínculo ou empresa desativados durante a etapa geram `403` com o código certo, e nada muda.
- [x] Respostas das duas rotas têm `Cache-Control: no-store`.
- [x] Nenhum log contém senha, token de etapa ou access token.
- [x] Os casos de teste da Spec 05 continuam passando, lendo `data.next_step` onde for preciso.

## 10. Casos de teste

Mesmo setup das specs anteriores. Usuários pendentes criados com o `create_member_user` da Spec 13.

### `tests/modules/auth/test_challenge_token.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | Criar e decodificar um token de etapa | Claims iguais às de entrada |
| 02 | Token de etapa vencido (relógio + 11 min) | `TokenError` |
| 03 | Token de etapa com `purpose` diferente | `TokenError` |
| 04 | Access token no `decode_challenge_token` | `TokenError` |
| 05 | Token de etapa no `decode_access_token` | `TokenError` |
| 06 | Token de etapa sem `tpi` | `TokenError` |
| 07 | Token assinado com outra chave | `TokenError` |
| 08 | Conferir o payload | Sem `cid`, `role`, `name` nem e-mail |

### `tests/modules/auth/test_login.py` (acréscimos)

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 09 | Usuário sem pendência | `200`, `data.next_step = "session"`, `AuthResponse` completo, cookie |
| 10 | Pendente com a senha certa | `200`, `next_step = "change_password"`, `challenge_token`, `expires_in = 600` |
| 11 | Conferir banco e headers em 10 | Nenhum refresh token novo, sem `Set-Cookie` |
| 12 | Pendente com cookie de outra sessão no navegador | A sessão do cookie **não** é revogada |
| 13 | Pendente com a senha errada | `401 INVALID_CREDENTIALS` |
| 14 | Pendente com senha vencida e correta | `403 TEMPORARY_PASSWORD_EXPIRED` |
| 15 | Pendente com senha vencida e errada | `401 INVALID_CREDENTIALS` |
| 16 | Pendente com vínculo desativado | `403 NO_ACTIVE_COMPANY` (antes da etapa) |
| 17 | Pendente com conta desativada | `403 ACCOUNT_DISABLED` |
| 18 | `remember_me = true` em 10 | Claim `rm = true` no token de etapa |
| 19 | Token de etapa como Bearer numa rota com `CurrentContext` | `401 ACCESS_TOKEN_INVALID` |

### `tests/modules/auth/test_change_password.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 20 | Fluxo completo: login pendente → `/change-password` | `200`, `next_step = "session"`, `AuthResponse`, cookie |
| 21 | Conferir banco depois de 20 | Hash novo confere com a senha nova; `must_change_password = false`; `temporary_password_expires_at` nulo; `issued_at`/`issued_by` mantidos; `terms_accepted_at` preenchido; `terms_version = TERMS_VERSION` |
| 22 | Login com a senha nova depois de 20 | `200`, `next_step = "session"` |
| 23 | Login com a senha provisória depois de 20 | `401 INVALID_CREDENTIALS` |
| 24 | `rm = true` no token de etapa | Cookie persistente e refresh token com `is_persistent = true` |
| 25 | `rm = false` | Cookie de sessão |
| 26 | Mesmo token de etapa usado duas vezes | Segunda resposta `401 STEP_TOKEN_INVALID` |
| 27 | Token emitido, admin gera nova senha (Spec 13), token antigo usado | `401 STEP_TOKEN_INVALID` |
| 28 | Usuário excluído pelo admin entre o login e a troca | `401 STEP_TOKEN_INVALID` |
| 29 | Token de etapa vencido | `401 STEP_TOKEN_INVALID` |
| 30 | Access token no lugar do token de etapa | `401 STEP_TOKEN_INVALID` |
| 31 | Senha provisória vence entre o login e a troca | `403 TEMPORARY_PASSWORD_EXPIRED`, nada muda |
| 32 | Vínculo desativado entre o login e a troca | `403 NO_ACTIVE_COMPANY`, nada muda |
| 33 | Conta desativada entre o login e a troca | `403 ACCOUNT_DISABLED`, nada muda |
| 34 | Nova senha igual à provisória | `422 PASSWORD_REUSED`, `field = "new_password"`, nada muda |
| 35 | Nova senha com 7 caracteres | `422 VALIDATION_ERROR` |
| 36 | `accept_terms = false` ou ausente | `422 VALIDATION_ERROR` |
| 37 | Campo extra no corpo | `422 VALIDATION_ERROR` |
| 38 | Usuário com sessão antiga (ex.: admin gerou nova senha para quem estava logado) | Tokens antigos revogados depois de 20 |
| 39 | Troca e exclusão do pendente simultâneas (interleaving forçado) | Uma das duas vence; nunca usuário excluído com sessão aberta |
| 40 | Conferir headers de 10 e 20 | `Cache-Control: no-store` |
| 41 | Logs capturados durante 10 e 20 | Sem senha, sem token de etapa, sem access token |
