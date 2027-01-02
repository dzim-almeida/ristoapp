# Spec 04 — Cadastro de Restaurante

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01, 02 e 03                                         |
| Bloqueia     | Spec 05 (reaproveita a abertura de sessão), Spec 11       |
| Referência   | Design "Cadastro de Restaurante (Light)" — não previsto na RFC |

> **Revisão 3 (2027-01-02), teto da sessão ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** `start_session` aceita `started_at`; sem ele (cadastro, login, troca de senha) começa uma sessão nova, e o `refresh` repassa o da anterior.

> **Revisão 1 (2026-09-24) — envelope de respostas ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** a §5 foi **substituída** pela CORE-01. `AppError`, `app_error_handler` e `register_error_handlers` já existem em `src/core/errors.py` (mesma assinatura, com `details` a mais) e já estão registrados no `main.py`: não recriar. Mudanças: (1) o erro vira `{"success": false, "error": {"code", "message", "field", "details"}}` no lugar de `{"detail": {...}}`; (2) o `422` sai no mesmo envelope com `code = VALIDATION_ERROR` e erros por campo em `error.details[]`; (3) `POST /register` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`. O service continua devolvendo `AuthResponse`. Nos critérios e casos de teste, "corpo de `AuthResponse`" = `body["data"]`, e o código do erro fica em `body["error"]["code"]`.
>
> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** para cumprir a regra de backend §2, o service **não** recebe `Request` nem `Response`. O router lê o cookie (`read_refresh_cookie`) e passa o valor cru ao service; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`), e o router grava (`set_refresh_cookie`) ou apaga (`clear_refresh_cookie`) o cookie. O contrato HTTP não muda; os trechos desta spec que passam `request`/`response` ao service valem como referência de comportamento, não de assinatura. O middleware `Cache-Control: no-store` da Spec 08 §6 foi antecipado para esta spec (critério e caso 23), com aprovação. Como o handler de `500` roda fora dos middlewares (`ServerErrorMiddleware` do Starlette), o `unhandled_exception_handler` de `src/core/errors.py` envia `Cache-Control: no-store` em todo `500`. O caso 21 força a falha com violação de `CHECK` no vínculo e confere `500 INTERNAL_ERROR`, sem cookie e sem registros. A concorrência real (dois `POST` simultâneos no Docker) foi conferida: um `201` e um `409`.

## 1. Objetivo

`POST /api/v1/auth/register` (tela "Comece sua jornada digital"). Em uma única transação: cria o usuário responsável; cria a empresa; vincula o usuário à empresa como `admin`; registra o aceite dos termos; abre a sessão (access token + cookie do refresh token). O usuário sai do cadastro já logado.

## 2. Escopo

**Dentro:** schemas de entrada e saída; `AuthResponse` compartilhada (reaproveitada pelo login, Spec 05); `start_session` (também reaproveitada); padrão de erro da API (`AppError`); e-mail e CNPJ duplicados, inclusive em cadastros simultâneos.

**Fora:** confirmação de e-mail (pós-MVP); rate limiting (Spec 03 §9); tela de cadastro (Spec 11); filiais adicionais e convite de funcionários (futuro).

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `backend/src/main.py` | alterar (handler de `AppError`, router de auth) |
| `backend/src/core/errors.py` | criar (`AppError` e handler; ver R1) |
| `backend/src/modules/auth/constants.py` | criar (versão dos termos) |
| `backend/src/modules/auth/errors.py` | criar (códigos de erro de auth) |
| `backend/src/modules/auth/schema.py` | alterar (`RegisterRequest`, `AuthResponse`) |
| `backend/src/modules/auth/router.py` | alterar (`POST /register`) |
| `backend/src/modules/auth/service.py` | alterar (`register()`, `start_session()`) |
| `backend/src/modules/auth/database/repository.py` | alterar (consultas e inserts) |

Camadas: `router.py` recebe a requisição, lê o `User-Agent`, chama o service e devolve a resposta (sem regra de negócio nem banco); `service.py` faz regra de negócio, controla a transação e abre a sessão (sem SQL); `repository.py` faz consultas e inserts (sem commit nem regra de negócio).

## 4. Contrato da API

