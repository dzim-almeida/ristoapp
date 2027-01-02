# Spec 05 — Login

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 2                        |
| Camada       | Backend (FastAPI)                                         |
| Dependências | Specs 01 a 04                                             |
| Bloqueia     | Specs 06, 10                                              |
| Referência   | RFC — Seção 4 (`POST /auth/login`); design "Login Administrativo (Light)" |

> **Revisão (2027-01-02), ordem das travas ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** antes de escrever em `refresh_tokens`, o `login` trava a linha do usuário (`FOR NO KEY UPDATE`).

> **Revisão 1 (2026-09-24) — envelope ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** `POST /login` usa `response_model=SuccessResponse[AuthResponse]` e devolve `SuccessResponse(data=...)`. Os erros (`INVALID_CREDENTIALS`, `ACCOUNT_DISABLED`, `NO_ACTIVE_COMPANY`) saem em `{"success": false, "error": {...}}` e o `422` com `code = VALIDATION_ERROR`. Nos testes, ler `body["data"]` e `body["error"]["code"]`.
>
> **Revisão 2 (2026-09-24) — cookies no router (decisão do usuário):** o service **não** recebe `Request` nem `Response` (regra de backend §2). O router lê o cookie (`read_refresh_cookie`) e passa o valor cru; o service devolve um `IssuedSession` (`auth: AuthResponse`, `refresh_token`, `refresh_expires_at`, `persistent`) e o router grava (`set_refresh_cookie`) ou apaga (`clear_refresh_cookie`) o cookie. O contrato HTTP não muda; trechos desta spec que passam `request`/`response` ao service valem como comportamento, não assinatura.
>
> **Revisão 3 (2026-10-01) — um vínculo por usuário ([Spec 13](./SPEC-13-MEMBERS-CONTRACT-AUTH.md), [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)):** com `uq_company_members_user_id` um usuário não tem dois vínculos. A regra do §6.2 (vínculo ativo mais antigo, de empresa ativa) continua no código, porque o multiempresa vai reaproveitá-la (ADR-001 §4.3). Os casos 13 e 14 continuam: removem a constraint dentro da transação do próprio teste, desfeita no fim (fixture `multi_company`). Decisão do usuário.
>
> **Revisão 4 (2026-10-01) — troca de senha ([Spec 14](./SPEC-14-LOGIN-PASSWORD-CHANGE-AUTH.md)):** o `200` do login passa a trazer `next_step`: com `session`, o `AuthResponse` mais `next_step`; com `change_password`, o token de etapa e nenhum cookie. Nova ordem das checagens em 14 §6.2.

## 1. Objetivo

`POST /api/v1/auth/login`: valida e-mail e senha, escolhe a empresa ativa do usuário (MVP: a primeira) e abre a sessão com `start_session` (Spec 04), respeitando "Lembrar de mim neste dispositivo".

## 2. Escopo

**Dentro:** schema de entrada; seleção da empresa ativa; verificação de senha com proteção contra enumeração; rehash transparente; revogação do refresh token anterior do mesmo navegador; limpeza dos refresh tokens expirados do usuário; novos códigos de erro.

**Fora:** tela de seleção de empresa para quem tem mais de uma (futuro, §6.2); recuperação de senha (pós-MVP; o link "Esqueci minha senha" é da Spec 10); rate limiting (Spec 03 §9); bloqueio de conta após tentativas erradas (futuro, junto do rate limiting).

## 3. Arquivos afetados

`backend/src/modules/auth/`: `errors.py` (alterar: `invalid_credentials`, `account_disabled`, `no_active_company`), `schema.py` (`LoginRequest`), `router.py` (`POST /login`, `get_device_info()`), `service.py` (`login()`), `database/repository.py` (consultas do login).

## 4. Contrato da API

### `POST /api/v1/auth/login`

| Campo | Tipo | Obrig. | Campo na tela |
|-------|------|--------|---------------|
| `email` | `str` (normalizado) | Sim | E-mail |
| `password` | `str` (1 a 128 caracteres) | Sim | Senha |
| `remember_me` | `bool` | Não (padrão `false`) | "Lembrar de mim neste dispositivo" |

**Response `200 OK`:** mesmo `AuthResponse` da Spec 04 (`access_token`, `token_type: "bearer"`, `user {id, name, email}`, `company {id, trade_name, role}`) + header `Set-Cookie` com o refresh token.

**Erros**

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `401` | `INVALID_CREDENTIALS` | E-mail não cadastrado **ou** senha errada | "E-mail ou senha incorretos." |
| `403` | `ACCOUNT_DISABLED` | Senha correta, mas `users.is_active = false` | "Sua conta está desativada. Fale com o suporte." |
| `403` | `NO_ACTIVE_COMPANY` | Senha correta, sem vínculo ativo com empresa ativa | "Seu acesso não está vinculado a nenhum restaurante ativo. Fale com o administrador do restaurante." |
| `422` | — | Corpo inválido (campo faltando, campo extra, senha > 128) | Formato padrão do FastAPI (ver R1) |

## 5. Schema — `src/modules/auth/schema.py`

