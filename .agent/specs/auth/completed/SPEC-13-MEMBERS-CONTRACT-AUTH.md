# Spec 13 — Contrato de membros

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Specs 01 a 08 |
| Bloqueia     | Spec 14, Team 01, Team 02, Team 03 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 1, 2, 3, 9, 12, 13, 15, 16, 29; [preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4 |

> **Revisão 2 (2027-01-02), sessões apagadas ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** `set_member_active(False)` e `revoke_member_sessions` **apagam** as sessões do usuário naquela empresa; `reset_temporary_password` apaga todas. Onde esta spec diz “revoga”, as linhas de `refresh_tokens` deixam de existir (casos 28 e 31). `revoke_member_sessions` trava o usuário antes do `DELETE`.

> **Revisão 1 (2026-10-01) — implementação:** (1) implementação em `members.py`, com o `public.py` só reexportando (opção recomendada na §3). (2) A `uq_company_members_user_id` tornou impossíveis três testes existentes que esta spec não listava: o caso 10 da Spec 02 (dois vínculos aceitos) foi invertido e virou o caso 05 desta spec; os casos 13 e 14 da Spec 05 (vínculo mais antigo) continuam rodando com a fixture `multi_company`, que remove a constraint dentro da transação do teste; por isso o critério "login continua passando sem mudança" vale com essa ressalva. Decisão do usuário. (3) Funções internas novas no repository: `get_email_company_link`, `get_member`, `list_members`, `count_active_members_by_role`, `lock_active_admins`, `revoke_company_user_tokens` e `delete_user`.

## 1. Objetivo

Preparar o `auth` para o módulo `team` cadastrar e gerenciar funcionários **sem tocar em credenciais nem em models do `auth`**: (1) colunas de senha provisória em `users` e a regra "um funcionário, uma empresa" no banco; (2) geração da senha provisória; (3) funções do `public.py` que o `team` vai chamar. Nenhum endpoint novo; nenhuma mudança de comportamento em cadastro, login, refresh ou logout.

## 2. Escopo

**Dentro:** colunas `must_change_password`, `temporary_password_expires_at`, `temporary_password_issued_at` e `temporary_password_issued_by` em `users`, com constraints; `UNIQUE(user_id)` em `company_members` (`uq_company_members_user_id`); migração com conferência prévia de duplicados; `generate_temporary_password()` e validade de 7 dias; funções e DTOs do `public.py` para o `team` (§6); atualização do teste de arquitetura e da regra de backend com a nova superfície; correção do contrato do `/auth/refresh` no `docs/auth/README.md` (§8).

**Fora:** login com etapa de troca de senha, `/auth/change-password`, recusa de senha provisória vencida (Spec 14); endpoints `/api/v1/team/*`, regras do último admin e da autoedição, códigos de erro HTTP do `team` (Team 01 a 03); aparelho da cozinha com PIN, login sem e-mail, liberação do e-mail de ex-funcionário ([preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §1 a §3).

**Janela entre esta spec e a Spec 14:** um usuário com `must_change_password = true` ainda entraria pelo login atual; na prática não acontece (ninguém cria esse usuário antes da Team 02, que depende da Spec 14 pela ordem do acordo).

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `backend/src/modules/auth/public.py` | alterar (DTOs, exceções e funções de membros, §6) |
| `backend/src/modules/auth/members.py` | criar (implementação das funções do contrato, §6.4) |
| `backend/src/modules/auth/constants.py` | alterar (`TEMPORARY_PASSWORD_TTL_DAYS` e alfabeto, §5) |
| `backend/src/modules/auth/security/password.py` | alterar (`generate_temporary_password()`, §5) |
| `backend/src/modules/auth/database/model.py` | alterar (colunas e constraints, §4) |
| `backend/src/modules/auth/database/repository.py` | alterar (consultas de membros, §6.5) |
| `backend/alembic/versions/<rev>_auth_add_member_onboarding.py` | criar (§4.3) |
| `backend/tests/test_architecture.py` | alterar (nova superfície do contrato) |
| `backend/tests/modules/auth/test_models.py` | alterar (constraints novas) |
| `backend/tests/modules/auth/test_temporary_password.py`, `test_members_contract.py` | criar |
| `docs/auth/README.md` | alterar (contrato do `/auth/refresh`, §8) |
| `rules/backend-architecture.md` | alterar (§4, lista do contrato atual do `auth`) |

`members.py` separado: o `public.py` continua sendo só a vitrine (reexporta tipos e funções); a implementação fica no nível do `service.py`, porque não é caso de uso HTTP do `auth` e não faz `commit` (alternativa: escrever direto no `public.py`; a critério da revisão).

## 4. Banco de dados

### 4.1. `users` — novas colunas

| Coluna | Tipo | Nulo | Padrão | Significado |
|--------|------|------|--------|-------------|
| `must_change_password` | `boolean` | não | `false` | `true` enquanto o usuário não trocar a senha provisória |
| `temporary_password_expires_at` | `timestamptz` | sim | — | Validade da senha provisória atual; preenchida só com `must_change_password = true` |
| `temporary_password_issued_at` | `timestamptz` | sim | — | Quando a **última** senha provisória foi gerada; fica preenchida depois da troca, como histórico |
| `temporary_password_issued_by` | `uuid` (FK `users.id`, `ON DELETE SET NULL`) | sim | — | Admin que gerou a última senha provisória |

| Constraint | Regra | Motivo |
|------------|-------|--------|
| `ck_users_temporary_password_expiry` | `must_change_password = (temporary_password_expires_at IS NOT NULL)` | Sem senha provisória sem validade, nem validade sobrando após a troca |
| `ck_users_temporary_password_issued` | `NOT must_change_password OR temporary_password_issued_at IS NOT NULL` | Toda senha provisória pendente tem data de emissão |

Usuários existentes (admins do `/auth/register` e do seed) ficam com `must_change_password = false` e as outras três nulas. `issued_by` com `SET NULL`: admins costumam ser desativados, não excluídos (Spec 08 I1), mas a exclusão de pendente (Team 03) apaga usuários; com `SET NULL` o histórico não impede a exclusão. `issued_by` não é `AuditMixin` (esse é para tabelas de negócio com `created_by` obrigatório; aqui é opcional e só da senha provisória).

### 4.2. `company_members` — uma empresa por funcionário

`UniqueConstraint("user_id", name="uq_company_members_user_id")`. Regra da [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) §2.5: fecha a corrida entre dois cadastros e protege contra vínculo extra por qualquer outro caminho. A composta `uq_company_members_user_company` **continua** (redundante enquanto a nova existir; volta a ser a regra no multiempresa, ADR-001 §4.3: basta remover `uq_company_members_user_id`). A Spec 02 evitou esse nome por "confundir" com a composta; agora ele descreve exatamente a regra. O `UNIQUE` cria índice em `user_id` (acelera buscas por usuário).

### 4.3. Migração

Mensagem `auth: add member onboarding`; seguir a skill `migration`.
1. **Conferir duplicados antes do `UNIQUE`:** `DO $$ ... IF EXISTS (SELECT 1 FROM company_members GROUP BY user_id HAVING count(*) > 1) THEN RAISE EXCEPTION 'company_members has users with more than one membership; resolve them before applying uq_company_members_user_id (ADR-001)'; ...` (mensagem clara em vez de erro genérico de constraint, ex.: banco de dev com dados manuais).
2. `add_column` das quatro colunas; `must_change_password` com `server_default=sa.false()` (preenche as linhas existentes sem o processo de três passos).
3. FK `fk_users_temporary_password_issued_by_users` (`ON DELETE SET NULL`).
4. As duas `CheckConstraint`s e o `UniqueConstraint`.
5. `downgrade()` remove tudo na ordem inversa.

Validar num banco novo (a suíte já faz) **e** num banco já no head anterior (skill `migration` §2, regra 6).

## 5. Senha provisória — `security/password.py` e `constants.py`

`constants.py`: `TEMPORARY_PASSWORD_TTL_DAYS = 7`; `TEMPORARY_PASSWORD_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"` (sem `0/O`, `1/I/L`); `TEMPORARY_PASSWORD_GROUPS = 3`; `TEMPORARY_PASSWORD_GROUP_SIZE = 4`. `security/password.py`: `generate_temporary_password()` (3 grupos de 4 símbolos de `secrets.choice`, unidos por `-`, ex.: `K7QM-9XRT-4HWZ`) e `temporary_password_expires_at(now=None)` (`now` UTC + `TEMPORARY_PASSWORD_TTL_DAYS`).

| Regra | Detalhe |
|-------|---------|
| Fonte aleatória | Só `secrets` (nunca `random`) |
| Alfabeto | 31 símbolos: maiúsculas sem `I`, `L`, `O` e dígitos de 2 a 9 (legível em voz alta e no tablet) |
| Formato | 3 grupos de 4, separados por hífen: 14 caracteres; 12 × log2(31) ≈ **59 bits** |
| Hífens fazem parte da senha | O funcionário digita exatamente o que vê; sem normalização especial no login |
| Política de senha | 14 caracteres passa nas regras da Spec 03 §5.1 (8 a 128, não só espaços) |
| Hash | Mesmo `hash_password` (Argon2id, fora do event loop) |
| Validade | 7 dias; constante de código, não variável de ambiente; a recusa da senha vencida é da Spec 14 |
| Nunca em log | A senha em texto só existe na memória da requisição e na resposta ao admin; nenhum log, mensagem de erro ou `repr` de DTO a contém (§6.2) |

## 6. Contrato público para o `team`

### 6.1. Princípios

Valem as regras de `rules/backend-architecture.md` §4:
- **Nenhum model do ORM sai do `auth`:** as funções devolvem dataclasses congeladas.
- **Nenhuma função faz `commit`:** a transação é do service do `team`; nos pontos de corrida a função usa **savepoint** (`session.begin_nested()`), para a sessão continuar utilizável após um erro esperado.
- **Toda função com `member_id` também recebe `company_id`** e filtra pelos dois; membro de outra empresa é inexistente (`None`) e o `team` responde `404` (Spec 08 §5.2, Regra 3).
- **Sem regra de negócio do `team`:** último admin, autoedição e quem pode gerar senha são do `team`; o `auth` garante só credenciais, consistência das colunas e isolamento por empresa.
- **Sem conceitos HTTP:** erros esperados saem como exceções de domínio (§6.3); o `team` converte cada uma no seu `AppError`.

### 6.2. DTOs

- `MemberInfo` (`dataclass(frozen=True, slots=True)`): `member_id: UUID`, `user_id: UUID`, `name`, `email`, `phone: str | None`, `role: CompanyRole`, `is_active: bool` (`company_members.is_active`), `must_change_password: bool` (primeiro acesso pendente), `joined_at: datetime`.
- `IssuedTemporaryPassword` (congelado): `member: MemberInfo`, `temporary_password: str = field(repr=False)` (nunca em logs ou reprs; também impede a senha em traceback).
- `EmailStatus(StrEnum)`: `AVAILABLE = "available"`, `SAME_COMPANY = "same_company"`, `OTHER_COMPANY = "other_company"` (o `team` traduz para os valores da API dele: `available`, `already_member`, `email_in_use`, decisão 6).
- `MemberStatusFilter(StrEnum)`: `ACTIVE` (vínculo ativo, primeiro acesso feito), `PENDING` (vínculo ativo, `must_change_password = true`), `INACTIVE` (vínculo desativado). "Pendente" é derivado (`is_active` + `must_change_password`); membro pendente **desativado** entra em `INACTIVE`.
- `MemberFilters` (congelado): `role: CompanyRole | None`, `status: MemberStatusFilter | None`, `search: str | None` (todos `None` por padrão).

### 6.3. Exceções de domínio

`MemberContractError(Exception)` (base); `EmailAlreadyInUseError(MemberContractError)`: lançada por `create_member_user` quando o `INSERT` cai em `uq_users_email` (cadastro simultâneo); o `team` responde `409 EMAIL_ALREADY_REGISTERED` (decisão 14). `MemberAlreadyVerifiedError(MemberContractError)`: lançada por `delete_pending_member` quando o usuário já trocou a senha; o `team` responde `409 MEMBER_ALREADY_VERIFIED`.

### 6.4. Funções — `members.py`, reexportadas pelo `public.py`

| Função | O que faz | Usada em |
|--------|-----------|----------|
| `get_email_status(session, *, email, company_id) -> EmailStatus` | Procura o e-mail em `users` e, se existir, o vínculo | Team 02 |
| `create_member_user(session, *, company_id, name, email, phone, role, issued_by) -> IssuedTemporaryPassword` | Cria usuário + vínculo com senha provisória | Team 02 |
| `get_member(session, *, company_id, member_id, for_update=False) -> MemberInfo \| None` | Busca um membro da empresa | Team 03 |
| `list_members(session, *, company_id, filters, params) -> tuple[list[MemberInfo], int]` | Lista paginada com filtros e busca | Team 01 |
| `count_active_members_by_role(session, *, company_id) -> dict[CompanyRole, int]` | Contadores do resumo | Team 01 |
| `lock_active_admins(session, *, company_id) -> list[uuid.UUID]` | `SELECT ... FOR UPDATE` nos vínculos admin ativos; devolve os `member_id` | Team 03 (decisão 10) |
| `update_member_role(session, *, company_id, member_id, role) -> MemberInfo \| None` | Troca o cargo | Team 03 |
| `set_member_active(session, *, company_id, member_id, is_active) -> MemberInfo \| None` | Ativa ou desativa o vínculo; ao desativar, revoga as sessões | Team 03 |
| `update_member_profile(session, *, company_id, member_id, name, phone) -> MemberInfo \| None` | Admin edita nome e telefone | Team 03 (decisão 12) |
| `reset_temporary_password(session, *, company_id, member_id, issued_by) -> IssuedTemporaryPassword \| None` | Gera nova senha provisória e revoga todas as sessões | Team 03 (decisão 15) |
| `delete_pending_member(session, *, company_id, member_id) -> bool` | Exclui o usuário pendente | Team 03 (decisão 13) |
| `revoke_member_sessions(session, *, user_id, company_id) -> None` | Revoga os refresh tokens do usuário nessa empresa | Uso interno de `set_member_active`; exposta para casos futuros do `team` |

**`get_email_status`:** recebe o e-mail **já normalizado** (`NormalizedEmail` no schema do `team`; a `ck_users_email_lowercase` garante o banco em minúsculas). Uma consulta: `users` com `LEFT JOIN company_members`; sem usuário → `AVAILABLE`; vínculo com `company_id` → `SAME_COMPANY`; senão (outra empresa, ou usuário sem vínculo) → `OTHER_COMPANY`. Vínculo **inativo** na mesma empresa também é `SAME_COMPANY` (o e-mail continua ocupado).

**`create_member_user`:** `generate_temporary_password()`; `hash_password` **antes** de qualquer lock ou insert (Argon2 lento não deve segurar linha travada, como na Spec 04 §6.4); `async with session.begin_nested()`: `add_user(User(name, email, phone, password_hash, must_change_password=True, temporary_password_expires_at=<now+7d>, temporary_password_issued_at=now, temporary_password_issued_by=issued_by))` e `add_member(CompanyMember(user_id, company_id, role=role.value))`; `IntegrityError` com constraint `uq_users_email` → `EmailAlreadyInUseError` (`from None`, para a mensagem do Postgres com o e-mail não ir ao traceback); outras sobem. `terms_accepted_at`/`terms_version` ficam nulos (o aceite é na troca de senha, Spec 14, decisão 17; a `ck_users_terms_consistency` aceita os dois nulos). Violação de `uq_company_members_user_id` aqui é impossível (usuário recém-criado); se ocorrer, sobe como `500` (decisão 14). Devolve `IssuedTemporaryPassword`.

**`get_member` e `list_members`:** sempre `WHERE company_members.company_id = :company_id` (`get_member` também por `member_id`); `for_update=True` trava a linha do vínculo **e** a do usuário (`FOR UPDATE OF company_members, users`) para as operações da Team 03 que relêem e alteram. `list_members`: ordenação **ativos primeiro**, depois `joined_at` crescente e `company_members.id` de desempate (decisão 21); `search` em `users.name` e `users.email` com `ILIKE`, **escapando `%`, `_` e `\`** (`escape="\\"`); paginação com `PaginationParams.offset`/`page_size` (CORE-01); devolve `(itens, total)`.

**`set_member_active`:** atualiza `company_members.is_active` e, ao passar para `false`, chama `revoke_member_sessions` na mesma transação (decisão 3); reativar não cria nem restaura sessão (o funcionário entra pelo login).

**`update_member_profile`:** atualiza `users.name` e `users.phone` do dono do vínculo; o e-mail (login) não muda; com uma empresa por funcionário (ADR-001), a edição afeta só essa empresa.

**`reset_temporary_password`:** gera senha e hash **antes** de travar; depois `get_member(..., for_update=True)`, grava o hash novo, `must_change_password = true`, nova validade, `issued_at = now` e `issued_by`; revoga **todas** as sessões do usuário (`revoke_all_user_tokens`, Spec 06), não só as da empresa (quem perdeu a senha não deve continuar logado em lugar nenhum); vale para pendente ou verificado; quem pode pedir (todos, menos o próprio admin) é do `team` (decisão 15).

**`delete_pending_member`:** `get_member(..., for_update=True)`; sem membro → `False`; dentro do lock reconfere `must_change_password`: `false` → `MemberAlreadyVerifiedError` (o usuário trocou a senha entre a tela e o clique); `DELETE FROM users WHERE id = :user_id` (o cascade da Spec 02 apaga vínculo e tokens); `RESTRICT` não atrapalha (um pendente nunca teve sessão normal, logo não criou registros de negócio; acordo §3.2).

**`revoke_member_sessions`:** `UPDATE refresh_tokens SET revoked_at = now(), updated_at = now() WHERE user_id = :u AND company_id = :c AND revoked_at IS NULL` (mesmo cuidado do `revoke_all_user_tokens`, Spec 06 §6.4).

### 6.5. Repository

Consultas e escritas acima ficam em `database/repository.py`, com o filtro de `company_id` lá dentro (regra de backend §2); `members.py` monta os DTOs e decide a ordem das operações; `add_user`, `add_member` e `revoke_all_user_tokens` são reaproveitadas.

### 6.6. Superfície do `public.py` depois desta spec

Existente: `SecurityContext`, `CurrentContext`, `AdminContext`, `get_security_context`, `require_roles`, `CompanyRole`. Nova (Spec 13): `MemberInfo`, `IssuedTemporaryPassword`, `EmailStatus`, `MemberStatusFilter`, `MemberFilters`, `MemberContractError`, `EmailAlreadyInUseError`, `MemberAlreadyVerifiedError`, `get_email_status`, `create_member_user`, `get_member`, `list_members`, `count_active_members_by_role`, `lock_active_admins`, `update_member_role`, `set_member_active`, `update_member_profile`, `reset_temporary_password`, `delete_pending_member`, `revoke_member_sessions`. `hash_password` e `generate_temporary_password` **não** entram no contrato (o `team` nunca manipula senha, decisão 2).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Quatro colunas em `users`, sem tabela nova | A senha provisória é estado da credencial, que é do `users`; tabela de histórico só com auditoria geral |
| D2 | `issued_at`/`issued_by` guardam só a **última** emissão | Responde "quem redefiniu a senha do João?" e alimenta o aviso ao funcionário, se aprovado (preocupações §4, solução B), sem tabela de histórico |
| D3 | `UNIQUE(user_id)` no banco, mantendo a composta | ADR-001 §2.5; volta ao multiempresa removendo uma constraint |
| D4 | Exceções de domínio no contrato, não `AppError` | O `auth` não decide o código HTTP do `team`; o `team` mantém os códigos no próprio `errors.py` |
| D5 | Savepoint (`begin_nested`) nos inserts com corrida | A sessão do `team` continua utilizável após `EmailAlreadyInUseError`, sem `rollback` da transação inteira |
| D6 | `reset_temporary_password` revoga **todas** as sessões | Redefinir a senha = "essa pessoa não deve continuar logada com a credencial antiga" |
| D7 | Senha com hífens e alfabeto sem ambíguos | Decisão 9; legível em voz alta e no tablet |
| D8 | Contrato completo nesta spec, não função por função nas specs do `team` | O acordo (§5) agrupa o contrato aqui; Team 01 a 03 só consomem; contrapartida: funções testadas antes de terem rota |

## 8. Correção no `docs/auth/README.md`

O README diz que `POST /auth/refresh` devolve só `access_token` e `token_type`; desde a Spec 06 (§2) devolve o **`AuthResponse` completo**, dentro do envelope da CORE-01. Trocar o exemplo de resposta do `/refresh` pelo do `/login`, com uma linha apontando para a Spec 06 §2. O README é do time (o agente só propõe, `docs/README.md`); a aprovação desta spec vale como aprovação da correção.

## 9. Critérios de aceite

- [x] A migração aplica num banco novo e num banco que já estava no head anterior; `downgrade -1` e `upgrade head` voltam ao mesmo estado; `alembic check` não acusa diferença.
- [x] A migração para com a mensagem da §4.3 quando há usuário com dois vínculos.
- [x] Usuários existentes ficam com `must_change_password = false` e as outras colunas nulas.
- [x] As duas `CheckConstraint`s e o `uq_company_members_user_id` rejeitam os casos inválidos com o nome certo.
- [x] `generate_temporary_password()` sempre devolve o formato `XXXX-XXXX-XXXX` com o alfabeto da §5 e passa na política de senha.
- [x] `create_member_user` grava usuário pendente + vínculo ativo, devolve a senha em texto e o hash confere com ela.
- [x] Cadastro simultâneo do mesmo e-mail → um sucesso e um `EmailAlreadyInUseError`, e a sessão do segundo continua utilizável.
- [x] Nenhuma função faz `commit`.
- [x] Toda função com `member_id` devolve `None` (ou `False`) para membro de outra empresa, sem alterar nada.
- [x] `list_members` respeita filtros, busca com `%`/`_` escapados, ordenação e paginação.
- [x] `set_member_active(False)` revoga só os tokens daquele usuário naquela empresa.
- [x] `reset_temporary_password` troca o hash, marca pendente, renova a validade, grava `issued_by`/`issued_at` e revoga todas as sessões do usuário.
- [x] `delete_pending_member` apaga usuário, vínculo e tokens; com usuário verificado, lança `MemberAlreadyVerifiedError` e não apaga nada.
- [x] A senha provisória não aparece no `repr` do DTO nem em nenhum log da suíte.
- [x] `tests/test_architecture.py` confere a nova superfície; `hash_password` e `generate_temporary_password` continuam fora do `public.py`.
- [x] `rules/backend-architecture.md` §4 e `docs/auth/README.md` atualizados.
- [x] Cadastro, login, refresh e logout continuam passando sem mudança.

## 10. Casos de teste

Mesmo setup das specs anteriores (fixtures `db_session` e, para concorrência, sessões reais com interleaving forçado, conforme skill `tdd` §5.1).

### `tests/modules/auth/test_models.py` (acréscimos)

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | Usuário novo sem informar as colunas novas | `must_change_password = false`, demais nulas |
| 02 | `must_change_password = true` sem `temporary_password_expires_at` | `IntegrityError` (`ck_users_temporary_password_expiry`) |
| 03 | `must_change_password = false` com `temporary_password_expires_at` | `IntegrityError` (`ck_users_temporary_password_expiry`) |
| 04 | `must_change_password = true` sem `temporary_password_issued_at` | `IntegrityError` (`ck_users_temporary_password_issued`) |
| 05 | Mesmo usuário vinculado a duas empresas | `IntegrityError` (`uq_company_members_user_id`) |
| 06 | Excluir o admin que gerou a senha de outro usuário | `temporary_password_issued_by` vira `NULL` |

### `tests/modules/auth/test_temporary_password.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 07 | 1.000 senhas geradas | Todas casam `^[A-HJKMNP-Z2-9]{4}(-[A-HJKMNP-Z2-9]{4}){2}$` |
| 08 | 1.000 senhas geradas | Nenhuma repetida |
| 09 | Senha gerada passa pelo tipo `Password` (Spec 03) | Válida |
| 10 | `temporary_password_expires_at(now)` | `now + 7 dias` |

### `tests/modules/auth/test_members_contract.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 11 | `get_email_status` com e-mail inexistente | `AVAILABLE` |
| 12 | E-mail de membro da mesma empresa (ativo e inativo) | `SAME_COMPANY` nos dois |
| 13 | E-mail de membro de outra empresa | `OTHER_COMPANY` |
| 14 | `create_member_user` | Usuário com `must_change_password = true`, validade em 7 dias, `issued_by` = admin, vínculo ativo com o cargo pedido, termos nulos |
| 15 | Conferir a senha devolvida em 14 contra o hash gravado | `verify_password` confere |
| 16 | `create_member_user` com e-mail existente | `EmailAlreadyInUseError`; a mesma sessão ainda executa uma consulta |
| 17 | Dois `create_member_user` simultâneos com o mesmo e-mail | Um sucesso, um `EmailAlreadyInUseError`, um único usuário no banco |
| 18 | `repr()` de um `IssuedTemporaryPassword` | Não contém a senha |
| 19 | `get_member` com `member_id` de outra empresa | `None` |
| 20 | `list_members` sem filtros | Ativos antes de inativos, depois `joined_at` crescente |
| 21 | `list_members` com `status = PENDING`, `ACTIVE`, `INACTIVE` | Só os membros de cada estado; pendente desativado aparece em `INACTIVE` |
| 22 | `list_members` com `search = "50%"` e `search = "a_b"` | Só correspondências literais |
| 23 | `list_members` com `page_size = 2` e 5 membros | 2 itens e `total = 5` |
| 24 | `list_members` não traz membros de outra empresa | — |
| 25 | `count_active_members_by_role` | Conta só vínculos ativos, pendentes incluídos |
| 26 | `lock_active_admins` em duas transações simultâneas | A segunda espera a primeira terminar |
| 27 | `update_member_role` | Cargo trocado; sessões intactas (decisão 4) |
| 28 | `set_member_active(False)` com sessões na empresa | Tokens do usuário revogados; tokens de outros usuários intactos |
| 29 | `set_member_active(True)` | Vínculo ativo, nenhum token criado |
| 30 | `update_member_profile` | Nome e telefone trocados, e-mail igual |
| 31 | `reset_temporary_password` em membro verificado | Hash novo, `must_change_password = true`, validade nova, `issued_by`/`issued_at` atualizados, todas as sessões revogadas |
| 32 | Senha antiga depois de 31 | `verify_password` não confere |
| 33 | `delete_pending_member` em pendente | Usuário, vínculo e tokens apagados; devolve `True` |
| 34 | `delete_pending_member` em verificado | `MemberAlreadyVerifiedError`, nada apagado |
| 35 | Outra transação marca `must_change_password = false` enquanto a exclusão espera o lock (interleaving forçado; simula a troca de senha da Spec 14) | A exclusão vê o usuário verificado e lança `MemberAlreadyVerifiedError` |
| 36 | Funções de 19 a 34 com `member_id` de outra empresa | `None`/`False`, nada alterado |
| 37 | Nenhuma função faz `commit` (sessão com `commit` instrumentado) | `commit` não chamado |
| 38 | Logs capturados durante 14 e 31 | Nenhum contém a senha gerada |

### `tests/test_architecture.py`

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 39 | Superfície do `public.py` | Igual à lista da §6.6 |
| 40 | `public.py` não exporta model do ORM, `hash_password` nem `generate_temporary_password` | — |