### `POST /api/v1/auth/register`

| Campo | Tipo (Spec 03) | Obrig. | Campo na tela |
|-------|----------------|--------|---------------|
| `name` | `PersonName` | Sim | Nome completo |
| `email` | `NormalizedEmail` | Sim | E-mail de contato |
| `phone` | `BRPhone` | Sim | Telefone do responsável |
| `password` | `Password` | Sim | Senha de acesso |
| `trade_name` | `TradeName` | Sim | Nome fantasia do restaurante |
| `cnpj` | `CNPJ` | Sim | Número do CNPJ |
| `accept_terms` | `Literal[True]` | Sim | Checkbox de Termos e Política de Privacidade |

- `phone` e `cnpj` aceitam valor com ou sem máscara; o backend normaliza antes de gravar.
- `cnpj` é obrigatório no cadastro, embora opcional no banco (Spec 02); empresas criadas por outros caminhos podem não ter.
- `accept_terms` precisa ser exatamente `true` (`false` ou ausente = erro de validação).
- `corporate_name` (razão social) não é pedida e fica nula.

**Response `201 Created`** (corpo **idêntico ao do login**, RFC §4; o frontend trata as duas respostas com o mesmo código) + header `Set-Cookie` com o refresh token:
`{ access_token, token_type: "bearer", user: { id, name, email }, company: { id, trade_name, role: "admin" } }`.

**Erros**

| Status | `code` | Quando |
|--------|--------|--------|
| `409` | `EMAIL_ALREADY_REGISTERED` | Já existe usuário com esse e-mail |
| `409` | `CNPJ_ALREADY_REGISTERED` | Já existe empresa com esse CNPJ |
| `422` | — (formato padrão do FastAPI; ver R1) | Campo inválido: CNPJ, telefone, senha curta, termos não aceitos etc. |

## 5. Padrão de erro da API — `src/core/errors.py`

*(Substituída pela CORE-01; ver R1. Resta o contrato do `AppError` e dos códigos.)*

`AppError(Exception)`: `status_code`, `code`, `message`, `field: str | None`, `headers: dict[str, str] | None` (a CORE-01 acrescenta `details`). `app_error_handler` + `register_error_handlers(app)`. Formato original (superado pela R1): `{"detail": {"code", "message", "field"}}`.
- `code`: estável, usado pelo frontend na lógica; nunca muda depois de publicado. `message`: PT-BR, pronto para exibir, pode mudar. `field`: campo do request relacionado, ou `null`.
- Erros de validação (`422`) informam o campo em `loc` e a mensagem em `msg` (as mensagens dos validadores da Spec 03 já estão em PT-BR).

### 5.1. Códigos de auth — `src/modules/auth/errors.py`

Funções que devolvem `AppError`:
- `email_already_registered()`: `409`, `EMAIL_ALREADY_REGISTERED`, "Este e-mail já está cadastrado.", `field="email"`.
- `cnpj_already_registered()`: `409`, `CNPJ_ALREADY_REGISTERED`, "Este CNPJ já está cadastrado. Se o restaurante é seu, fale com o suporte.", `field="cnpj"`.

As Specs 05 a 08 acrescentam seus códigos neste arquivo.

## 6. Especificação técnica

### 6.1. `src/modules/auth/constants.py`

`TERMS_VERSION = "2026-09"` (versão vigente dos Termos e da Política; **muda junto com o texto dos termos**, para achar quem aceitou versão antiga e pedir novo aceite); `USER_AGENT_MAX_LENGTH = 255` (casa com `refresh_tokens.device_info`).

### 6.2. `src/modules/auth/schema.py`

- `RegisterRequest` (`extra="forbid"`, rejeita `role`, `is_active` etc.): `name: PersonName`, `email: NormalizedEmail`, `phone: BRPhone`, `password: Password`, `trade_name: TradeName`, `cnpj: CNPJ`, `accept_terms: Literal[True]`.
- `AuthUser`: `id: UUID`, `name`, `email`. `AuthCompany`: `id: UUID`, `trade_name`, `role: CompanyRole`.
- `AuthResponse`: `access_token`, `token_type: Literal["bearer"] = "bearer"`, `user: AuthUser`, `company: AuthCompany`. **Nunca inclui `password_hash`, `phone` ou `cnpj`.**

