# 🔐 Autenticação — RistoApp

Este documento explica como funciona a autenticação e o isolamento de dados (multi-tenancy) do RistoApp. Ele é um resumo da RFC *"Arquitetura de Autenticação e Multi-Tenancy (N:N)"*, que é a referência oficial.

## Stack

| Camada    | Tecnologia                                   | Hospedagem |
|-----------|----------------------------------------------|------------|
| Frontend  | Vue 3 + TypeScript + Pinia + Axios           | Vercel     |
| Backend   | FastAPI (Python 3.14) + SQLAlchemy 2.0 Async | Render     |
| Banco     | PostgreSQL                                   | Neon       |

---

## 1. Conceito geral

A identidade do usuário é **separada** do seu papel em cada restaurante. Um mesmo usuário (um único e-mail) pode trabalhar em várias empresas/filiais, com um papel diferente em cada uma.

```
users  1 ──── N  company_members  N ──── 1  companies
```

- **`users`** → quem a pessoa é (login, senha, status global).
- **`companies`** → os estabelecimentos/restaurantes.
- **`company_members`** → o vínculo: em qual empresa o usuário atua e com qual papel (`admin`, `stockist`, `cook`).

> **MVP:** a estrutura já suporta múltiplas empresas, mas no login o sistema seleciona **automaticamente a primeira empresa** do usuário. Não existe tela de seleção de empresa por enquanto.

> **Estado (2026-10-01) — atualização pedida pelo usuário:** a [ADR-001](../team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) fechou o modelo em **um vínculo por usuário**: `UNIQUE(user_id)` em `company_members` (`uq_company_members_user_id`, Spec 13). O diagrama N:N acima continua sendo a forma das tabelas, mas hoje cada usuário tem um único vínculo, e contas multiempresa ficaram para depois (ADR-001 §5). Funcionários são criados pelo admin com senha provisória (`users.must_change_password` e `temporary_password_*`); o login deles responde `next_step = change_password` e a sessão só começa em `POST /api/v1/auth/change-password` (Specs 13 a 15).

## 2. Tabelas

### `users`
| Coluna          | Tipo         | Observação                         |
|-----------------|--------------|------------------------------------|
| `id`            | UUID (PK)    |                                    |
| `name`          | VARCHAR(150) | NOT NULL                           |
| `email`         | VARCHAR(255) | UNIQUE, NOT NULL — usado no login  |
| `password_hash` | VARCHAR(255) | Argon2id ou Bcrypt                 |
| `is_active`     | BOOLEAN      | Bloqueio global da conta           |
| `created_at` / `updated_at` | TIMESTAMPTZ |                          |

### `companies`
| Coluna           | Tipo         | Observação                  |
|------------------|--------------|-----------------------------|
| `id`             | UUID (PK)    |                             |
| `trade_name`     | VARCHAR(150) | Nome fantasia, NOT NULL     |
| `corporate_name` | VARCHAR(200) | Razão social, opcional      |
| `document`       | VARCHAR(20)  | CNPJ, UNIQUE, opcional      |
| `is_active`      | BOOLEAN      | Status da unidade           |
| `created_at` / `updated_at` | TIMESTAMPTZ |                       |

### `company_members`
| Coluna       | Tipo        | Observação                                    |
|--------------|-------------|-----------------------------------------------|
| `id`         | UUID (PK)   |                                               |
| `user_id`    | UUID (FK)   | `users.id`, ON DELETE CASCADE                 |
| `company_id` | UUID (FK)   | `companies.id`, ON DELETE CASCADE             |
| `role`       | VARCHAR(20) | `admin`, `stockist` ou `cook`                 |
| `is_active`  | BOOLEAN     | Desativa o usuário **apenas nesta empresa**   |
| `joined_at`  | TIMESTAMPTZ |                                               |

Constraint: `UNIQUE(user_id, company_id)`.

### `refresh_tokens`
| Coluna        | Tipo         | Observação                              |
|---------------|--------------|-----------------------------------------|
| `id`          | UUID (PK)    | Identificador da sessão                 |
| `user_id`     | UUID (FK)    | ON DELETE CASCADE                       |
| `company_id`  | UUID (FK)    | Empresa ativa na sessão                 |
| `token_hash`  | VARCHAR(255) | Hash **SHA-256** do token (indexado)    |
| `device_info` | VARCHAR(255) | User-Agent / plataforma                 |
| `expires_at`  | TIMESTAMPTZ  | Validade                                |
| `revoked_at`  | TIMESTAMPTZ  | Preenchido no logout ou na rotação      |
| `created_at`  | TIMESTAMPTZ  |                                         |

