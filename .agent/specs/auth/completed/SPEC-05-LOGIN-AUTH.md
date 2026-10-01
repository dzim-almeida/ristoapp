# Spec 05 — Login

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 04                                             |
| Bloqueia     | Specs 06, 10                                              |
| Referência   | RFC — Seção 4 (`POST /auth/login`); design "Login Administrativo (Light)" |

> **Revisão 1 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** o `POST /login` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`, com o `AuthResponse` em `data`. Os erros (`INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`, `NO_ACTIVE_COMPANY`) saem no envelope `{"success": false, "error": {...}}`, e o `422` com `code = VALIDATION_ERROR`. Nos testes, ler `body["data"]` e `body["error"]["code"]`.

> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** para cumprir a regra de backend §2, o service **não** recebe `Request` nem `Response`. O router lê o cookie (`read_refresh_cookie`) e passa o valor cru ao service; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`), e o router grava o cookie (`set_refresh_cookie`) ou o apaga (`clear_refresh_cookie`). O contrato HTTP não muda. Os trechos de código desta spec que passam `request`/`response` ao service valem como referência de comportamento, não de assinatura.

> **Revisão 3 (2026-10-01) — um vínculo por usuário ([Spec 13](./SPEC-13-MEMBERS-CONTRACT-AUTH.md), [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)):** com `uq_company_members_user_id`, um usuário não tem mais dois vínculos. A regra do §6.2 (vínculo ativo mais antigo, de empresa ativa) continua no código, porque é o ponto que o multiempresa vai reaproveitar (ADR-001 §4.3). Os casos 13 e 14 continuam: removem a constraint dentro da transação do próprio teste, que é desfeita no fim (fixture `multi_company`). Decisão do usuário.

> **Revisão 4 (2026-10-01) — etapa de troca de senha ([Spec 14](./SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md)):** o `200` do login passa a trazer `next_step`. Com `session`, o corpo é o `AuthResponse` mais `next_step`; com `change_password`, vem o token de etapa e nenhum cookie. Nova ordem das checagens em 14 §6.2.

---

## 1. Objetivo

Criar o endpoint `POST /api/v1/auth/login`. Ele valida e-mail e senha, escolhe a empresa ativa do usuário (regra do MVP: a primeira) e abre a sessão com o `start_session` da Spec 04, respeitando a opção "Lembrar de mim neste dispositivo".

## 2. Escopo

**Dentro do escopo**
- Schema de entrada do login.
- Seleção da empresa ativa.
- Verificação de senha com proteção contra enumeração de e-mails.
- Rehash transparente da senha.
- Revogação do refresh token anterior do mesmo navegador.
- Limpeza dos refresh tokens expirados do usuário.
- Novos códigos de erro.

**Fora do escopo**
- Tela de seleção de empresa para quem tem mais de uma (futuro; ver seção 6.2).
- Recuperação de senha (pós-MVP). O link "Esqueci minha senha" da tela é tratado na Spec 10.
- Rate limiting (Spec 03, seção 9).
- Bloqueio de conta após várias tentativas erradas (futuro, junto com o rate limiting).

---

## 3. Arquivos afetados

```
backend/src/modules/auth/
├── errors.py                    # ALTERAR — invalid_credentials, account_disabled, no_active_company
├── schema.py                    # ALTERAR — LoginRequest
├── router.py                    # ALTERAR — POST /login, get_device_info()
├── service.py                   # ALTERAR — login()
└── database/
    └── repository.py            # ALTERAR — consultas do login
```

---

## 4. Contrato da API

### `POST /api/v1/auth/login`

**Request**

```json
{
  "email": "operador@ristoapp.com",
  "password": "SenhaSegura123!",
  "remember_me": true
}
```

| Campo         | Tipo | Obrigatório | Campo na tela |
|---------------|------|-------------|---------------|
| `email`       | `str` (normalizado) | Sim | E-mail |
| `password`    | `str` (1 a 128 caracteres) | Sim | Senha |
| `remember_me` | `bool` | Não (padrão `false`) | "Lembrar de mim neste dispositivo" |

