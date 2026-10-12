# Spec 14 — Troca de senha no login

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Specs 01 a 08, Spec 13 |
| Bloqueia     | Spec 15, Team 02 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 5, 16, 17, 19; Spec 05 (login) |

> **Revisão 1 (2026-10-01) — implementação:** (1) a nota da §8 entrou na Spec 05 como **Revisão 4**, porque a Revisão 3 ficou com a mudança de testes da Spec 13; (2) o router ganhou o auxiliar `_login_session_response`, usado pelo `/login` e pelo `/change-password`, ao lado do `_session_response` do cadastro (que continua sem `next_step`, §5); (3) no caso 27, o teste recua em 1 minuto a emissão da primeira senha, porque o `tpi` tem resolução de segundos e o teste emite as duas senhas no mesmo segundo.

---

## 1. Objetivo

Impedir que um funcionário com senha provisória receba uma sessão normal antes de trocá-la. O login passa a ter **uma etapa**:

1. `POST /auth/login` confere a senha. Se o usuário ainda tem `must_change_password = true`, **não** abre sessão: devolve `next_step = "change_password"` e um **token de etapa**.
2. `POST /auth/change-password` recebe o token de etapa, a nova senha e o aceite dos termos. Grava a senha, encerra a pendência e **só então** abre a sessão, com cookie.

Quem não tem pendência continua entrando como hoje, com `next_step = "session"`.

## 2. Escopo

**Dentro do escopo**
- Novo formato da resposta do login (`next_step`), compatível com o frontend atual para quem não tem pendência.
- Token de etapa: criação, validação, validade e uso único na prática.
- `POST /auth/change-password` com aceite dos termos.
- Recusa da senha provisória vencida (`TEMPORARY_PASSWORD_EXPIRED`).
- Novos códigos de erro.

**Fora do escopo**
- Tela de troca de senha, store e schema do frontend (Spec 15).
- Troca de senha voluntária de um usuário já logado ("alterar minha senha"). Ela é outra rota, com a senha atual, e não faz parte deste fluxo.
- Seleção de empresa (ADR-001 §5). O token de etapa já tem `purpose`, que deixa espaço para ela.
- Rate limiting (Spec 03 §9).

---

## 3. Arquivos afetados

```
backend/src/modules/auth/
├── constants.py              # ALTERAR — CHALLENGE_TOKEN_TTL_MINUTES, LoginStep
├── security/
│   └── tokens.py             # ALTERAR — create/decode_challenge_token (§6.1)
├── schema.py                 # ALTERAR — LoginSessionResponse, LoginChallengeResponse, ChangePasswordRequest (§5)
├── service.py                # ALTERAR — login() com a etapa; change_password() (§6.2, §6.3)
├── router.py                 # ALTERAR — response_model do /login; POST /change-password (§6.4)
├── errors.py                 # ALTERAR — novos códigos (§6.5)
└── database/
    └── repository.py         # ALTERAR — get_user_for_update (§6.3)
backend/tests/modules/auth/
├── test_login.py             # ALTERAR — leitura de data.next_step nos casos existentes
├── test_challenge_token.py   # CRIAR
└── test_change_password.py   # CRIAR
specs/auth/completed/SPEC-05-LOGIN-AUTH.md   # ALTERAR — nota de revisão (§8)
specs/auth/README.md                         # ALTERAR — §5 endpoints e §6 códigos de erro
docs/auth/README.md                          # ALTERAR — exemplo do /auth/login e nova rota
```

---

## 4. Contrato da API

### 4.1. `POST /api/v1/auth/login`

**Request:** sem mudança (Spec 05 §4).

**Response `200` — sem pendência** (`next_step = "session"`). O corpo é o mesmo `AuthResponse` de hoje **com um campo a mais**, e o `Set-Cookie` continua igual:

```json
{
  "success": true,
  "data": {
    "next_step": "session",
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": { "id": "…", "name": "Carlos Almeida", "email": "carlos@trattoria.com.br" },
    "company": { "id": "…", "trade_name": "Trattoria", "role": "admin" }
  }
}
```

