# Team 03 — Ciclo de vida do membro

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Team 01, Auth 13 |
| Bloqueia     | Team 04, Team 05 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 3, 4, 10, 11, 12, 13, 15 e §3.2; [preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4 |

> **Revisão 4 (2027-01-02), sessões apagadas ([Auth 24](../../auth/completed/SPEC-24-SESSION-END-AUTH.md)):** desativar e gerar nova senha provisória **apagam** as sessões, em vez de revogar. O comportamento na tela e na API é o mesmo.

> **Revisão 1 (2026-10-01) — implementação:** (1) **§6.4 decidida pelo usuário:** o membro é travado antes do hash (`_load_target` antes do `reset_temporary_password`). (2) **Refresh depois da desativação (caso 15), decisão do usuário:** a desativação revoga os refresh tokens, e o `/auth/refresh` tratava esse token revogado como corrida entre abas (`409 REFRESH_RACE` nos primeiros 30 s) ou como roubo (alarme `refresh_token_reuse_detected`). Agora, um token revogado cujo usuário, vínculo ou empresa não estão mais ativos responde `401 SESSION_INVALID` direto. Mudança no `auth/service.py`, fora dos arquivos afetados, registrada como Revisão 4 da Spec 06, com teste em `test_refresh.py`. (3) O caso "admin não se exclui" tem teste próprio em `test_member_password_delete.py`. (4) Os casos 08 e 16 gravam um `updated_at` no passado antes da requisição, porque dentro da transação do teste o `now()` é constante. (5) Os casos 43 a 45 foram provados sem o `FOR UPDATE` do `lock_active_admins`: os três falham.

> **Revisão 2 (2026-12-25) — correção:** `must_change_password` não basta para saber se o membro nunca acessou, porque a nova senha provisória (§6.4) liga a marca de novo. A exclusão também recusa quem tem `terms_accepted_at` (gravado no primeiro acesso e nunca apagado), com o mesmo `409 MEMBER_ALREADY_VERIFIED`. A checagem fica no `delete_pending_member` (`auth/members.py`).

> **Revisão 3 (2027-01-02) — regras do dono ([Team 06](./SPEC-06-OWNER-RULES-TEAM.md), ADR-002):** mudam a §4.3, a §4.4 e a §6 desta spec. Só o dono altera um admin (`403 OWNER_ONLY_ACTION`), ninguém além dele altera o dono (`403 OWNER_PROTECTED`) e quem chama é conferido no banco (`403 FORBIDDEN_ROLE`). A ordem das checagens passou a ser a da Team 06 §5. Toda rota trava os admins antes do membro (o `lock_admins` saiu), e admin pendente ou com a conta desativada não conta como último admin (muda a D2). Os casos 11, 18 e 43 a 45 foram substituídos pelos casos 28 e 29 da Team 06.

---

## 1. Objetivo

Dar ao admin as ações do menu `⋮` de cada linha da tela de equipe, com três proteções: o admin não mexe no próprio acesso, a empresa nunca fica sem admin ativo, membro de outra empresa é sempre "não encontrado".

| Ação | Rota |
|------|------|
| Trocar o cargo | `PATCH /api/v1/team/members/{member_id}/role` |
| Ativar ou desativar o acesso | `PATCH /api/v1/team/members/{member_id}/status` |
| Editar nome e telefone | `PATCH /api/v1/team/members/{member_id}` |
| Gerar nova senha provisória | `POST /api/v1/team/members/{member_id}/temporary-password` |
| Excluir quem ainda não fez o primeiro acesso | `DELETE /api/v1/team/members/{member_id}` |

## 2. Escopo

- **Dentro:** as cinco rotas, os schemas, os erros `MEMBER_NOT_FOUND`, `CANNOT_MODIFY_SELF`, `LAST_ADMIN_CANNOT_BE_REMOVED`, `MEMBER_ALREADY_VERIFIED`; regra do último admin com lock e teste de concorrência real (decisão 10).
- **Fora:** telas e confirmações (Team 04 e 05); troca do e-mail (é o login; decisão 12); "Remover da equipe" liberando o e-mail de ex-funcionário ([preocupações](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §3, em discussão); avisar o funcionário da redefinição (preocupações §4, solução B, em discussão; o `issued_by` já é gravado pela Auth 13); corte imediato do access token ao desativar (decisão 3, limitação conhecida).

## 3. Arquivos afetados

```
backend/src/modules/team/errors.py    # ALTERAR — member_not_found, cannot_modify_self, last_admin_cannot_be_removed, member_already_verified
backend/src/modules/team/schema.py    # ALTERAR — UpdateRoleRequest, UpdateStatusRequest, UpdateProfileRequest, IssuedPasswordOut (§5)
backend/src/modules/team/service.py   # ALTERAR — change_role, change_status, update_profile, reset_password, delete_member (§6)
backend/src/modules/team/router.py    # ALTERAR — as cinco rotas (§6.6)
backend/tests/modules/team/{test_member_role_status,test_member_profile,test_member_password_delete,test_last_admin_concurrency}.py   # CRIAR
```

Nenhum arquivo do `auth` muda: tudo vem do contrato da Auth 13.

## 4. Contrato da API

Regras da Team 01: admin obrigatório (`401`/`403`), empresa do token, `Cache-Control: no-store`. `member_id` não UUID: `422 VALIDATION_ERROR`.

### 4.1. Respostas de sucesso

| Rota | Status | Corpo |
|------|--------|-------|
| `PATCH …/role`, `PATCH …/status`, `PATCH …/{member_id}` | `200` | `SuccessResponse[TeamMemberOut]` (formato da lista, Team 01 §4.1) |
| `POST …/temporary-password` | `200` | `SuccessResponse[IssuedPasswordOut]`: `{ "member": TeamMemberOut, "temporary_password": "K7QM-9XRT-4HWZ" }` (igual ao cadastro, Team 02 §4.2) |
| `DELETE …/{member_id}` | `204` | Sem corpo |

### 4.2. Corpos

- `PATCH …/role`: `{ "role": "admin" | "stockist" | "cook" }`.
- `PATCH …/status`: `{ "is_active": bool }`.
- `PATCH …/{member_id}`: `{ "name": "...", "phone": "(11) 98452-9011" }` — **os dois campos obrigatórios**, substituem os atuais; `phone: null` apaga (a tela manda o formulário inteiro, sem ambiguidade "ausente × nulo").
- Todos com `extra="forbid"`. `POST …/temporary-password` e `DELETE` não têm corpo.

### 4.3. Erros

| Status | `code` | Quando | Mensagem |
|--------|--------|--------|----------|
| `404` | `MEMBER_NOT_FOUND` | O membro não existe **ou** é de outra empresa | "Colaborador não encontrado." |
| `403` | `CANNOT_MODIFY_SELF` | O admin tenta trocar o próprio cargo, desativar a si mesmo, gerar senha para si ou se excluir | "Você não pode alterar o próprio acesso. Peça a outro administrador." |
| `409` | `LAST_ADMIN_CANNOT_BE_REMOVED` | A ação deixaria a empresa sem admin ativo | "A equipe precisa de pelo menos um administrador ativo." |
| `409` | `MEMBER_ALREADY_VERIFIED` | Exclusão de quem já fez o primeiro acesso | "Este colaborador já acessou o sistema e não pode ser excluído. Desative o acesso dele." |
| `422` | `VALIDATION_ERROR` | Corpo ou `member_id` inválidos | CORE-01 §4.4 |

**Ordem das checagens** em todas as rotas: `404` → `403` → `409` (nada se descobre sobre membro de outra empresa, nem se é admin).

### 4.4. Regras por ação

| Ação | Próprio admin | Último admin | Sessões do membro |
|------|---------------|--------------|-------------------|
| Trocar cargo | `403` | Vale ao tirar alguém de `admin` | **Não** revoga; novo cargo vale no próximo refresh (decisão 4) |
| Desativar | `403` | Vale ao desativar um admin | Revoga as sessões dele **nesta empresa** (decisão 3) |
| Reativar | `403` | Não se aplica | Nenhuma sessão criada; ele entra pelo login |
| Editar nome e telefone | **Permitido** (decisão 12) | Não se aplica | Não revoga; nome novo no token no próximo refresh |
| Nova senha provisória | `403` | Não se aplica | Revoga **todas** as sessões dele (Auth 13 §6.4) |
| Excluir pendente | `403` | Vale ao excluir um admin pendente | Apagadas junto com o usuário (cascade) |

## 5. Schemas — `team/schema.py`

`UpdateRoleRequest(role: CompanyRole)`, `UpdateStatusRequest(is_active: bool)`, `UpdateProfileRequest(name: PersonName, phone: BRPhone | None)` (chave obrigatória; `""` vira `null`, como na Team 02), todos `extra="forbid"`; `IssuedPasswordOut = CreatedMemberOut`.

## 6. Especificação técnica

### 6.1. Lock e checagens comuns — `service.py`

- `_load_target(session, ctx, member_id, *, lock_admins)`: se `lock_admins`, `auth.lock_active_admins(session, company_id=...)` primeiro; depois `auth.get_member(..., for_update=True)`; ausente → `member_not_found()`. Devolve `(member, admins)`.
- `_forbid_self(ctx, member)`: compara `user_id` (o token tem `ctx.user_id`), não `member_id` → `cannot_modify_self()`.
- `_guard_last_admin(member, admins)`: se `member.member_id in admins` e `len(admins) <= 1` → `last_admin_cannot_be_removed()`.

| Ponto | Regra |
|-------|-------|
| **Ordem dos locks** | Sempre admins ativos da empresa primeiro, depois o membro; ordem fixa evita deadlock |
| **Por que travar todos os admins** | Dois admins tiram o cargo um do outro ao mesmo tempo: sem lock, cada transação vê "há 2 admins" e a empresa fica sem admin. Com lock, a segunda espera e vê só 1 (decisão 10) |
| **"Admin ativo"** | `role = admin` e `is_active = true`, pendente ou não (mesma definição do resumo, decisão 20) |
| **Por que a regra importa com o bloqueio de autoedição** | O `SecurityContext` vem do JWT (Spec 08 §4.1): admin rebaixado mantém token de admin por até 15 min. Lock + contagem no banco cobrem esse caso |

Editar e gerar senha usam `_load_target(..., lock_admins=False)`.

### 6.2. `change_role()` e `change_status()`

Ambas: `_load_target(lock_admins=True)` → `_forbid_self` → se o valor pedido já é o atual, devolve o membro sem escrever (idempotente) → se o membro é `admin` (cargo) ou está sendo desativado, `_guard_last_admin` → `auth.update_member_role` / `auth.set_member_active` (revoga sessões ao desativar, Auth 13) → `commit` → log `team_member_role_changed` / `team_member_status_changed` (ids; cargo antigo e novo).

- **Idempotência:** pedir cargo ou status atual responde `200` sem escrever; desativar quem já está inativo não revoga de novo.
- Promover a admin nunca esbarra no último admin. Rebaixar ou desativar admin **inativo** também não (não está entre os admins ativos).

### 6.3. `update_profile()`

`_load_target(lock_admins=False)` → `auth.update_member_profile(name, phone)` → `commit`. Vale também para o próprio admin (decisão 12; sem risco de se trancar para fora). Nome no JWT muda no próximo refresh. Log `team_member_profile_updated` só com ids, nunca nome nem telefone.

### 6.4. `reset_password()`

`_load_target(lock_admins=False)` → `_forbid_self` → `auth.reset_temporary_password(company_id, member_id, issued_by=ctx.user_id)` → `commit` → log `team_member_password_reset` (só ids) → `IssuedPasswordOut`.

- Vale para qualquer membro (pendente ou verificado, ativo ou inativo), menos o próprio admin (decisão 15). O membro volta a `pending`, ganha 7 dias e perde todas as sessões (Auth 13 §6.4); token de etapa anterior deixa de valer (Auth 14 §6.3); a senha anterior deixa de funcionar.
- **Lock do membro antes do hash:** `_load_target` trava a linha e o `reset_temporary_password` gera o hash depois. A Auth 13 diz para gerar o hash antes de travar; aqui inverte porque o service precisa travar para checar o próprio admin. Custo: segurar a linha de **um** usuário por um Argon2 (dezenas de ms). Alternativa: checar sem lock e deixar a Auth 13 travar. Fica a critério da revisão.

### 6.5. `delete_member()`

`_load_target(lock_admins=True)` → `_forbid_self` → se `not member.must_change_password`, `member_already_verified()` → se admin, `_guard_last_admin` → `auth.delete_pending_member` (`MemberAlreadyVerifiedError` → `member_already_verified()`; retorno falso → `member_not_found()`) → `commit` → log `team_member_deleted`.

- Só para pendentes (decisão 13). Quem já acessou é **desativado**, nunca excluído (pode ter registros de negócio, `ON DELETE RESTRICT`, Spec 08 I1).
- A checagem dupla (aqui e na Auth 13, com a linha travada) cobre o funcionário que troca a senha no mesmo instante (acordo §3.2). Pendente **inativo** também pode ser excluído.

### 6.6. Router

- `PATCH /members/{member_id}/role`, `PATCH /members/{member_id}/status`, `PATCH /members/{member_id}` (`SuccessResponse[TeamMemberOut]`), `POST /members/{member_id}/temporary-password` (`SuccessResponse[IssuedPasswordOut]`), `DELETE /members/{member_id}` (`204`). `member_id: uuid.UUID`, `ctx: AdminContext`, `db = Depends(get_db)`; cada rota chama **um** método do service. Declaradas **depois** de `/members/summary` (Team 01) e `/members/check-email` (Team 02). O nome da rota de nova senha (acordo §4.1) fica fechado como `POST /members/{member_id}/temporary-password`.
### 6.7. Erros — `team/errors.py`

`member_not_found()` → `NotFoundError`; `cannot_modify_self()` → `ForbiddenError`; `last_admin_cannot_be_removed()` e `member_already_verified()` → `ConflictError`. Códigos e mensagens na §4.3. `field = null` em todos: não são erros de campo.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Lock dos admins ativos em toda ação que pode remover um admin, antes do lock do membro | Fecha a corrida entre dois admins e evita deadlock |
| D2 | Admin pendente conta como admin ativo | Mesma definição do resumo e da Spec 13; o admin que age é sempre outro admin com sessão, então a empresa nunca fica só com pendentes por uma ação desta spec |
| D3 | Ações idempotentes respondem `200` sem escrever | Duplo clique e repetição não geram erro nem revogação dupla |
| D4 | Edição com os dois campos obrigatórios (substituição) | Sem ambiguidade entre "não mudar" e "apagar" o telefone |
| D5 | O próprio admin edita o próprio nome e telefone | Decisão 12; não afeta o acesso |
| D6 | `404` antes de `403` e de `409` | Nenhuma informação sobre membros de outra empresa |
| D7 | Nova senha também para membro inativo | O admin prepara a volta de alguém antes de reativá-lo |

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