**Response `200 OK`**

Mesmo corpo `AuthResponse` da Spec 04, mais o header `Set-Cookie` com o refresh token:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "name": "Carlos Almeida",
    "email": "operador@ristoapp.com"
  },
  "company": {
    "id": "7d9b6264-b522-4ef8-a28a-8141443f8c85",
    "trade_name": "RistoApp Matriz",
    "role": "admin"
  }
}
```

**Erros**

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `401` | `INVALID_CREDENTIALS` | E-mail não cadastrado **ou** senha errada | "E-mail ou senha incorretos." |
| `403` | `ACCOUNT_DISABLED` | Senha correta, mas `users.is_active = false` | "Sua conta está desativada. Fale com o suporte." |
| `403` | `NO_ACTIVE_COMPANY` | Senha correta, mas sem vínculo ativo com empresa ativa | "Seu acesso não está vinculado a nenhum restaurante ativo. Fale com o administrador do restaurante." |
| `422` | — | Corpo inválido (campo faltando, campo extra, senha acima de 128 caracteres) | Formato padrão do FastAPI |

---

## 5. Schema — `src/modules/auth/schema.py`

```python
class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=255)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    remember_me: bool = False
```

**Por que o login não usa os tipos `NormalizedEmail` e `Password` da Spec 03:**
- **E-mail:** se o formato estiver errado, o login simplesmente não encontra o usuário e responde `401`. Validar o formato só geraria um `422` a mais, sem ganho.
- **Senha:** a política de senha (mínimo de 8) vale para **criar** senhas. No login, a senha só é comparada. Aplicar a política aqui revelaria as regras de senha a quem está tentando adivinhar e quebraria o login de contas criadas antes de uma eventual mudança de política.
- O limite de 128 caracteres continua, porque protege o servidor de verificar senhas gigantes com o Argon2.

---

## 6. Especificação técnica

### 6.1. Fluxo do `service.login()`

```python
async def login(
    session: AsyncSession,
    request: Request,
    response: Response,
    data: LoginRequest,
    device_info: str | None,
) -> AuthResponse:
    user = await repository.get_user_by_email(session, data.email)

    # 1. Usuário inexistente: gasta o mesmo tempo de uma verificação real.
    if user is None:
        await verify_dummy_password(data.password)
        raise invalid_credentials()

    # 2. Senha errada: mesma resposta do passo 1.
    ok, new_hash = await verify_password(data.password, user.password_hash)
    if not ok:
        raise invalid_credentials()

    # 3. Só depois da senha correta, revela o estado da conta.
    if not user.is_active:
        raise account_disabled()

    membership = await repository.get_first_active_membership(session, user.id)
    if membership is None:
        raise no_active_company()
    member, company = membership

    # 4. Rehash transparente, se os parâmetros do Argon2 mudaram.
    if new_hash:
        user.password_hash = new_hash

    # 5. Manutenção de sessões.
    previous = read_refresh_cookie(request)
    if previous:
        await repository.revoke_refresh_token_by_hash(session, hash_refresh_token(previous))
    await repository.delete_expired_refresh_tokens(session, user.id)

    # 6. Nova sessão.
    result = await start_session(
        session, response,
        user=user, company=company, role=CompanyRole(member.role),
        persistent=data.remember_me, device_info=device_info,
    )
    await session.commit()
    return result