> O refresh token **nunca** é salvo em texto puro no banco, apenas o hash.

---

## 3. Duplo token (Access + Refresh)

A sessão usa dois tokens com responsabilidades diferentes, para proteger contra **XSS** e **CSRF**.

| | Access Token | Refresh Token |
|---|---|---|
| **Duração** | 15 a 30 minutos | 7 a 30 dias |
| **Onde fica** | Memória do Vue (Pinia) | Cookie `HttpOnly` definido pelo backend |
| **Como é enviado** | Header `Authorization: Bearer <token>` | Automaticamente pelo navegador |
| **Proibido** | Salvar em `localStorage` | Ser lido por JavaScript |

### Payload do Access Token

```json
{
  "sub": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "cid": "7d9b6264-b522-4ef8-a28a-8141443f8c85",
  "role": "admin",
  "name": "Gestor Geral",
  "type": "access",
  "exp": 1789988400,
  "iat": 1789987500
}
```

- `sub` → id do usuário
- `cid` → id da empresa ativa
- `role` → papel do usuário nessa empresa

### Configuração do cookie do Refresh Token

| Atributo   | Valor            | Motivo |
|------------|------------------|--------|
| `HttpOnly` | `True`           | JavaScript não consegue ler |
| `Secure`   | `True`           | Só trafega via HTTPS |
| `SameSite` | `None`           | Necessário para Vercel ↔ Render (cross-origin). Usar `Lax` se ficarem no mesmo domínio |
| `Path`     | `/api/v1/auth`   | Cookie só é enviado para as rotas de autenticação |

### Refresh Token Rotation (RTR)

Toda vez que `/auth/refresh` é chamado, o refresh token atual é **revogado** e um novo é emitido. Se um token já revogado for usado de novo (possível roubo), **todas as sessões do usuário são invalidadas**.

Uma sessão renovada tem um teto absoluto (`SESSION_ABSOLUTE_DAYS`, 90 dias): depois dele, a senha é pedida de novo. Sessões encerradas de propósito (acesso desativado, nova senha, reuso) são **apagadas**, para um aparelho antigo não ser lido como roubo (Auth 24).

---

## 4. Endpoints

### `POST /api/v1/auth/login`

**Request**
```json
{
  "email": "operador@ristoapp.com",
  "password": "SenhaSegura123!"
}
```

**Response `200`, sem pendência** (`next_step = "session"`, Spec 14 §4.1)
```json
{
  "success": true,
  "data": {
    "next_step": "session",
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": {
      "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
      "name": "Helena Martins",
      "email": "operador@ristoapp.com"
    },
    "company": {
      "id": "7d9b6264-b522-4ef8-a28a-8141443f8c85",
      "trade_name": "RistoApp Matriz",
      "role": "admin"
    }
  }
}
```
O refresh token vem no header `Set-Cookie`.

**Response `200`, senha provisória pendente** (`next_step = "change_password"`): funcionário cadastrado pelo admin que ainda não trocou a senha. **Sem** cookie e sem access token; o token de etapa vale 10 minutos e só serve para o `/auth/change-password`.
```json
{
  "success": true,
  "data": { "next_step": "change_password", "challenge_token": "eyJhbGciOi...", "expires_in": 600 }
}
```
Senha provisória vencida (7 dias) e correta: `403 TEMPORARY_PASSWORD_EXPIRED`.

### `POST /api/v1/auth/change-password`

Fim da etapa de troca de senha (Spec 14 §4.2). O token de etapa vai no corpo, nunca como Bearer.

**Request**
```json
{ "challenge_token": "eyJhbGciOi...", "new_password": "minha-senha-nova", "accept_terms": true }
```

**Response `200`:** o mesmo da sessão do login (`next_step = "session"` + `AuthResponse`), com `Set-Cookie`. Erros: `401 STEP_TOKEN_INVALID`, `403 TEMPORARY_PASSWORD_EXPIRED`, `403 ACCOUNT_DISABLED`, `403 NO_ACTIVE_COMPANY`, `422 PASSWORD_REUSED`, `422 VALIDATION_ERROR`.

### `POST /api/v1/auth/refresh`

Chamado pelo frontend quando o access token expira (erro `401`). Não precisa de body: o refresh token vai no cookie.

