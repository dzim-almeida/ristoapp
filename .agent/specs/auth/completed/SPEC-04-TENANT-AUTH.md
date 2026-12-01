# Spec 04 — Cadastro de Restaurante

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01, 02 e 03                                         |
| Bloqueia     | Spec 05 (reaproveita a abertura de sessão), Spec 11       |
| Referência   | Design "Cadastro de Restaurante (Light)" — não previsto na RFC |

> **Revisão 1 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** a seção 5 foi **substituída** pela CORE-01. `AppError`, `app_error_handler` e `register_error_handlers` já existem em `src/core/errors.py` (mesma assinatura, com `details` a mais) e já estão registrados no `main.py`: não recriar. Mudanças nesta spec: (1) o erro vira `{"success": false, "error": {"code", "message", "field", "details"}}` no lugar de `{"detail": {...}}`; (2) o `422` sai no mesmo envelope com `code = VALIDATION_ERROR` e erros por campo em `error.details[]`; (3) o `POST /register` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`. O service continua devolvendo `AuthResponse`. Nos critérios de aceite e nos casos de teste, "corpo de `AuthResponse`" passa a significar `body["data"]`, e o código do erro fica em `body["error"]["code"]`.

> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** para cumprir a regra de backend §2, o service **não** recebe `Request` nem `Response`. O router lê o cookie (`read_refresh_cookie`) e passa o valor cru ao service; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`), e o router grava o cookie (`set_refresh_cookie`) ou o apaga (`clear_refresh_cookie`). O contrato HTTP não muda. Os trechos de código desta spec que passam `request`/`response` ao service valem como referência de comportamento, não de assinatura. O middleware `Cache-Control: no-store` da Spec 08 §6 foi antecipado para esta spec (critério e caso 23), com aprovação do usuário. Como o handler de `500` roda fora dos middlewares do app (`ServerErrorMiddleware` do Starlette), o `unhandled_exception_handler` de `src/core/errors.py` passou a enviar `Cache-Control: no-store` em todo `500`. O caso 21 força a falha com uma violação de `CHECK` no vínculo e confere `500 INTERNAL_ERROR`, sem cookie e sem registros. A concorrência real (dois `POST` simultâneos contra o backend no Docker) também foi conferida: um `201` e um `409`.

> **Revisão 3 (2026-12-01):** [Auth 18](./SPEC-18-COMPANY-PROFILE-AUTH.md) muda o corpo do cadastro: `corporate_name` obrigatório, `trade_name` opcional (vazio vira `null`) e `address` opcional. O `company.trade_name` da resposta passa a ser o nome exibido (fantasia ou, sem ela, a razão social).

---

## 1. Objetivo

Criar o endpoint `POST /api/v1/auth/register`, que atende a tela "Comece sua jornada digital". Em uma única transação, ele:

1. cria o usuário responsável;
2. cria a empresa (restaurante);
3. vincula o usuário à empresa com o papel `admin`;
4. registra o aceite dos termos;
5. abre a sessão, devolvendo o access token e gravando o cookie do refresh token.

O usuário sai do cadastro já dentro do sistema, sem passar pela tela de login.

## 2. Escopo

**Dentro do escopo**
- Schemas de entrada e saída do cadastro.
- Resposta de autenticação compartilhada (`AuthResponse`), reaproveitada pelo login na Spec 05.
- Função de abertura de sessão (`start_session`), também reaproveitada pela Spec 05.
- Padrão de erro da API (`AppError`), usado por todas as specs seguintes.
- Tratamento de e-mail e CNPJ duplicados, incluindo cadastros simultâneos.

**Fora do escopo**
- Confirmação de e-mail (pós-MVP).
- Rate limiting (registrado na Spec 03, seção 9).
- Tela de cadastro (Spec 11).
- Cadastro de filiais adicionais e convite de funcionários (futuro).

---

## 3. Arquivos afetados

```
backend/src/
├── main.py                              # ALTERAR — registrar handler de AppError e router de auth
├── core/
│   └── errors.py                        # CRIAR — AppError e handler
└── modules/
    └── auth/
        ├── constants.py                 # CRIAR — versão dos termos
        ├── errors.py                    # CRIAR — códigos de erro de auth
        ├── schema.py                    # ALTERAR — RegisterRequest, AuthResponse
        ├── router.py                    # ALTERAR — POST /register
        ├── service.py                   # ALTERAR — register(), start_session()
        └── database/
            └── repository.py            # ALTERAR — consultas e inserts
```