`LoginRequest` (`extra="forbid"`): `email: str` com `strip_whitespace`, `to_lower`, `max_length=255`; `password: str` com `min_length=1`, `max_length=PASSWORD_MAX_LENGTH`; `remember_me: bool = False`.

**Por que não usa `NormalizedEmail` e `Password` da Spec 03:** e-mail com formato errado só não acha o usuário e responde `401` (validar geraria um `422` sem ganho); a política de senha (mínimo de 8) vale para **criar** senhas, e no login revelaria as regras a quem tenta adivinhar e quebraria contas criadas antes de uma mudança de política. O limite de 128 permanece (protege o servidor de Argon2 sobre senhas gigantes).

## 6. Especificação técnica

### 6.1. Fluxo do `service.login()`

Entrada: `session`, `request`, `response`, `data: LoginRequest`, `device_info` (ver R2 para a assinatura final). Passos, nesta ordem:
1. `get_user_by_email`; **usuário inexistente** → `verify_dummy_password(data.password)` (mesmo tempo de uma verificação real) → `invalid_credentials()`.
2. `verify_password(data.password, user.password_hash)` → `(ok, new_hash)`; `not ok` → `invalid_credentials()` (mesma resposta do passo 1).
3. Só com a senha correta revela o estado da conta: `not user.is_active` → `account_disabled()`; `get_first_active_membership` vazio → `no_active_company()`.
4. Rehash transparente: `new_hash` → `user.password_hash = new_hash`.
5. Manutenção de sessões: se há cookie de refresh na requisição (`read_refresh_cookie`), `revoke_refresh_token_by_hash(hash_refresh_token(previous))`; `delete_expired_refresh_tokens(session, user.id)`.
6. `start_session(..., role=CompanyRole(member.role), persistent=data.remember_me, device_info=device_info)`; `commit`; devolve o `AuthResponse`.

| Situação | Resposta | Motivo |
|----------|----------|--------|
| E-mail não existe | `401 INVALID_CREDENTIALS` | Igual à senha errada, com o mesmo tempo |
| Senha errada | `401 INVALID_CREDENTIALS` | Igual ao e-mail inexistente |
| Senha certa, conta desativada | `403 ACCOUNT_DISABLED` | Seguro revelar: só quem sabe a senha chega aqui |
| Senha certa, sem empresa ativa | `403 NO_ACTIVE_COMPANY` | Idem |

`is_active` antes da senha deixaria um atacante descobrir quais e-mails são de contas desativadas sem a senha.

### 6.2. Seleção da empresa (regra do MVP)

`get_first_active_membership(session, user_id) -> tuple[CompanyMember, Company] | None`: `select(CompanyMember, Company)` com join por `Company.id == CompanyMember.company_id`, onde `CompanyMember.user_id == user_id`, `CompanyMember.is_active` e `Company.is_active` são `true`; `order_by(CompanyMember.joined_at, CompanyMember.id)` (o desempate por `id` faz o mesmo usuário cair sempre na mesma empresa); `limit(1)`.

**Quando existir a seleção de empresa**, o login devolve a lista de empresas disponíveis (se houver mais de uma) e um novo endpoint troca a empresa ativa da sessão; o contrato atual continua válido para quem tem uma só.

### 6.3. Manutenção de sessões

- **Revogar o token anterior do mesmo navegador:** se a requisição já traz cookie de refresh (login sem ter saído), o token antigo é revogado; sem isso ele ficaria válido no banco, sem uso, até expirar.
- **Apagar tokens expirados do usuário** (`delete_expired_refresh_tokens`: `DELETE FROM refresh_tokens WHERE user_id = :id AND expires_at < now()`): sem a limpeza a tabela cresce sem limite. Apaga só os **expirados**, não os revogados ainda válidos: a Spec 06 precisa dos revogados para detectar reuso (token revogado que reaparece = sinal de roubo). A limpeza é parcial (só quem fez login); uma tarefa periódica geral continua como tarefa futura (Spec 02).

### 6.4. Router

`get_device_info(request)`: `User-Agent` truncado em `USER_AGENT_MAX_LENGTH`, ou `None` (o cadastro, Spec 04, passa a usar o mesmo). `POST /login` com `response_model=AuthResponse` (ver R1) chama `service.login(session, request, response, data, get_device_info(request))`.

### 6.5. Erros — `src/modules/auth/errors.py`

`invalid_credentials()` → `401 INVALID_CREDENTIALS` "E-mail ou senha incorretos."; `account_disabled()` → `403 ACCOUNT_DISABLED` "Sua conta está desativada. Fale com o suporte."; `no_active_company()` → `403 NO_ACTIVE_COMPANY` "Seu acesso não está vinculado a nenhum restaurante ativo. Fale com o administrador do restaurante.". `INVALID_CREDENTIALS` tem `field = null` de propósito (apontar o campo revelaria qual está errado).

### 6.6. Atenção com o interceptor do frontend

O `401` do login é "credenciais erradas", não "token expirado": o interceptor do Axios (Spec 09) **não pode** tentar o refresh quando o `401` vier de `/auth/login`, `/auth/register` ou `/auth/refresh`.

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