**Response `200` — troca de senha pendente** (`next_step = "change_password"`). **Sem** `Set-Cookie` e sem access token:

```json
{
  "success": true,
  "data": {
    "next_step": "change_password",
    "challenge_token": "eyJhbGciOi...",
    "expires_in": 600
  }
}
```

| Campo | Significado |
|-------|-------------|
| `challenge_token` | Token de etapa (§6.1). Só serve para o `/auth/change-password` |
| `expires_in` | Segundos até o token de etapa vencer (`CHALLENGE_TOKEN_TTL_MINUTES × 60`) |

**Erros:** os da Spec 05 §4, mais:

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `403` | `TEMPORARY_PASSWORD_EXPIRED` | Senha provisória correta, mas vencida | "Sua senha provisória expirou. Peça uma nova ao administrador do restaurante." |

**Por que o envelope de sucesso** (decisão 19, opção a): a etapa pendente não é um erro. O fluxo continua no caminho de sucesso do frontend, sem passar pelo `toApiError`.

**Por que a resposta de sessão é "plana"** (o `AuthResponse` com `next_step` ao lado, e não dentro de um campo `session`): o schema zod atual do frontend (Spec 09 §7.1) descarta campos desconhecidos, então o login de quem não tem pendência **continua funcionando sem mexer no frontend** até a Spec 15. Uma resposta `change_password` antes da Spec 15 cairia em `INVALID_RESPONSE` no frontend, mas isso não acontece na prática: nenhum usuário pendente existe antes da Team 02.

### 4.2. `POST /api/v1/auth/change-password`

**Request**

```json
{
  "challenge_token": "eyJhbGciOi...",
  "new_password": "minha-senha-nova",
  "accept_terms": true
}
```

| Campo | Tipo | Regra |
|-------|------|-------|
| `challenge_token` | `str` | Obrigatório, até 2.048 caracteres |
| `new_password` | `Password` (Spec 03 §8.3) | Política de senha da Spec 03 §5.1 (8 a 128, não só espaços) |
| `accept_terms` | `Literal[True]` | Igual ao cadastro (Spec 04 §4) |

**Sem header `Authorization`.** O token de etapa vai no corpo, e não como Bearer, para nunca ser confundido com um access token, nem pelo backend nem pelo interceptor do frontend.

**Response `200`:** o mesmo da sessão do login (`next_step = "session"` + `AuthResponse`), com `Set-Cookie`. Para o frontend, terminar a etapa é igual a um login sem pendência.

**Erros**

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `401` | `STEP_TOKEN_INVALID` | Token de etapa ausente, malformado, vencido, de outro propósito, ou que não corresponde mais ao estado do usuário (§6.3) | "Sua etapa de acesso expirou. Entre novamente." |
| `403` | `TEMPORARY_PASSWORD_EXPIRED` | A senha provisória venceu entre o login e a troca | Igual ao login |
| `403` | `ACCOUNT_DISABLED` | A conta foi desativada no meio da etapa | Igual à Spec 05 |
| `403` | `NO_ACTIVE_COMPANY` | O vínculo ou a empresa foram desativados no meio da etapa | Igual à Spec 05 |
| `422` | `PASSWORD_REUSED` | A nova senha é igual à provisória | "A nova senha precisa ser diferente da senha provisória." (`field = "new_password"`) |
| `422` | `VALIDATION_ERROR` | Corpo inválido, senha fora da política, termos não aceitos | CORE-01 §4.4 |

---

## 5. Schemas — `schema.py`

```python
class LoginSessionResponse(AuthResponse):
    next_step: Literal["session"] = "session"


class LoginChallengeResponse(BaseModel):
    next_step: Literal["change_password"] = "change_password"
    challenge_token: str
    expires_in: int


LoginResponse = Annotated[
    LoginSessionResponse | LoginChallengeResponse,
    Field(discriminator="next_step"),
]


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: Annotated[str, StringConstraints(min_length=1, max_length=2048)]
    new_password: Password
    accept_terms: Literal[True]
```