**Responsabilidade de cada camada:**

| Camada | Faz | Não faz |
|--------|-----|---------|
| `router.py` | Recebe a requisição, lê o `User-Agent`, chama o service, devolve a resposta | Regra de negócio, acesso ao banco |
| `service.py` | Regra de negócio, controle da transação, abertura de sessão | Montar SQL |
| `repository.py` | Consultas e inserts com SQLAlchemy | Commit, regra de negócio |

---

## 4. Contrato da API

### `POST /api/v1/auth/register`

**Request**

```json
{
  "name": "Carlos André Silveira",
  "email": "carlos@seurestaurante.com",
  "phone": "(11) 98765-4321",
  "password": "uma-senha-longa",
  "trade_name": "Bistrô & Trattoria Bella",
  "cnpj": "12.ABC.345/01DE-35",
  "accept_terms": true
}
```

| Campo          | Tipo (Spec 03)      | Obrigatório | Campo na tela |
|----------------|---------------------|-------------|---------------|
| `name`         | `PersonName`        | Sim | Nome completo |
| `email`        | `NormalizedEmail`   | Sim | E-mail de contato |
| `phone`        | `BRPhone`           | Sim | Telefone do responsável |
| `password`     | `Password`          | Sim | Senha de acesso |
| `trade_name`   | `TradeName`         | Sim | Nome fantasia do restaurante |
| `cnpj`         | `CNPJ`              | Sim | Número do CNPJ |
| `accept_terms` | `Literal[True]`     | Sim | Checkbox de Termos de Uso e Política de Privacidade |

- `phone` e `cnpj` aceitam o valor com ou sem máscara. O backend normaliza antes de gravar.
- `cnpj` é obrigatório no cadastro, mesmo sendo opcional no banco (Spec 02). Empresas criadas por outros caminhos no futuro podem não ter CNPJ.
- `accept_terms` precisa ser exatamente `true`. `false` ou ausente geram erro de validação.
- A razão social (`corporate_name`) não é pedida na tela e fica nula.

**Response `201 Created`**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "name": "Carlos André Silveira",
    "email": "carlos@seurestaurante.com"
  },
  "company": {
    "id": "7d9b6264-b522-4ef8-a28a-8141443f8c85",
    "trade_name": "Bistrô & Trattoria Bella",
    "role": "admin"
  }
}
```

Mais o header `Set-Cookie` com o refresh token.

O corpo é **idêntico ao do login** (RFC, seção 4). Assim, o frontend trata as duas respostas com o mesmo código.

**Erros**

| Status | `code` | Quando |
|--------|--------|--------|
| `409` | `EMAIL_ALREADY_REGISTERED` | Já existe usuário com esse e-mail |
| `409` | `CNPJ_ALREADY_REGISTERED` | Já existe empresa com esse CNPJ |
| `422` | — (formato padrão do FastAPI) | Algum campo inválido: CNPJ, telefone, senha curta, termos não aceitos etc. |

---

## 5. Padrão de erro da API — `src/core/errors.py`

Hoje, cada `HTTPException` devolve um texto livre em `detail`. O frontend precisa saber **qual** erro aconteceu para mostrar a mensagem no campo certo (ex.: "e-mail já cadastrado" embaixo do campo de e-mail). Por isso, os erros de negócio passam a ter um código fixo.

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        field: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.headers = headers


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": {"code": exc.code, "message": exc.message, "field": exc.field}},
        headers=exc.headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
```

**Formato da resposta de erro:**

```json
{
  "detail": {
    "code": "EMAIL_ALREADY_REGISTERED",
    "message": "Este e-mail já está cadastrado.",
    "field": "email"
  }
}
```

- `code`: estável, usado pelo frontend na lógica. Nunca muda depois de publicado.
- `message`: texto em português, pronto para exibir. Pode mudar.
- `field`: nome do campo do request relacionado ao erro, ou `null`.

Erros de validação (`422`) continuam no formato padrão do FastAPI, que já informa o campo em `loc` e a mensagem em `msg`. As mensagens dos validadores da Spec 03 já estão em português.