**Response `200`:** o mesmo `AuthResponse` do `/login`, dentro do envelope da CORE-01 (Spec 06 §2). O usuário, a empresa e o cargo são relidos do banco a cada refresh.
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": {
      "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
      "name": "Helena Martins",
      "email": "operador@ristoapp.com"
    },
    "company": {
      "id": "7d9b6264-b522-4ef8-a28a-8141443f8c85",
      "trade_name": "RistoApp Matriz",
      "role": "admin"
    }
  }
}
```
Um novo refresh token é devolvido via `Set-Cookie` (rotação).

### `POST /api/v1/auth/logout`

Marca o refresh token como revogado (`revoked_at = NOW()`) e apaga o cookie (`Max-Age=0`).

**Response:** `204 No Content`

---

## 5. Fluxo completo

```mermaid
sequenceDiagram
    participant F as Frontend (Vue)
    participant B as Backend (FastAPI)
    participant DB as PostgreSQL

    F->>B: POST /auth/login (email, senha)
    B->>DB: Valida usuário e busca 1ª empresa
    B-->>F: access_token (JSON) + refresh_token (cookie)
    F->>B: GET /recurso (Bearer access_token)
    B-->>F: 200 OK
    Note over F,B: Access token expira
    F->>B: GET /recurso
    B-->>F: 401
    F->>B: POST /auth/refresh (cookie)
    B->>DB: Revoga token antigo, grava novo
    B-->>F: novo access_token + novo cookie
    F->>B: Repete GET /recurso
    B-->>F: 200 OK
```

---

## 6. Segurança no backend

Toda rota protegida recebe um `SecurityContext` montado a partir do access token:

```python
@dataclass
class SecurityContext:
    user_id: UUID
    company_id: UUID
    role: str
```

- `get_security_context` → decodifica o JWT e devolve o contexto.
- `require_roles([...])` → retorna `403` se o `role` do usuário não estiver na lista.

Exemplo de uso:

```python
@router.post("/stock/entries")
async def create_entry(
    ctx: SecurityContext = Depends(require_roles(["admin", "stockist"])),
):
    ...
```

### Regras obrigatórias

1. **Isolamento de dados:** toda query de leitura/atualização deve filtrar por empresa:
   ```sql
   WHERE company_id = ctx.company_id
   ```
2. **Auditoria:** toda mutação de estoque, estorno ou impressão de etiqueta deve gravar:
   ```python
   company_id = ctx.company_id
   created_by = ctx.user_id
   ```

> ⚠️ O `company_id` vem **sempre** do token, nunca do body ou da query string da requisição.

---

## 7. Comportamento no frontend

### Recarregar a página (F5)

Como o access token fica só na memória, ele se perde no F5. Por isso, **ao iniciar a aplicação** (no `App.vue` ou no `router.beforeEach`), o frontend chama `/auth/refresh` antes de decidir qualquer redirecionamento:

- Cookie válido → sessão restaurada sem o usuário perceber.
- `401` → redireciona para `/login`.

### Requisições paralelas (fila de refresh)

Uma tela pode disparar várias requisições ao mesmo tempo. Se o token expirar, todas recebem `401` juntas. Se cada uma chamar `/auth/refresh`, o RTR vai interpretar como reuso de token e **derrubar a sessão**.

Solução no interceptor do Axios:

1. O primeiro `401` ativa a flag `isRefreshing` e chama `/auth/refresh`.
2. Os demais `401` entram em uma fila de promessas e aguardam.
3. Quando o novo token chega, todas as requisições da fila são repetidas.
4. Se o refresh falhar, a fila é rejeitada e o usuário vai para `/login`.

---

## 8. Checklist de implementação

**Backend**
- [ ] Migrações Alembic: `companies`, `users`, `company_members`, `refresh_tokens`
- [ ] Hash de senha (Argon2id ou Bcrypt) e utilitários de JWT
- [ ] Endpoints `/auth/login`, `/auth/refresh`, `/auth/logout`
- [ ] CORS com `allow_credentials=True` e origens da Vercel
- [ ] Dependências `get_security_context` e `require_roles`

**Frontend**
- [ ] Interceptor Axios para `401` com fila de refresh
- [ ] Pinia Store `useAuthStore` (token e dados do usuário em memória)
- [ ] Silent refresh na inicialização da aplicação
- [ ] Guardas de rota (`beforeEach`) por `role`
- [ ] Axios configurado com `withCredentials: true` (necessário para enviar o cookie cross-origin)