- O `AuthResponse` da Spec 04 **não muda**: o cadastro continua devolvendo o `AuthResponse` sem `next_step`.
- `LoginStep` (`"session"`, `"change_password"`) fica em `constants.py`, para o service e os testes não repetirem as strings.

---

## 6. Especificação técnica

### 6.1. Token de etapa — `security/tokens.py`

```python
CHALLENGE_TOKEN_TYPE = "challenge"
CHALLENGE_REQUIRED_CLAIMS = ["sub", "type", "purpose", "rm", "tpi", "iat", "exp"]


class ChallengePurpose(StrEnum):
    CHANGE_PASSWORD = "change_password"


@dataclass(frozen=True, slots=True)
class ChallengeClaims:
    user_id: uuid.UUID
    purpose: ChallengePurpose
    remember_me: bool
    temporary_password_issued_at: datetime


def create_challenge_token(
    *, user_id: uuid.UUID, purpose: ChallengePurpose, remember_me: bool,
    temporary_password_issued_at: datetime,
) -> str: ...


def decode_challenge_token(token: str, *, purpose: ChallengePurpose) -> ChallengeClaims: ...
```

| Claim | Conteúdo | Motivo |
|-------|----------|--------|
| `sub` | `user_id` | Quem está na etapa |
| `type` | `"challenge"` | O `decode_access_token` exige `type = "access"` (Spec 03 §6), então um token de etapa **nunca** passa pelo `SecurityContext`. E o `decode_challenge_token` exige `"challenge"`, então um access token não serve aqui |
| `purpose` | `"change_password"` | Um token de etapa só serve para a rota do seu propósito |
| `rm` | `remember_me` do login | A sessão aberta no fim da etapa respeita o "Lembrar de mim" (decisão 5) |
| `tpi` | `temporary_password_issued_at` (epoch em segundos) | Amarra o token à senha provisória **atual**. Se o admin gerar outra senha, os tokens antigos morrem (§6.3) |
| `iat`, `exp` | Agora e agora + `CHALLENGE_TOKEN_TTL_MINUTES` | Validade de **10 minutos** |

- Mesma chave (`SECRET_KEY`), mesmo algoritmo e mesmo `leeway` do access token. `algorithms=[...]` sempre explícito.
- **Sem `cid` nem `role`.** A empresa e o cargo são lidos do banco no fim da etapa, não do token.
- **Uso único na prática, sem tabela de tokens.** Depois da troca, `must_change_password` vira `false`, e o mesmo token passa a ser recusado (§6.3). Não é preciso guardar `jti`.
- **Sem dado pessoal no token** (nem nome nem e-mail), pela mesma regra do access token.

### 6.2. `service.login()` — o que muda

Os passos 1 a 3 da Spec 05 §6.1 continuam iguais (usuário inexistente, senha errada, conta desativada, sem empresa ativa). Entre a checagem da empresa e a manutenção de sessões entra:

```python
    # 3b. Temporary password pending: no session, only the step token.
    if user.must_change_password:
        if user.temporary_password_expires_at <= datetime.now(UTC):
            raise temporary_password_expired()
        if new_hash:
            user.password_hash = new_hash
        await session.commit()
        return LoginChallengeResponse(
            challenge_token=create_challenge_token(
                user_id=user.id,
                purpose=ChallengePurpose.CHANGE_PASSWORD,
                remember_me=data.remember_me,
                temporary_password_issued_at=user.temporary_password_issued_at,
            ),
            expires_in=CHALLENGE_TOKEN_TTL_MINUTES * 60,
        )
```

| Regra | Motivo |
|-------|--------|
| A etapa vem **depois** de senha, conta e empresa | Igual à Spec 05: só quem sabe a senha descobre o estado da conta. E não adianta trocar a senha de quem não teria acesso a nenhum restaurante |
| Vencida → `403` **depois** de a senha conferir | Decisão 16. Senha errada continua `401 INVALID_CREDENTIALS`, vencida ou não |
| **Sem** revogar o cookie anterior e **sem** criar refresh token | Nenhuma sessão nasce nesse caminho. Se o navegador tinha a sessão de outra pessoa, ela continua até alguém sair ou entrar de verdade |
| O service devolve um DTO e o router decide o cookie | Regra de backend §2 (Revisão 2 das Specs 04–07): o service devolve `IssuedSession` no caminho de sessão e `LoginChallengeResponse` no caminho da etapa; o router só grava o cookie no primeiro |