### 5.1. Códigos de auth — `src/modules/auth/errors.py`

```python
from fastapi import status

from src.core.errors import AppError


def email_already_registered() -> AppError:
    return AppError(
        status.HTTP_409_CONFLICT,
        "EMAIL_ALREADY_REGISTERED",
        "Este e-mail já está cadastrado.",
        field="email",
    )


def cnpj_already_registered() -> AppError:
    return AppError(
        status.HTTP_409_CONFLICT,
        "CNPJ_ALREADY_REGISTERED",
        "Este CNPJ já está cadastrado. Se o restaurante é seu, fale com o suporte.",
        field="cnpj",
    )
```

As Specs 05 a 08 acrescentam os seus códigos neste mesmo arquivo.

---

## 6. Especificação técnica

### 6.1. `src/modules/auth/constants.py`

```python
TERMS_VERSION = "2026-09"
USER_AGENT_MAX_LENGTH = 255
```

- `TERMS_VERSION` identifica a versão dos Termos de Uso e da Política de Privacidade vigente. **Sempre que o texto dos termos mudar, esta constante muda junto.** Isso permite, no futuro, descobrir quem aceitou uma versão antiga e pedir novo aceite.
- `USER_AGENT_MAX_LENGTH` casa com o `VARCHAR(255)` de `refresh_tokens.device_info`.

### 6.2. `src/modules/auth/schema.py`

```python
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.core.validators import CNPJ, BRPhone, NormalizedEmail, Password, PersonName, TradeName
from src.modules.auth.database.model import CompanyRole


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: NormalizedEmail
    phone: BRPhone
    password: Password
    trade_name: TradeName
    cnpj: CNPJ
    accept_terms: Literal[True]


class AuthUser(BaseModel):
    id: uuid.UUID
    name: str
    email: str


class AuthCompany(BaseModel):
    id: uuid.UUID
    trade_name: str
    role: CompanyRole


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUser
    company: AuthCompany
```

- `extra="forbid"` rejeita campos desconhecidos. Impede, por exemplo, que alguém envie `"role": "admin"` ou `"is_active": false` esperando que sejam gravados.
- **`AuthResponse` nunca inclui `password_hash`, `phone` ou `cnpj`.** O frontend não precisa desses dados para funcionar.

### 6.3. `src/modules/auth/database/repository.py`

Funções usadas nesta spec (as próximas specs acrescentam outras):

```python
async def email_exists(session: AsyncSession, email: str) -> bool: ...
async def cnpj_exists(session: AsyncSession, cnpj: str) -> bool: ...
async def add_user(session: AsyncSession, user: User) -> User: ...
async def add_company(session: AsyncSession, company: Company) -> Company: ...
async def add_member(session: AsyncSession, member: CompanyMember) -> CompanyMember: ...
async def add_refresh_token(session: AsyncSession, token: RefreshToken) -> RefreshToken: ...
```

As funções `add_*` fazem `session.add()` e `await session.flush()`, para que os ids e os defaults do banco fiquem disponíveis. **Nenhuma faz `commit`**: quem decide é o service.

### 6.4. `src/modules/auth/service.py`

#### `start_session` — abertura de sessão (compartilhada)

```python
async def start_session(
    session: AsyncSession,
    response: Response,
    *,
    user: User,
    company: Company,
    role: CompanyRole,
    persistent: bool,
    device_info: str | None,
) -> AuthResponse:
    raw, token_hash = generate_refresh_token()
    expires_at = refresh_token_expires_at(persistent=persistent)

    await repository.add_refresh_token(
        session,
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            device_info=device_info,
            expires_at=expires_at,
            is_persistent=persistent,
        ),
    )

    set_refresh_cookie(response, raw, persistent=persistent, expires_at=expires_at)

    return AuthResponse(
        access_token=create_access_token(
            user_id=user.id, company_id=company.id, role=role, name=user.name
        ),
        user=AuthUser(id=user.id, name=user.name, email=user.email),
        company=AuthCompany(id=company.id, trade_name=company.trade_name, role=role),
    )
```

Grava o refresh token na sessão do banco, **mas não faz commit**. O commit é feito por quem chamou, junto com o resto da operação.

#### `register` — cadastro

