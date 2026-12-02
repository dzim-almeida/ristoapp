# Team 03 — Ciclo de vida do membro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Team 01, Auth 13 |
| Bloqueia     | Team 04, Team 05 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 3, 4, 10, 11, 12, 13, 15 e §3.2; [preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4 |

> **Revisão 1 (2026-10-01) — implementação:** (1) **§6.4 decidida pelo usuário:** o membro é travado antes do hash (`_load_target` antes do `reset_temporary_password`). (2) **Refresh depois da desativação (caso 15), decisão do usuário:** a desativação revoga os refresh tokens, e o `/auth/refresh` tratava esse token revogado como corrida entre abas (`409 REFRESH_RACE` nos primeiros 30 s) ou como roubo (alarme `refresh_token_reuse_detected`). Agora, um token revogado cujo usuário, vínculo ou empresa não estão mais ativos responde `401 SESSION_INVALID` direto. Mudança no `auth/service.py`, fora dos arquivos afetados, registrada como Revisão 4 da Spec 06, com teste em `test_refresh.py`. (3) O caso "admin não se exclui" tem teste próprio em `test_member_password_delete.py`. (4) Os casos 08 e 16 gravam um `updated_at` no passado antes da requisição, porque dentro da transação do teste o `now()` é constante. (5) Os casos 43 a 45 foram provados sem o `FOR UPDATE` do `lock_active_admins`: os três falham.

> **Revisão 2 (2026-12-01):** [Auth 18](../../auth/completed/SPEC-18-COMPANY-PROFILE-AUTH.md) D5: o helper `_blank_to_none` do `team/schema.py` foi para o `core` (`blank_to_none` em `core/validators/types.py`), e o `team` passa a importá-lo de lá. Comportamento igual.

> **Revisão 3 (2026-12-02):** [Auth 21](../../auth/completed/SPEC-21-PASSWORD-SESSIONS-AUTH.md): as revogações do `team` gravam o motivo (`member_access` na desativação e no encerramento das sessões, `temporary_password` na nova senha provisória), sem mudar o comportamento.

---

## 1. Objetivo

Dar ao admin as ações do menu `⋮` de cada linha da tela de equipe:

| Ação | Rota |
|------|------|
| Trocar o cargo | `PATCH /api/v1/team/members/{member_id}/role` |
| Ativar ou desativar o acesso | `PATCH /api/v1/team/members/{member_id}/status` |
| Editar nome e telefone | `PATCH /api/v1/team/members/{member_id}` |
| Gerar nova senha provisória | `POST /api/v1/team/members/{member_id}/temporary-password` |
| Excluir quem ainda não fez o primeiro acesso | `DELETE /api/v1/team/members/{member_id}` |

Com três proteções: o admin não mexe no próprio acesso, a empresa nunca fica sem admin ativo e um membro de outra empresa é sempre "não encontrado".

## 2. Escopo

**Dentro do escopo**
- As cinco rotas, os schemas e os erros `MEMBER_NOT_FOUND`, `CANNOT_MODIFY_SELF`, `LAST_ADMIN_CANNOT_BE_REMOVED` e `MEMBER_ALREADY_VERIFIED`.
- Regra do último admin com lock e teste de concorrência real (decisão 10).

**Fora do escopo**
- Telas e diálogos de confirmação (Team 04 e Team 05).
- Troca do e-mail do funcionário (o e-mail é o login; decisão 12).
- "Remover da equipe" liberando o e-mail de ex-funcionário ([preocupações](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §3, ainda em discussão).
- Avisar o funcionário de que a senha foi redefinida ([preocupações](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4, solução B, ainda em discussão). O `issued_by` já é gravado pela Auth 13.
- Corte imediato do access token ao desativar (decisão 3, limitação conhecida).

---

## 3. Arquivos afetados

```
backend/src/modules/team/
├── errors.py                 # ALTERAR — member_not_found, cannot_modify_self, last_admin_cannot_be_removed, member_already_verified
├── schema.py                 # ALTERAR — UpdateRoleRequest, UpdateStatusRequest, UpdateProfileRequest, IssuedPasswordOut (§5)
├── service.py                # ALTERAR — change_role, change_status, update_profile, reset_password, delete_member (§6)
└── router.py                 # ALTERAR — as cinco rotas (§6.6)
backend/tests/modules/team/
├── test_member_role_status.py      # CRIAR
├── test_member_profile.py          # CRIAR
├── test_member_password_delete.py  # CRIAR
└── test_last_admin_concurrency.py  # CRIAR
```

Nenhum arquivo do `auth` muda: tudo vem do contrato da Auth 13.

---

## 4. Contrato da API

Mesmas regras da Team 01: admin obrigatório (`401`/`403`), empresa do token, `Cache-Control: no-store`. `member_id` que não é UUID: `422 VALIDATION_ERROR`.

### 4.1. Respostas de sucesso

| Rota | Status | Corpo |
|------|--------|-------|
| `PATCH …/role`, `PATCH …/status`, `PATCH …/{member_id}` | `200` | `SuccessResponse[TeamMemberOut]`, o membro atualizado no formato da lista (Team 01 §4.1) |
| `POST …/temporary-password` | `200` | `SuccessResponse[IssuedPasswordOut]`: `{ "member": TeamMemberOut, "temporary_password": "K7QM-9XRT-4HWZ" }`, igual ao cadastro (Team 02 §4.2) |
| `DELETE …/{member_id}` | `204` | Sem corpo |

### 4.2. Corpos

```json
// PATCH /members/{member_id}/role
{ "role": "stockist" }

// PATCH /members/{member_id}/status
{ "is_active": false }

// PATCH /members/{member_id}
{ "name": "Fernanda Santos Lima", "phone": "(11) 98452-9011" }
```

- `role`: `admin` \| `stockist` \| `cook`.
- `is_active`: `bool`.
- Edição: **os dois campos são obrigatórios** e substituem os valores atuais. `phone: null` apaga o telefone. Assim a tela manda o formulário inteiro, sem regra de "campo ausente versus nulo".
- Todos com `extra="forbid"`. O `POST …/temporary-password` e o `DELETE` não têm corpo.

### 4.3. Erros

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `404` | `MEMBER_NOT_FOUND` | O membro não existe **ou** é de outra empresa | "Colaborador não encontrado." |
| `403` | `CANNOT_MODIFY_SELF` | O admin tenta trocar o próprio cargo, desativar a si mesmo, gerar senha para si ou se excluir | "Você não pode alterar o próprio acesso. Peça a outro administrador." |
| `409` | `LAST_ADMIN_CANNOT_BE_REMOVED` | A ação deixaria a empresa sem nenhum admin ativo | "A equipe precisa de pelo menos um administrador ativo." |
| `409` | `MEMBER_ALREADY_VERIFIED` | Exclusão de quem já fez o primeiro acesso | "Este colaborador já acessou o sistema e não pode ser excluído. Desative o acesso dele." |
| `422` | `VALIDATION_ERROR` | Corpo ou `member_id` inválidos | CORE-01 §4.4 |

**Ordem das checagens**, igual em todas as rotas: `404` → `403` → `409`. Um admin nunca descobre nada sobre um membro de outra empresa, nem se ele é admin.

### 4.4. Regras por ação

| Ação | Próprio admin | Último admin | Sessões do membro |
|------|---------------|--------------|-------------------|
| Trocar cargo | `403` | Vale ao tirar alguém de `admin` | **Não** revoga. O novo cargo vale no próximo refresh (decisão 4) |
| Desativar | `403` | Vale ao desativar um admin | Revoga as sessões dele **nesta empresa** (decisão 3) |
| Reativar | `403` | Não se aplica | Nenhuma sessão é criada; ele entra pelo login |
| Editar nome e telefone | **Permitido** (decisão 12) | Não se aplica | Não revoga. O nome novo aparece no token no próximo refresh |
| Nova senha provisória | `403` | Não se aplica | Revoga **todas** as sessões dele (Auth 13 §6.4) |
| Excluir pendente | `403` | Vale ao excluir um admin pendente | Apagadas junto com o usuário (cascade) |

---

## 5. Schemas — `team/schema.py`

```python
class UpdateRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: CompanyRole


class UpdateStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_active: bool


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: PersonName
    phone: BRPhone | None      # required key; null clears it ("" is treated as null, as in Team 02)


IssuedPasswordOut = CreatedMemberOut   # same shape as the Team 02 response
```

---

## 6. Especificação técnica

### 6.1. Lock e checagens comuns — `service.py`

```python
async def _load_target(
    session: AsyncSession, ctx: SecurityContext, member_id: uuid.UUID, *, lock_admins: bool,
) -> tuple[auth.MemberInfo, list[uuid.UUID]]:
    # Same lock order in every action: admins of the company first, then the member.
    admins = await auth.lock_active_admins(session, company_id=ctx.company_id) if lock_admins else []
    member = await auth.get_member(session, company_id=ctx.company_id, member_id=member_id, for_update=True)
    if member is None:
        raise member_not_found()
    return member, admins


def _forbid_self(ctx: SecurityContext, member: auth.MemberInfo) -> None:
    if member.user_id == ctx.user_id:
        raise cannot_modify_self()


def _guard_last_admin(member: auth.MemberInfo, admins: list[uuid.UUID]) -> None:
    removes_admin = member.member_id in admins
    if removes_admin and len(admins) <= 1:
        raise last_admin_cannot_be_removed()
```

| Ponto | Regra |
|-------|-------|
| **Ordem dos locks** | Sempre os vínculos admin ativos da empresa primeiro (`lock_active_admins`), depois o membro (`get_member(..., for_update=True)`). Ordem fixa evita deadlock entre duas ações simultâneas |
| **Por que travar todos os admins** | Dois admins, A e B, tiram o cargo um do outro ao mesmo tempo. Sem o lock, cada transação vê "há 2 admins" e as duas passam: a empresa fica sem admin. Com o lock, a segunda espera a primeira e vê só 1 (decisão 10) |
| **"Admin ativo"** | Vínculo com `role = admin` e `is_active = true`, pendente ou não (mesma definição do resumo, decisão 20) |
| **Por que a regra ainda importa com o bloqueio de autoedição** | O `SecurityContext` vem do JWT (Spec 08 §4.1). Um admin rebaixado continua com um token de admin por até 15 minutos e pode agir nesse intervalo. O lock + a contagem no banco cobrem esse caso |
| **`_forbid_self`** | Compara `user_id`, não `member_id`: o token tem o `user_id` (`ctx.user_id`) |

Ações que não precisam do lock de admins (editar e gerar senha) chamam `_load_target(..., lock_admins=False)`.

### 6.2. `change_role()` e `change_status()`

```python
async def change_role(session, ctx, member_id, data: UpdateRoleRequest) -> TeamMemberOut:
    member, admins = await _load_target(session, ctx, member_id, lock_admins=True)
    _forbid_self(ctx, member)
    if member.role == data.role:
        return to_member_out(member)                     # idempotent, no write
    if member.role == CompanyRole.ADMIN:
        _guard_last_admin(member, admins)
    updated = await auth.update_member_role(session, company_id=ctx.company_id, member_id=member_id, role=data.role)
    await session.commit()
    logger.info("team_member_role_changed", extra={...})  # ids, old and new role
    return to_member_out(updated)


async def change_status(session, ctx, member_id, data: UpdateStatusRequest) -> TeamMemberOut:
    member, admins = await _load_target(session, ctx, member_id, lock_admins=True)
    _forbid_self(ctx, member)
    if member.is_active == data.is_active:
        return to_member_out(member)                     # idempotent, no write, no revoke
    if not data.is_active:
        _guard_last_admin(member, admins)
    updated = await auth.set_member_active(
        session, company_id=ctx.company_id, member_id=member_id, is_active=data.is_active,
    )                                                    # revokes sessions when deactivating (Auth 13)
    await session.commit()
    logger.info("team_member_status_changed", extra={...})
    return to_member_out(updated)
```

- **Idempotência:** pedir o cargo ou o status que o membro já tem responde `200` sem escrever nada. Desativar alguém já inativo não revoga sessões de novo.
- Promover alguém a admin nunca esbarra na regra do último admin.
- Rebaixar ou desativar um admin **inativo** não esbarra na regra: ele não está entre os admins ativos.

### 6.3. `update_profile()`

```python
async def update_profile(session, ctx, member_id, data: UpdateProfileRequest) -> TeamMemberOut:
    await _load_target(session, ctx, member_id, lock_admins=False)
    updated = await auth.update_member_profile(
        session, company_id=ctx.company_id, member_id=member_id, name=data.name, phone=data.phone,
    )
    await session.commit()
    return to_member_out(updated)
```

- Vale também para o próprio admin (decisão 12). Não há risco de se trancar para fora.
- O nome no JWT (`name`, Spec 03 §6) muda no próximo refresh, como o cargo.
- Log `team_member_profile_updated` só com ids. Nunca nome nem telefone.

### 6.4. `reset_password()`

```python
async def reset_password(session, ctx, member_id) -> IssuedPasswordOut:
    member, _ = await _load_target(session, ctx, member_id, lock_admins=False)
    _forbid_self(ctx, member)
    issued = await auth.reset_temporary_password(
        session, company_id=ctx.company_id, member_id=member_id, issued_by=ctx.user_id,
    )
    await session.commit()
    logger.info("team_member_password_reset", extra={...})   # ids only, never the password
    return IssuedPasswordOut(member=to_member_out(issued.member), temporary_password=issued.temporary_password)
```

- Vale para qualquer membro da empresa, pendente ou verificado, ativo ou inativo, menos o próprio admin (decisão 15).
- O membro volta para `pending`, ganha 7 dias de validade e perde todas as sessões (Auth 13 §6.4). Um token de etapa emitido antes deixa de valer (Auth 14 §6.3).
- A senha anterior, provisória ou definitiva, deixa de funcionar.
- **Lock do membro antes do hash:** `_load_target` trava a linha, e o `reset_temporary_password` gera o hash depois disso. A Auth 13 diz para gerar o hash antes de travar; aqui a ordem se inverte porque o service precisa travar para checar o próprio admin. O custo é segurar a linha de **um** usuário por um Argon2 (dezenas de ms), sem afetar o resto da equipe. Alternativa: checar sem lock e deixar a Auth 13 travar. Fica a critério da revisão.

### 6.5. `delete_member()`

```python
async def delete_member(session, ctx, member_id) -> None:
    member, admins = await _load_target(session, ctx, member_id, lock_admins=True)
    _forbid_self(ctx, member)
    if not member.must_change_password:
        raise member_already_verified()
    if member.role == CompanyRole.ADMIN:
        _guard_last_admin(member, admins)
    try:
        deleted = await auth.delete_pending_member(session, company_id=ctx.company_id, member_id=member_id)
    except auth.MemberAlreadyVerifiedError:
        raise member_already_verified() from None
    if not deleted:
        raise member_not_found()
    await session.commit()
    logger.info("team_member_deleted", extra={...})
```

- Só para pendentes (decisão 13). Quem já acessou é **desativado**, nunca excluído, porque pode ter registros de negócio (`ON DELETE RESTRICT`, Spec 08 I1).
- A checagem dupla (aqui e dentro da Auth 13, com a linha travada) cobre o funcionário que troca a senha no mesmo instante (acordo §3.2).
- Um pendente **inativo** também pode ser excluído.

### 6.6. Router

```python
@router.patch("/members/{member_id}/role", response_model=SuccessResponse[TeamMemberOut])
@router.patch("/members/{member_id}/status", response_model=SuccessResponse[TeamMemberOut])
@router.patch("/members/{member_id}", response_model=SuccessResponse[TeamMemberOut])
@router.post("/members/{member_id}/temporary-password", response_model=SuccessResponse[IssuedPasswordOut])
@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
```

- `member_id: uuid.UUID` no path; `ctx: AdminContext`; `db: AsyncSession = Depends(get_db)`. Cada rota chama **um** método do service.
- Declaradas **depois** de `/members/summary` (Team 01) e `/members/check-email` (Team 02).
- O nome provisório da rota de nova senha (acordo §4.1) fica fechado como `POST /members/{member_id}/temporary-password`.

### 6.7. Erros — `team/errors.py`

| Fábrica | Classe | `code` |
|---------|--------|--------|
| `member_not_found()` | `NotFoundError` | `MEMBER_NOT_FOUND` |
| `cannot_modify_self()` | `ForbiddenError` | `CANNOT_MODIFY_SELF` |
| `last_admin_cannot_be_removed()` | `ConflictError` | `LAST_ADMIN_CANNOT_BE_REMOVED` |
| `member_already_verified()` | `ConflictError` | `MEMBER_ALREADY_VERIFIED` |

Mensagens na §4.3. `field = null` em todos: não são erros de campo.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Lock dos admins ativos em toda ação que pode remover um admin, sempre antes do lock do membro | Fecha a corrida entre dois admins e evita deadlock |
| D2 | Admin pendente conta como admin ativo | Mesma definição do resumo e do Spec 13. O admin que age é sempre outro admin com sessão, então a empresa nunca fica só com pendentes por uma ação desta spec |
| D3 | Ações idempotentes respondem `200` sem escrever | Duplo clique e repetição de requisição não geram erro nem revogação dupla |
| D4 | Edição com os dois campos obrigatórios (substituição) | A tela manda o formulário inteiro; sem ambiguidade entre "não mudar" e "apagar" o telefone |
| D5 | O próprio admin pode editar o próprio nome e telefone | Decisão 12; não afeta o acesso |
| D6 | `404` antes de `403` e de `409` | Nenhuma informação sobre membros de outra empresa |
| D7 | Nova senha também para membro inativo | O admin pode preparar a volta de alguém antes de reativá-lo |

---

## 8. Critérios de aceite

- [x] As cinco rotas exigem admin e só alcançam membros da empresa do token; membro de outra empresa responde `404 MEMBER_NOT_FOUND` em todas, sem alterar nada.
- [x] O admin não troca o próprio cargo, não se desativa, não gera senha para si nem se exclui (`403 CANNOT_MODIFY_SELF`), mas edita o próprio nome e telefone.
- [x] Rebaixar ou desativar o único admin ativo responde `409 LAST_ADMIN_CANNOT_BE_REMOVED`.
- [x] Dois admins rebaixando um ao outro ao mesmo tempo: uma ação passa e a outra recebe `409`; a empresa termina com um admin ativo.
- [x] Trocar cargo não revoga sessões; desativar revoga as sessões do membro nesta empresa; reativar não cria sessão.
- [x] Repetir cargo ou status atual responde `200` sem escrever.
- [x] Editar substitui nome e telefone; `phone: null` apaga; e-mail não muda.
- [x] Nova senha devolve a senha uma vez, deixa o membro `pending`, invalida a senha anterior e revoga todas as sessões dele.
- [x] Exclusão apaga o pendente (usuário, vínculo e sessões) com `204`; com membro verificado responde `409 MEMBER_ALREADY_VERIFIED` e nada muda.
- [x] Nenhum log contém senha, nome, e-mail ou telefone.
- [x] Respostas com `Cache-Control: no-store`.

## 9. Casos de teste

Mesmo setup da Team 01. Duas empresas em todos os casos de isolamento. "Admin A" é quem faz a requisição.

### `tests/modules/team/test_member_role_status.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | As cinco rotas sem token e com estoquista | `401` / `403 FORBIDDEN_ROLE` |
| 02 | As cinco rotas com `member_id` de outra empresa | `404 MEMBER_NOT_FOUND`, nada muda |
| 03 | As cinco rotas com `member_id` inexistente | `404` |
| 04 | `member_id = "abc"` | `422` |
| 05 | Trocar cozinheiro para estoquista | `200`, `role = stockist` |
| 06 | Sessões do membro depois de 05 | Intactas |
| 07 | Refresh do membro depois de 05 | Token novo com `role = stockist` |
| 08 | Pedir o cargo atual | `200`, `updated_at` inalterado |
| 09 | Admin A troca o próprio cargo | `403 CANNOT_MODIFY_SELF` |
| 10 | Rebaixar o admin B com A e B admins | `200` |
| 11 | Rebaixar o único admin ativo (token de A ainda válido, A já rebaixado no banco) | `409 LAST_ADMIN_CANNOT_BE_REMOVED` |
| 12 | Rebaixar um admin inativo | `200` |
| 13 | Promover estoquista a admin | `200` |
| 14 | Desativar estoquista com 2 sessões nesta empresa | `200`, `status = inactive`, as 2 sessões revogadas |
| 15 | Refresh do membro depois de 14 | `401 SESSION_INVALID` |
| 16 | Desativar alguém já inativo | `200`, nenhuma escrita |
| 17 | Admin A se desativa | `403 CANNOT_MODIFY_SELF` |
| 18 | Desativar o único outro admin quando A já foi desativado no banco | `409 LAST_ADMIN_CANNOT_BE_REMOVED` |
| 19 | Reativar membro inativo | `200`, `status = active`, nenhum token criado |
| 20 | Reativar pendente inativo | `200`, `status = pending` |
| 21 | `{"is_active": "nao"}` e campo extra | `422` |

### `tests/modules/team/test_member_profile.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 22 | Editar nome e telefone | `200`, valores novos, e-mail igual |
| 23 | `phone: null` | `200`, `phone = null` |
| 24 | Sem a chave `phone` | `422`, `field = "phone"` |
| 25 | Admin A edita o próprio nome | `200` |
| 26 | Nome vazio / telefone inválido | `422` com o campo certo |
| 27 | Campo extra (`email`, `role`) | `422`, nada muda |
| 28 | Refresh do membro depois de 22 | Token novo com o nome novo |

### `tests/modules/team/test_member_password_delete.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 29 | Nova senha para membro verificado com sessões | `200`, `member.status = pending`, `temporary_password` no formato da Auth 13, sessões revogadas |
| 30 | Login com a senha antiga depois de 29 | `401 INVALID_CREDENTIALS` |
| 31 | Login com a senha nova depois de 29 | `200`, `next_step = "change_password"` |
| 32 | Nova senha para pendente | `200`, senha anterior deixa de funcionar, validade renovada |
| 33 | Nova senha para membro inativo | `200`, continua `inactive` |
| 34 | Admin A gera senha para si | `403 CANNOT_MODIFY_SELF` |
| 35 | Conferir `issued_by` depois de 29 | Admin A |
| 36 | Excluir pendente | `204`; usuário, vínculo e sessões apagados; some da lista e do resumo |
| 37 | Excluir verificado | `409 MEMBER_ALREADY_VERIFIED`, nada muda |
| 38 | Excluir pendente inativo | `204` |
| 39 | Excluir admin pendente com A admin ativo | `204` |
| 40 | E-mail do pendente excluído volta a ficar `available` no `check-email` | — |
| 41 | Logs capturados em 29 e 36 | Sem senha, nome, e-mail ou telefone |
| 42 | Headers de 29 e de um `404` | `Cache-Control: no-store` |

### `tests/modules/team/test_last_admin_concurrency.py`

Sessões reais com interleaving forçado (skill `tdd` §5.1). Provar cada teste removendo o lock e vendo-o falhar.

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 43 | Admins A e B rebaixam um ao outro ao mesmo tempo | Um `200` e um `409`; resta 1 admin ativo |
| 44 | A desativa B enquanto B desativa A | Um `200` e um `409`; resta 1 admin ativo |
| 45 | A rebaixa B enquanto B desativa A | Um `200` e um `409`; resta 1 admin ativo |
| 46 | Exclusão do pendente enquanto ele troca a senha (Auth 14) | Ou `204` e a troca responde `401 STEP_TOKEN_INVALID`, ou `409 MEMBER_ALREADY_VERIFIED` e a troca passa |