```

**Por que a ordem dos passos importa:**

| Situação | Resposta | Motivo |
|----------|----------|--------|
| E-mail não existe | `401 INVALID_CREDENTIALS` | Igual à senha errada, com o mesmo tempo de resposta |
| Senha errada | `401 INVALID_CREDENTIALS` | Igual ao e-mail inexistente |
| Senha certa, conta desativada | `403 ACCOUNT_DISABLED` | Seguro revelar, porque só quem sabe a senha chega aqui |
| Senha certa, sem empresa ativa | `403 NO_ACTIVE_COMPANY` | Idem |

Se a checagem de `is_active` viesse antes da senha, um atacante descobriria quais e-mails pertencem a contas desativadas sem precisar da senha.

### 6.2. Seleção da empresa (regra do MVP)

`get_first_active_membership` devolve o vínculo e a empresa que atendem **todas** as condições:

- `company_members.user_id` = usuário do login;
- `company_members.is_active = true`;
- `companies.is_active = true`.

Ordenado por `company_members.joined_at` crescente e, em caso de empate, por `company_members.id`. O desempate garante que o mesmo usuário sempre caia na mesma empresa.

```python
async def get_first_active_membership(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[CompanyMember, Company] | None:
    stmt = (
        select(CompanyMember, Company)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            CompanyMember.user_id == user_id,
            CompanyMember.is_active.is_(True),
            Company.is_active.is_(True),
        )
        .order_by(CompanyMember.joined_at, CompanyMember.id)
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None
```

**Quando existir a seleção de empresa**, o login vai devolver a lista de empresas disponíveis quando houver mais de uma, e um novo endpoint vai trocar a empresa ativa da sessão. O contrato atual continua válido para quem tem uma só empresa.

### 6.3. Manutenção de sessões

**Revogar o token anterior do mesmo navegador.** Se o navegador já tem um cookie de refresh (ex.: o usuário fez login de novo sem ter saído), o token antigo é revogado. O cookie novo substitui o antigo no navegador, e sem essa revogação o token antigo continuaria válido no banco, sem ninguém para usá-lo, até expirar.

**Apagar os tokens expirados do usuário.** Cada login gera um registro novo em `refresh_tokens`. Sem limpeza, a tabela cresce indefinidamente.

```python
async def delete_expired_refresh_tokens(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.expires_at < func.now(),
        )
    )
```

- Apaga só os **expirados**, e não os revogados que ainda estão dentro da validade. A Spec 06 precisa dos revogados para detectar reuso de token: se um token revogado reaparece, é sinal de roubo. Se ele tivesse sido apagado, o reuso passaria despercebido.
- É uma limpeza parcial (só o usuário que fez login). Usuários que nunca mais entram deixam tokens para trás. Uma tarefa periódica de limpeza geral continua registrada como tarefa futura (Spec 02).

### 6.4. Router

```python
def get_device_info(request: Request) -> str | None:
    user_agent = request.headers.get("user-agent")
    return user_agent[:USER_AGENT_MAX_LENGTH] if user_agent else None


@router.post("/login", response_model=AuthResponse)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    return await service.login(session, request, response, data, get_device_info(request))
```

O endpoint de cadastro (Spec 04) passa a usar o mesmo `get_device_info`.

### 6.5. Erros — `src/modules/auth/errors.py`

```python
def invalid_credentials() -> AppError:
    return AppError(
        status.HTTP_401_UNAUTHORIZED,
        "INVALID_CREDENTIALS",
        "E-mail ou senha incorretos.",
    )


def account_disabled() -> AppError:
    return AppError(
        status.HTTP_403_FORBIDDEN,
        "ACCOUNT_DISABLED",
        "Sua conta está desativada. Fale com o suporte.",
    )


def no_active_company() -> AppError:
    return AppError(
        status.HTTP_403_FORBIDDEN,
        "NO_ACTIVE_COMPANY",
        "Seu acesso não está vinculado a nenhum restaurante ativo. "
        "Fale com o administrador do restaurante.",
    )