### 6.3. `service.change_password()`

```python
async def change_password(
    session: AsyncSession, data: ChangePasswordRequest, device_info: str | None,
) -> IssuedSession:
    # 1. Token first: no database access with an invalid token.
    try:
        claims = decode_challenge_token(data.challenge_token, purpose=ChallengePurpose.CHANGE_PASSWORD)
    except TokenError:
        raise step_token_invalid() from None

    # 2. Hash before any lock (Argon2 is slow).
    new_hash = await hash_password(data.new_password)

    # 3. Lock the user and check the step still makes sense.
    user = await repository.get_user_for_update(session, claims.user_id)
    if (
        user is None
        or not user.must_change_password
        or user.temporary_password_issued_at is None
        or int(user.temporary_password_issued_at.timestamp())
            != int(claims.temporary_password_issued_at.timestamp())
    ):
        raise step_token_invalid()
    if not user.is_active:
        raise account_disabled()
    if user.temporary_password_expires_at <= datetime.now(UTC):
        raise temporary_password_expired()

    membership = await repository.get_first_active_membership(session, user.id)
    if membership is None:
        raise no_active_company()
    member, company = membership

    # 4. The new password must not be the temporary one.
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_reused()

    # 5. Persist: password, pending flag, terms.
    now = datetime.now(UTC)
    user.password_hash = new_hash
    user.must_change_password = False
    user.temporary_password_expires_at = None
    user.terms_accepted_at = now
    user.terms_version = TERMS_VERSION

    # 6. Old sessions out, new session in.
    await repository.revoke_all_user_tokens(session, user.id)
    result = await start_session(
        session, user=user, company=company, role=CompanyRole(member.role),
        persistent=claims.remember_me, device_info=device_info,
    )
    await session.commit()
    return result
```

| Ponto | Regra |
|-------|-------|
| `get_user_for_update` | `SELECT ... FROM users WHERE id = :id FOR UPDATE`. Fecha a corrida com a exclusão de pendente (Spec 13, `delete_pending_member`) e com uma nova senha gerada pelo admin ao mesmo tempo |
| Token "fora do estado" | Usuário excluído, troca já feita ou senha provisória regenerada depois do login: tudo vira `401 STEP_TOKEN_INVALID`, sem detalhar o motivo. O frontend manda para o login, onde a mensagem certa aparece |
| `tpi` comparado em segundos | O JWT guarda epoch inteiro; o banco guarda microssegundos |
| Senha igual à provisória | `422 PASSWORD_REUSED`. A verificação usa o hash atual, então custa um Argon2 a mais só neste caminho |
| `temporary_password_issued_at`/`issued_by` | **Não** são apagados: ficam como histórico da última emissão (Spec 13 §4.1). A `ck_users_temporary_password_expiry` exige `expires_at` nulo quando a pendência acaba |
| Termos | `terms_accepted_at = now` e `terms_version = TERMS_VERSION` (decisão 17). A `ck_users_terms_consistency` exige os dois juntos |
| Revogar sessões | Exigido pelo plano (§20 do `docs/team/archive/PLANO-ORIGINAL.md`). Um pendente não deveria ter sessões, mas um admin pode ter gerado nova senha para alguém que estava logado (Spec 13 já revoga nesse caso). Revogar de novo aqui é barato e fecha qualquer sobra |
| `start_session` sem `response` | Assinatura atual da Revisão 2 das Specs 04–07: o service devolve `IssuedSession` e o router grava o cookie |
| Rehash | Não se aplica: o hash novo já usa os parâmetros atuais |
| Log | Evento `password_changed_first_access` com `user_id`, nunca senha nem token |