### 6.3. `src/modules/auth/database/repository.py`

`email_exists(session, email) -> bool`; `cnpj_exists(session, cnpj) -> bool`; `add_user`, `add_company`, `add_member`, `add_refresh_token` (cada uma faz `session.add()` + `await session.flush()` para ter ids e defaults; **nenhuma faz `commit`**, quem decide é o service). As próximas specs acrescentam outras.

### 6.4. `src/modules/auth/service.py`

**`start_session(session, response, *, user, company, role, persistent, device_info) -> AuthResponse`** (compartilhada com o login; ver R2 para a assinatura final): `generate_refresh_token()`; `refresh_token_expires_at(persistent=...)`; grava `RefreshToken(user_id, company_id, token_hash, device_info, expires_at, is_persistent=persistent)`; grava o cookie; devolve `AuthResponse` com `create_access_token(user_id, company_id, role, name)`. **Não faz commit**: quem chama faz, junto com o resto da operação.

**`register(session, response, data, device_info) -> AuthResponse`:**
1. `hash_password` **antes** de tocar no banco (Argon2 é lento e não deve segurar conexão nem transação).
2. Checagem prévia `email_exists` → `email_already_registered()`; `cnpj_exists` → `cnpj_already_registered()` (devolve o erro certo no caso comum).
3. `add_user` (`name`, `email`, `phone`, `password_hash`, `terms_accepted_at = now(UTC)`, `terms_version = TERMS_VERSION`); `add_company` (`trade_name`, `document = cnpj`); `add_member` (`role = admin`); `start_session(persistent=False)`; `commit`.
4. `IntegrityError` → `rollback` + `_map_integrity_error`.

**Cadastros simultâneos:** a checagem prévia não basta (duas pessoas com o mesmo e-mail passam ambas e o segundo `INSERT` falha no `UNIQUE`). `_map_integrity_error` identifica a constraint por `exc.orig.diag.constraint_name` (convenção de nomes da Spec 02): `uq_users_email` → `email_already_registered()`; `uq_companies_document` → `cnpj_already_registered()`. Qualquer outra violação é relançada (vira `500` e aparece nos logs: indica bug, não dado duplicado).

**Regras:**
- **Tudo ou nada:** usuário, empresa, vínculo e refresh token na mesma transação; qualquer falha = nada no banco e o cookie não chega ao navegador (a resposta de erro substitui a resposta onde o cookie foi gravado).
- **`persistent=False`:** a tela não tem "Lembrar de mim"; vale o mais seguro (cookie de sessão, até 7 dias).
- `created_by` não se aplica (não há usuário logado).

### 6.5. `src/modules/auth/router.py`

`APIRouter(prefix="/api/v1/auth", tags=["auth"])`; `POST /register` (`status_code=201`, `response_model=AuthResponse`, ver R1): recebe `RegisterRequest`, `Request`, `Response`, `get_db`; `device_info` = `User-Agent` truncado em `USER_AGENT_MAX_LENGTH` (ou `None`); chama `service.register`. Extrair a leitura do `User-Agent` para `get_device_info(request)` no `router.py` (reaproveitada no login).

### 6.6. `src/main.py`

`register_error_handlers(app)` e `app.include_router(auth_router)`.

## 7. Segurança

- **Enumeração de e-mails:** "e-mail já cadastrado" revela que o e-mail tem conta; sem confirmação por e-mail não há como evitar sem prejudicar o cadastro legítimo. Risco registrado, reduzido pelo rate limiting (Spec 03 §9). O login (Spec 05) **não** repete o problema.
- **CNPJ ocupado indevidamente:** sem verificação, qualquer pessoa pode cadastrar o CNPJ alheio e bloquear o dono real; a mensagem orienta procurar o suporte (resolução manual). Verificação real (consulta à Receita ou confirmação por e-mail do domínio) fica depois do MVP.
- **Logs:** o corpo do cadastro **nunca** vai para log (contém a senha); middleware de log deve ignorar o corpo de `/api/v1/auth/*`.
- **Campos extras rejeitados** (`extra="forbid"`, §6.2).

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