```python
async def register(
    session: AsyncSession,
    response: Response,
    data: RegisterRequest,
    device_info: str | None,
) -> AuthResponse:
    # 1. Hash antes de tocar no banco: o Argon2 é lento e não deve
    #    segurar conexão nem transação aberta.
    password_hash = await hash_password(data.password)

    # 2. Checagem prévia, para devolver o erro certo no caso comum.
    if await repository.email_exists(session, data.email):
        raise email_already_registered()
    if await repository.cnpj_exists(session, data.cnpj):
        raise cnpj_already_registered()

    try:
        user = await repository.add_user(session, User(
            name=data.name,
            email=data.email,
            phone=data.phone,
            password_hash=password_hash,
            terms_accepted_at=datetime.now(UTC),
            terms_version=TERMS_VERSION,
        ))
        company = await repository.add_company(session, Company(
            trade_name=data.trade_name,
            document=data.cnpj,
        ))
        await repository.add_member(session, CompanyMember(
            user_id=user.id,
            company_id=company.id,
            role=CompanyRole.ADMIN.value,
        ))
        result = await start_session(
            session, response,
            user=user, company=company, role=CompanyRole.ADMIN,
            persistent=False, device_info=device_info,
        )
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise _map_integrity_error(exc) from exc

    return result
```

#### Cadastros simultâneos

A checagem do passo 2 não basta sozinha. Se duas pessoas enviarem o mesmo e-mail no mesmo instante, as duas passam pela checagem, e o segundo `INSERT` falha no `UNIQUE` do banco com `IntegrityError`.

Esse erro é convertido na mesma resposta `409`, identificando qual constraint falhou pelo nome. É aqui que a convenção de nomes da Spec 02 compensa:

```python
def _map_integrity_error(exc: IntegrityError) -> AppError:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    match constraint:
        case "uq_users_email":
            return email_already_registered()
        case "uq_companies_document":
            return cnpj_already_registered()
    raise exc
```

`exc.orig.diag.constraint_name` é o nome da constraint que o psycopg3 recebe do Postgres. Qualquer outra violação é relançada, vira erro `500` e aparece nos logs, porque indica um bug, não um dado duplicado.

#### Regras

- **Tudo ou nada.** Usuário, empresa, vínculo e refresh token são gravados na mesma transação. Se qualquer passo falhar, nada fica no banco e o cookie não chega ao navegador (a resposta de erro substitui a resposta onde o cookie foi gravado).
- **Sessão sem "Lembrar de mim" (`persistent=False`).** A tela de cadastro não tem essa opção, então vale o comportamento mais seguro: cookie de sessão, válido por até 7 dias.
- **O `created_by` não se aplica aqui.** Não há usuário logado no momento do cadastro.

### 6.5. `src/modules/auth/router.py`

```python
router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> AuthResponse:
    user_agent = request.headers.get("user-agent")
    device_info = user_agent[:USER_AGENT_MAX_LENGTH] if user_agent else None
    return await service.register(session, response, data, device_info)
```

A leitura do `User-Agent` com truncamento vai ser repetida no login. Vale extrair para uma função `get_device_info(request)` no próprio `router.py`.

### 6.6. `src/main.py`

```python
from src.core.errors import register_error_handlers
from src.modules.auth.router import router as auth_router

register_error_handlers(app)
app.include_router(auth_router)
```

---

## 7. Segurança

- **Enumeração de e-mails.** Responder "e-mail já cadastrado" revela que o e-mail tem conta. Sem confirmação por e-mail, não há como evitar isso sem prejudicar quem está se cadastrando de verdade. O risco fica registrado e será reduzido pelo rate limiting (Spec 03, seção 9). O login (Spec 05) **não** repete esse problema.
- **CNPJ ocupado indevidamente.** Sem verificação, qualquer pessoa pode cadastrar o CNPJ de outro restaurante e bloquear o dono real. A mensagem de erro orienta a procurar o suporte, que resolve manualmente. Uma verificação real do CNPJ (consulta à Receita ou confirmação por e-mail do domínio) fica para depois do MVP.
- **Logs.** O corpo da requisição de cadastro **nunca** vai para log, porque contém a senha. Se houver middleware de log de requisições, ele precisa ignorar o corpo das rotas `/api/v1/auth/*`.
- **Campos extras rejeitados.** Ver `extra="forbid"` na seção 6.2.