**Por que a rota não verifica `Origin`:** o `verify_origin` protege rotas que dependem **só do cookie** (Spec 06 §6.7). Aqui a credencial é o token de etapa no corpo, que outro site não tem como ler nem adivinhar.

### 6.4. Router

```python
@router.post("/login", response_model=SuccessResponse[LoginResponse])
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    result = await service.login(db, read_refresh_cookie(request), data, get_device_info(request))
    if isinstance(result, IssuedSession):
        return _session_response(result, LoginSessionResponse(**result.auth.model_dump()))
    return JSONResponse(SuccessResponse(data=result).model_dump(mode="json"))


@router.post("/change-password", response_model=SuccessResponse[LoginSessionResponse])
async def change_password(
    data: ChangePasswordRequest, request: Request, db: AsyncSession = Depends(get_db),
) -> Response:
    result = await service.change_password(db, data, get_device_info(request))
    return _session_response(result, LoginSessionResponse(**result.auth.model_dump()))
```

O trecho é referência de comportamento; a assinatura exata segue o `_session_response` que já existe (Revisão 2 das Specs 04–07). As duas rotas ficam sob `/api/v1/auth/*`, então o middleware de `Cache-Control: no-store` já as cobre.

### 6.5. Erros — `errors.py`

| Fábrica | Status | `code` | `field` |
|---------|--------|--------|---------|
| `temporary_password_expired()` | `403` | `TEMPORARY_PASSWORD_EXPIRED` | `null` |
| `step_token_invalid()` | `401` | `STEP_TOKEN_INVALID` | `null` |
| `password_reused()` | `422` | `PASSWORD_REUSED` | `new_password` |

Mensagens na §4. O nome provisório "token de etapa inválido" do acordo (§4.3) fica fechado como `STEP_TOKEN_INVALID`.

### 6.6. Atenção com o interceptor do frontend (para a Spec 15)

`401 STEP_TOKEN_INVALID` **não** é token de acesso expirado. Como já acontece com `/auth/login` (Spec 05 §6.6), o interceptor do Axios (Spec 09) não pode tentar o refresh quando o `401` vier de `/auth/change-password`. A Spec 15 acrescenta essa rota à lista.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Resposta de sessão "plana" com `next_step` | Mantém o frontend atual funcionando até a Spec 15 (§4.1) |
| D2 | Token de etapa no corpo, não no header `Authorization` | Nunca é tratado como access token, nem pelo backend nem pelo interceptor |
| D3 | Validade de 10 minutos | Teto do acordo (5–10 min). Dá tempo de pensar numa senha e ler os termos num tablet |
| D4 | Uso único pelo estado do usuário (`must_change_password` + `tpi`), sem `jti` | Sem tabela nova; regerar a senha mata tokens antigos |
| D5 | Senha nova diferente da provisória | Sem isso, o funcionário poderia "trocar" pela mesma senha que o admin conhece |
| D6 | O fim da etapa devolve a mesma resposta de sessão do login | O frontend trata os dois finais com o mesmo código |
| D7 | Nenhuma sessão nasce no caminho da etapa | Decisão 5: enquanto houver pendência, não existe sessão normal |

---

## 8. Ajustes em outras specs e docs

- **Spec 05** ganha a nota: "> **Revisão 3 (data) — etapa de troca de senha ([Spec 14](../SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md)):** o `200` do login passa a trazer `next_step`. Com `session`, o corpo é o `AuthResponse` mais `next_step`; com `change_password`, vem o token de etapa e nenhum cookie. Nova ordem das checagens em 14 §6.2."
- **`specs/auth/README.md`**: §5 com o novo `200` do `/login` e a linha do `/change-password`; §6 com `TEMPORARY_PASSWORD_EXPIRED`, `STEP_TOKEN_INVALID` e `PASSWORD_REUSED`; §7 com `CHALLENGE_TOKEN_TTL_MINUTES`.
- **`docs/auth/README.md`**: exemplo do `/login` com `next_step` e a seção do `/change-password`. O README é do time; a aprovação desta spec vale como aprovação dessa mudança.

---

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
