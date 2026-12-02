# Auth 20 — Minha conta: ler e editar o próprio perfil

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 08 (`CurrentContext`), Auth 18 (`display_name` e `blank_to_none` no `core`) |
| Bloqueia     | Auth 21 (senha e sessões), telas de Minha Conta e a página inicial de Configurações (frontend) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 6, 15, 22, 34 e 35; documento de origem RN-CFG-07/08, 12/13 e UC-CFG-02, 12; Figma "01 · Meu Perfil" (`1433:2257`) e "04 · Termos e Privacidade" (`1433:3001`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02) — implementação:** sem desvios. O `get_account` trava com `FOR UPDATE OF users` e `populate_existing` (aprendizado de `_shared`). Os casos 9 e 13 viraram testes parametrizados (19 testes para os 15 casos). Revisão no formato da skill `code-review` §3: aprovado, sem achados.

---

## 1. Objetivo

Dar a cada usuário logado, de qualquer cargo, a leitura dos próprios dados (perfil, vínculo com o restaurante e aceite dos termos) e a edição do nome e do telefone. O e-mail é só leitura no MVP (decisão 22).

## 2. Escopo

**Dentro do escopo**
- `GET /api/v1/auth/me` e `PATCH /api/v1/auth/me`.
- Caso de uso em arquivo novo do `auth` (`account.py`).

**Fora do escopo**
- Troca de e-mail (decisão 22), senha e sessões (Auth 21).
- Atualizar o nome no token: o access token traz o nome antigo até o próximo refresh (até 15 min). A tela usa o nome da resposta do `PATCH` (RN-CFG-13).
- Tela (spec de frontend de Minha Conta).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/account.py` | criar | `get_my_account`, `update_my_profile` |
| `backend/src/modules/auth/database/repository.py` | alterar | `get_account(session, user_id, company_id, for_update=False)`: usuário, vínculo e empresa ativos numa consulta |
| `backend/src/modules/auth/schema.py` | alterar | `MyAccountOut`, `MyCompanyOut`, `MyTermsOut`, `UpdateMyProfileRequest` |
| `backend/src/modules/auth/router.py` | alterar | As duas rotas (§4); `/me` fica antes de qualquer rota com parâmetro |
| `backend/src/modules/auth/errors.py` | sem mudança | Usa o `ACCESS_TOKEN_INVALID` existente (D2) |
| `backend/src/modules/auth/README.md` | alterar | Linha de `account.py` |
| `backend/tests/modules/auth/test_my_account.py` | criar | Casos 1–15 |

## 4. Contrato da API

### 4.1. `GET /api/v1/auth/me`

`CurrentContext` (qualquer cargo). Resposta `200`:

```json
{
  "success": true,
  "data": {
    "id": "b3c1…",
    "name": "Carlos André Silveira",
    "email": "carlos@exemplo.com.br",
    "phone": "11987654321",
    "role": "admin",
    "joined_at": "2023-01-10T12:00:00Z",
    "company": { "id": "7d9b…", "display_name": "La Piazza" },
    "terms": { "version": "2026-09", "accepted_at": "2023-01-10T12:30:00Z" }
  }
}
```

- `phone`: dígitos nacionais (formato atual, decisão 15) ou `null`.
- `terms.version` e `terms.accepted_at`: `null` quando não há aceite registrado (usuários de antes do aceite obrigatório). A tela mostra os dois documentos com a mesma versão (decisão 34).
- Status "Ativo" na tela: quem chega aqui está ativo (D2), por isso não há campo `status`.

### 4.2. `PATCH /api/v1/auth/me`

Corpo com as duas chaves obrigatórias, como o "Editar dados" do `team` (Team 03):

```json
{ "name": "Carlos André Silveira", "phone": "(11) 98765-4321" }
```

- `name`: `PersonName` (3 a 150 caracteres, RN-CFG-07/08).
- `phone`: `BRPhone | None`. Vazio, só espaços ou `null` limpam o telefone.
- Resposta `200`: o mesmo corpo do §4.1, já alterado.
- `422` nos campos inválidos, com as mensagens atuais dos tipos.

### 4.3. Erros

| Situação | Resposta |
|----------|----------|
| Sem token ou token inválido | `401 ACCESS_TOKEN_INVALID` (Auth 08) |
| Usuário, vínculo ou empresa desativados depois do login | `401 ACCESS_TOKEN_INVALID` (D2) |
| Campo desconhecido no corpo (ex.: `email`, `role`) | `422` (`extra="forbid"`) |

## 5. Schemas

```python
class MyCompanyOut(BaseModel):
    id: uuid.UUID
    display_name: str


class MyTermsOut(BaseModel):
    version: str | None
    accepted_at: datetime | None


class MyAccountOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    joined_at: datetime
    company: MyCompanyOut
    terms: MyTermsOut


class UpdateMyProfileRequest(BaseModel):
    """Both keys required: the screen sends the whole form, and phone null clears it."""

    model_config = ConfigDict(extra="forbid")

    name: PersonName
    phone: BRPhone | None

    _blank_phone = field_validator("phone", mode="before")(blank_to_none)
```

## 6. Especificação técnica

### 6.1. Repositório

`get_account` junta `users`, `company_members` e `companies` filtrando por `user_id` **e** `company_id` do contexto, com usuário, vínculo e empresa ativos. Com `for_update=True`, trava a linha do usuário (`FOR UPDATE OF users`). Devolve `(User, CompanyMember, Company) | None`.

### 6.2. `account.py`

```python
async def get_my_account(session: AsyncSession, ctx: SecurityContext) -> MyAccountOut:
    row = await repository.get_account(session, ctx.user_id, ctx.company_id)
    if row is None:
        raise access_token_invalid()  # D2
    return _to_out(*row)


async def update_my_profile(
    session: AsyncSession, ctx: SecurityContext, data: UpdateMyProfileRequest
) -> MyAccountOut:
    row = await repository.get_account(session, ctx.user_id, ctx.company_id, for_update=True)
    if row is None:
        raise access_token_invalid()
    user, member, company = row
    if (user.name, user.phone) != (data.name, data.phone):
        user.name, user.phone = data.name, data.phone
        await session.flush()
        logger.info("profile_updated", extra={"user_id": str(user.id)})  # ids only (decision 35)
    await session.commit()
    return _to_out(user, member, company)
```

- Sem mudança real, não escreve nem registra log.
- Log no `logs/auth.log` (logger do módulo, `core/logging.py`), só com ids, como no `team`.

## 7. Decisões desta spec

- **D1. Rotas no `auth`, não no `settings`.** Usuário, e-mail e telefone são do `auth` (fronteiras no `README.md` do `settings`). O `settings` só mostra as telas.
- **D2. Conta desativada depois do login responde `401 ACCESS_TOKEN_INVALID`.** O frontend já trata `401` tentando o refresh, que falha e leva ao login (Auth 09/12). Não há código novo para a tela tratar.
- **D3. Edição por substituição** das duas chaves, igual ao `PATCH` de membro (Team 03).
- **D4. Edição do próprio nome não passa pelo `team`.** O admin continua editando os outros pela Equipe, e cada pessoa edita a si mesma aqui.

## 8. Ajustes em outras specs

- Nenhum. O `team` segue com o "Editar dados" do admin (Team 03).

## 9. Critérios de aceite

- [ ] `GET` e `PATCH /api/v1/auth/me` conforme o §4 para os três cargos.
- [ ] O `PATCH` sem mudança não escreve (o `updated_at` não muda) e não registra log.
- [ ] Nada de outra empresa ou de outro usuário é lido ou escrito: o filtro usa o `user_id` e o `company_id` do contexto.
- [ ] `Cache-Control: no-store` nas duas respostas (prefixo `/api/v1/auth`).
- [ ] Suíte completa do backend passando (`TEST_DB=local uv run pytest`).

## 10. Casos de teste

**`tests/modules/auth/test_my_account.py`**
1. `GET` como admin: `200` com perfil, cargo, data de entrada, empresa (`display_name`) e termos.
2. `GET` como estoquista e como cozinheiro: `200` com o cargo de cada um.
3. Empresa sem nome fantasia: `company.display_name` é a razão social.
4. Usuário sem aceite registrado: `terms.version` e `terms.accepted_at` são `null`.
5. `GET` sem token: `401 ACCESS_TOKEN_INVALID`.
6. `GET` com vínculo desativado depois do login (token ainda válido): `401 ACCESS_TOKEN_INVALID`.
7. `GET` com empresa inativa: `401 ACCESS_TOKEN_INVALID`.
8. `PATCH` muda nome e telefone (`"(11) 98765-4321"` → `"11987654321"`) e devolve o corpo alterado.
9. `PATCH` com `phone` `null`, `""` e `"   "` limpa o telefone.
10. `PATCH` com nome de 2 caracteres: `422` no campo `name`.
11. `PATCH` com telefone inválido: `422` no campo `phone`, com "Telefone inválido. Informe DDD e número.".
12. `PATCH` sem a chave `phone`: `422` (as duas chaves são obrigatórias).
13. `PATCH` com `email` ou `role` no corpo: `422`, e nada muda.
14. `PATCH` sem mudança: não altera o `updated_at` e não registra `profile_updated`.
15. Isolamento: dois usuários de empresas diferentes; o `PATCH` de um não altera o outro, e o log `profile_updated` traz só o `user_id`, sem nome nem telefone.