```

`INVALID_CREDENTIALS` tem `field = null` de propósito. Apontar o erro para o campo de e-mail ou de senha revelaria qual dos dois está errado.

### 6.6. Atenção com o interceptor do frontend

O `401` do login significa "credenciais erradas", e não "token expirado". O interceptor do Axios (Spec 09) **não pode** tentar o refresh quando o `401` vier de `/auth/login`, `/auth/register` ou `/auth/refresh`. Senão, uma senha errada dispararia uma tentativa de refresh.

---

## 7. Critérios de aceite

- [x] Login válido retorna `200` com `AuthResponse` e `Set-Cookie`.
- [x] Com `remember_me = true`, o cookie tem `Max-Age` de 30 dias e o token é gravado com `is_persistent = true`.
- [x] Com `remember_me = false` ou ausente, o cookie não tem `Max-Age` e o token é gravado com `is_persistent = false`.
- [x] E-mail com maiúsculas ou espaços nas pontas encontra o usuário normalmente.
- [x] E-mail inexistente e senha errada retornam a mesma resposta (`401 INVALID_CREDENTIALS`, `field = null`).
- [x] Com e-mail inexistente, a verificação de senha falsa é executada.
- [x] Conta desativada retorna `403 ACCOUNT_DISABLED` só quando a senha está correta.
- [x] Usuário sem vínculo ativo, ou só com empresas desativadas, recebe `403 NO_ACTIVE_COMPANY`.
- [x] Usuário com várias empresas entra sempre na empresa ativa de `joined_at` mais antigo.
- [x] O `role` do access token é o do vínculo escolhido.
- [x] Hash com parâmetros antigos é substituído no banco após login bem-sucedido.
- [x] Um cookie de refresh já presente na requisição tem o token correspondente revogado.
- [x] Tokens expirados do usuário são apagados; tokens revogados ainda válidos são mantidos.
- [x] Nenhuma resposta de erro deixa `Set-Cookie`.
- [x] Respostas de sucesso e de erro têm `Cache-Control: no-store` (middleware da Spec 08, seção 6).

## 8. Casos de teste

Arquivo: `tests/modules/auth/test_login.py`. Mesmo setup da Spec 04 (`httpx.AsyncClient` + `ASGITransport` + `anyio`).

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Credenciais corretas | `200`, `AuthResponse`, `Set-Cookie` |
| 02 | `remember_me = true` | Cookie com `Max-Age` ≈ 30 dias, `is_persistent = true` |
| 03 | `remember_me` ausente | Cookie sem `Max-Age`, `is_persistent = false` |
| 04 | E-mail `" OPERADOR@RistoApp.com "` | `200` |
| 05 | Senha errada | `401`, `code = INVALID_CREDENTIALS`, `field = null` |
| 06 | E-mail inexistente | `401`, corpo idêntico ao do caso 05 |
| 07 | E-mail inexistente — conferir chamada | `verify_dummy_password` chamado uma vez (mock) |
| 08 | Conta desativada, senha certa | `403 ACCOUNT_DISABLED` |
| 09 | Conta desativada, senha errada | `401 INVALID_CREDENTIALS` |
| 10 | Vínculo desativado (`company_members.is_active = false`) | `403 NO_ACTIVE_COMPANY` |
| 11 | Vínculo ativo, empresa desativada | `403 NO_ACTIVE_COMPANY` |
| 12 | Usuário sem nenhum vínculo | `403 NO_ACTIVE_COMPANY` |
| 13 | Duas empresas ativas, `joined_at` diferentes | Entra na de `joined_at` mais antigo |
| 14 | Duas empresas, a mais antiga desativada | Entra na outra |
| 15 | Vínculo com `role = stockist` | `company.role = stockist` e `role = stockist` no JWT |
| 16 | Hash antigo (mock de `verify_password` devolvendo novo hash) | `users.password_hash` atualizado |
| 17 | Requisição com cookie de refresh válido de login anterior | Token anterior com `revoked_at` preenchido |
| 18 | Usuário com 1 token expirado e 1 revogado ainda válido | Expirado apagado, revogado mantido |
| 19 | `User-Agent` com 400 caracteres | `device_info` com 255 caracteres |
| 20 | Senha com 129 caracteres | `422` |
| 21 | Campo extra no corpo | `422` |
| 22 | Qualquer erro (`401`, `403`) | Sem header `Set-Cookie` |
| 23 | Qualquer resposta (sucesso ou erro) | `Cache-Control: no-store` |