---

## 8. Critérios de aceite

- [x] Cadastro válido retorna `201` com o corpo no formato de `AuthResponse` e o header `Set-Cookie` do refresh token.
- [x] Depois do cadastro, o banco tem exatamente 1 usuário, 1 empresa, 1 vínculo `admin` e 1 refresh token novos.
- [x] O usuário é gravado com e-mail em minúsculas, telefone e CNPJ só com caracteres válidos (sem máscara), `terms_accepted_at` preenchido e `terms_version` igual a `TERMS_VERSION`.
- [x] O refresh token é gravado com `is_persistent = False`, e o cookie não tem `Max-Age`.
- [x] O access token retornado decodifica com `sub` do novo usuário, `cid` da nova empresa e `role = admin`.
- [x] E-mail repetido (em qualquer combinação de maiúsculas) retorna `409 EMAIL_ALREADY_REGISTERED`.
- [x] CNPJ repetido (com ou sem máscara) retorna `409 CNPJ_ALREADY_REGISTERED`.
- [x] Dois cadastros simultâneos com o mesmo e-mail resultam em um `201` e um `409`, nunca em `500`.
- [x] Se qualquer insert falhar, nenhum registro fica no banco.
- [x] Campos desconhecidos no corpo retornam `422`.
- [x] A resposta nunca contém `password_hash`, telefone ou CNPJ.
- [x] Respostas de sucesso e de erro têm `Cache-Control: no-store` (middleware da Spec 08, seção 6).

## 9. Casos de teste

Arquivo: `tests/modules/auth/test_register.py`. Usar `httpx.AsyncClient` com `ASGITransport` (o `httpx` já vem no `fastapi[standard]`) e `@pytest.mark.anyio`, contra o Postgres de testes.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Cadastro com todos os campos válidos | `201`, corpo de `AuthResponse`, `Set-Cookie` presente |
| 02 | Cadastro válido — conferir banco | 1 usuário, 1 empresa, 1 vínculo `admin`, 1 refresh token |
| 03 | `email = " Carlos@Restaurante.COM "` | Gravado como `carlos@restaurante.com` |
| 04 | `phone = "(11) 98765-4321"` | Gravado como `11987654321` |
| 05 | `cnpj = "12.abc.345/01de-35"` | Gravado como `12ABC34501DE35` |
| 06 | Conferir aceite dos termos | `terms_accepted_at` preenchido, `terms_version = TERMS_VERSION` |
| 07 | Conferir cookie | `HttpOnly`, `Path=/api/v1/auth`, sem `Max-Age` |
| 08 | Conferir refresh token no banco | `is_persistent = False`, `device_info` com o `User-Agent` enviado |
| 09 | Decodificar o `access_token` | `role = admin`, `cid` = id da nova empresa |
| 10 | E-mail já cadastrado | `409`, `code = EMAIL_ALREADY_REGISTERED`, `field = email` |
| 11 | E-mail já cadastrado, com letras maiúsculas | `409`, `code = EMAIL_ALREADY_REGISTERED` |
| 12 | CNPJ já cadastrado, enviado com máscara | `409`, `code = CNPJ_ALREADY_REGISTERED`, `field = cnpj` |
| 13 | `IntegrityError` em `uq_users_email` simulado após a checagem prévia | `409 EMAIL_ALREADY_REGISTERED`, nenhum registro gravado |
| 14 | `accept_terms = false` | `422` |
| 15 | Sem `accept_terms` | `422` |
| 16 | CNPJ com DV errado | `422`, mensagem "CNPJ inválido." |
| 17 | Telefone sem DDD | `422` |
| 18 | Senha com 7 caracteres | `422` |
| 19 | Campo extra `"role": "cook"` | `422` |
| 20 | `User-Agent` com 400 caracteres | `device_info` gravado com 255 caracteres |
| 21 | Falha forçada no insert do vínculo | Nenhum usuário, empresa ou token gravado |
| 22 | Resposta de sucesso | Não contém as chaves `password_hash`, `phone` nem `cnpj` |
| 23 | Qualquer resposta (sucesso ou erro) | `Cache-Control: no-store` |