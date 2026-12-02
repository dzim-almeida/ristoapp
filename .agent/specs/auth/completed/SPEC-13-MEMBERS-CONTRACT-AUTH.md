# Spec 13 — Contrato de membros

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Specs 01 a 08 |
| Bloqueia     | Spec 14, Team 01, Team 02, Team 03 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 1, 2, 3, 9, 12, 13, 15, 16, 29; [preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4 |

> **Revisão 1 (2026-10-01) — implementação:** (1) a implementação ficou em `members.py`, com o `public.py` só reexportando (opção recomendada na §3). (2) A `uq_company_members_user_id` tornou impossíveis três testes existentes, que esta spec não listava: o caso 10 da Spec 02 (dois vínculos aceitos) foi invertido e virou o caso 05 desta spec; os casos 13 e 14 da Spec 05 (escolha do vínculo mais antigo) continuam rodando com a fixture `multi_company`, que remove a constraint dentro da transação do teste. Por isso o critério "login continua passando sem mudança" vale com essa ressalva. Decisão do usuário. (3) Funções internas novas no repository: `get_email_company_link`, `get_member`, `list_members`, `count_active_members_by_role`, `lock_active_admins`, `revoke_company_user_tokens` e `delete_user`.

> **Revisão 2 (2026-12-02):** [Settings 03](../../settings/completed/SPEC-03-NOTIFICATIONS-SETTINGS.md): o contrato ganha `list_active_user_ids(session, *, company_id, roles)` (implementação em `members.py`), com os ids de quem tem usuário, vínculo no cargo e empresa ativos; o `settings` usa para entregar as notificações. Só ids saem do `auth`.

---

## 1. Objetivo

Preparar o módulo `auth` para que o módulo `team` cadastre e gerencie funcionários **sem tocar em credenciais nem em models do `auth`**. Esta spec entrega:

1. as colunas de senha provisória em `users` e a regra "um funcionário, uma empresa" no banco;
2. a geração da senha provisória;
3. as funções do `public.py` que o `team` vai chamar.

Nenhum endpoint novo. Nenhuma mudança de comportamento no cadastro, login, refresh ou logout.

## 2. Escopo

**Dentro do escopo**
- Colunas `must_change_password`, `temporary_password_expires_at`, `temporary_password_issued_at` e `temporary_password_issued_by` em `users`, com constraints.
- `UNIQUE(user_id)` em `company_members` (`uq_company_members_user_id`).
- Migração com conferência prévia de duplicados.
- `generate_temporary_password()` e a validade de 7 dias.
- Funções e DTOs do `public.py` para o `team` (seção 6).
- Atualização do teste de arquitetura e da regra de backend com a nova superfície do contrato.
- Correção do contrato do `/auth/refresh` no `docs/auth/README.md` (seção 8).

**Fora do escopo**
- Login com etapa de troca de senha, `/auth/change-password`, recusa de senha provisória vencida (Spec 14).
- Endpoints `/api/v1/team/*`, regras do último admin e da autoedição, códigos de erro HTTP do `team` (Team 01 a 03).
- Aparelho da cozinha com PIN, login sem e-mail, liberação do e-mail de ex-funcionário ([preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §1 a §3).

**Janela entre esta spec e a Spec 14:** um usuário com `must_change_password = true` ainda conseguiria entrar pelo login atual. Na prática isso não acontece, porque ninguém cria esse usuário antes da Team 02, que depende da Spec 14 pela ordem do acordo.

---

## 3. Arquivos afetados

```
backend/
├── src/modules/auth/
│   ├── public.py                     # ALTERAR — DTOs, exceções e funções de membros (§6)
│   ├── members.py                    # CRIAR — implementação das funções do contrato (§6.4)
│   ├── constants.py                  # ALTERAR — TEMPORARY_PASSWORD_TTL_DAYS e alfabeto (§5)
│   ├── security/
│   │   └── password.py               # ALTERAR — generate_temporary_password() (§5)
│   └── database/
│       ├── model.py                  # ALTERAR — colunas e constraints (§4)
│       └── repository.py             # ALTERAR — consultas de membros (§6.5)
├── alembic/versions/
│   └── <rev>_auth_add_member_onboarding.py   # CRIAR (§4.3)
└── tests/
    ├── test_architecture.py          # ALTERAR — nova superfície do contrato
    └── modules/auth/
        ├── test_models.py            # ALTERAR — constraints novas
        ├── test_temporary_password.py # CRIAR
        └── test_members_contract.py  # CRIAR
docs/auth/README.md                   # ALTERAR — contrato do /auth/refresh (§8)
rules/backend-architecture.md         # ALTERAR — §4, lista do contrato atual do auth
```

**Por que um `members.py` separado:** o `public.py` continua sendo só a vitrine (reexporta tipos e funções), como é hoje. A implementação das funções de membros fica em `members.py`, no mesmo nível do `service.py`, porque não é caso de uso HTTP do `auth` e não faz `commit`. Alternativa: escrever as funções direto no `public.py`. Fica a critério da revisão.

---

## 4. Banco de dados

### 4.1. `users` — novas colunas

| Coluna | Tipo | Nulo | Padrão | Significado |
|--------|------|------|--------|-------------|
| `must_change_password` | `boolean` | não | `false` | `true` enquanto o usuário não trocar a senha provisória |
| `temporary_password_expires_at` | `timestamptz` | sim | — | Validade da senha provisória atual. Preenchida só quando `must_change_password = true` |
| `temporary_password_issued_at` | `timestamptz` | sim | — | Quando a **última** senha provisória foi gerada. Fica preenchida depois da troca, como histórico |
| `temporary_password_issued_by` | `uuid` (FK `users.id`, `ON DELETE SET NULL`) | sim | — | Admin que gerou a última senha provisória |

**Constraints novas**

| Nome | Regra | Motivo |
|------|-------|--------|
| `ck_users_temporary_password_expiry` | `must_change_password = (temporary_password_expires_at IS NOT NULL)` | Não existe senha provisória sem validade, nem validade sobrando depois da troca |
| `ck_users_temporary_password_issued` | `NOT must_change_password OR temporary_password_issued_at IS NOT NULL` | Toda senha provisória pendente tem data de emissão |

**Usuários existentes** (admins do `/auth/register` e do seed) ficam com `must_change_password = false` e as outras três colunas nulas. Nada muda para eles.

**`issued_by` com `SET NULL`:** um admin não costuma ser excluído (usuários são desativados, Spec 08 I1), mas a exclusão de pendente (Team 03) apaga usuários. Com `SET NULL`, o histórico de quem foi gerado por ele não impede a exclusão.

**`issued_by` não é `AuditMixin`:** o `AuditMixin` é para tabelas de negócio com `created_by` obrigatório. Aqui a coluna é opcional e só diz respeito à senha provisória.

### 4.2. `company_members` — uma empresa por funcionário

```python
UniqueConstraint("user_id", name="uq_company_members_user_id"),
```

- Regra da [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) §2.5. Fecha a corrida entre dois cadastros e protege contra um vínculo extra criado por qualquer outro caminho.
- A constraint composta `uq_company_members_user_company` **continua**. Fica redundante enquanto a nova existir, e volta a ser a regra quando o multiempresa for retomado (ADR-001 §4.3: basta remover `uq_company_members_user_id`).
- A Spec 02 evitou esse nome porque ele "confunde" com a composta. Agora ele descreve exatamente a regra.
- O `UNIQUE` cria um índice em `user_id`, o que também acelera as buscas por usuário.

### 4.3. Migração

Mensagem: `auth: add member onboarding`. Seguir a skill `migration`.

1. **Conferir duplicados antes de criar o `UNIQUE`.** Se algum usuário já tiver mais de um vínculo (ex.: um banco de dev com dados manuais), a migração para com uma mensagem clara, em vez de um erro genérico de constraint:

   ```python
   op.execute(sa.text("""
       DO $$
       BEGIN
           IF EXISTS (
               SELECT 1 FROM company_members GROUP BY user_id HAVING count(*) > 1
           ) THEN
               RAISE EXCEPTION 'company_members has users with more than one membership; '
                               'resolve them before applying uq_company_members_user_id (ADR-001)';
           END IF;
       END $$;
   """))
   ```

2. `add_column` das quatro colunas. `must_change_password` com `server_default=sa.false()`, o que preenche as linhas existentes sem o processo de três passos.
3. FK `fk_users_temporary_password_issued_by_users` (`ON DELETE SET NULL`).
4. As duas `CheckConstraint`s e o `UniqueConstraint`.
5. `downgrade()` remove tudo na ordem inversa.

Validar num banco novo (a suíte já faz isso) **e** num banco que já estava no head anterior (skill `migration` §2, regra 6).

---

## 5. Senha provisória — `security/password.py` e `constants.py`

```python
# constants.py
TEMPORARY_PASSWORD_TTL_DAYS = 7
TEMPORARY_PASSWORD_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # without 0/O, 1/I/L
TEMPORARY_PASSWORD_GROUPS = 3
TEMPORARY_PASSWORD_GROUP_SIZE = 4
```

```python
# security/password.py
import secrets

def generate_temporary_password() -> str:
    """Return a random password like 'K7QM-9XRT-4HWZ' (about 59 bits of entropy)."""
    groups = (
        "".join(secrets.choice(TEMPORARY_PASSWORD_ALPHABET) for _ in range(TEMPORARY_PASSWORD_GROUP_SIZE))
        for _ in range(TEMPORARY_PASSWORD_GROUPS)
    )
    return "-".join(groups)


def temporary_password_expires_at(now: datetime | None = None) -> datetime:
    return (now or datetime.now(UTC)) + timedelta(days=TEMPORARY_PASSWORD_TTL_DAYS)
```

| Regra | Detalhe |
|-------|---------|
| Fonte aleatória | Só `secrets` (nunca `random`) |
| Alfabeto | 31 símbolos: letras maiúsculas sem `I`, `L`, `O` e dígitos de 2 a 9. Fácil de ler em voz alta e de digitar num tablet |
| Formato | 3 grupos de 4, separados por hífen: 14 caracteres. 12 × log2(31) ≈ **59 bits** |
| Os hífens fazem parte da senha | O funcionário digita exatamente o que vê. Nada de normalização especial no login |
| Política de senha | 14 caracteres passa nas regras da Spec 03 §5.1 (8 a 128, não só espaços) |
| Hash | Mesmo `hash_password` (Argon2id, fora do event loop) |
| Validade | 7 dias (`TEMPORARY_PASSWORD_TTL_DAYS`). Constante de código, não variável de ambiente. A recusa da senha vencida é da Spec 14 |
| Nunca em log | A senha em texto só existe na memória da requisição e na resposta ao admin. Nenhum log, mensagem de erro ou `repr` de DTO a contém (§6.2) |

---

## 6. Contrato público para o `team`

### 6.1. Princípios

Valem as regras de `rules/backend-architecture.md` §4:

- **Nenhum model do ORM sai do `auth`.** As funções devolvem dataclasses congeladas.
- **Nenhuma função faz `commit`.** A transação é do service do `team`. Nos pontos de corrida, a função usa um **savepoint** (`session.begin_nested()`), para que a sessão continue utilizável depois de um erro esperado.
- **Toda função que recebe `member_id` também recebe `company_id`** e filtra pelos dois. Membro de outra empresa é tratado como inexistente (`None`), e o `team` responde `404` (Spec 08 §5.2, Regra 3).
- **Sem regra de negócio do `team`.** Último admin, autoedição e quem pode gerar senha são decididos pelo `team`. O `auth` só garante o que é dele: credenciais, consistência das colunas e isolamento por empresa.
- **Sem conceitos HTTP.** Erros esperados saem como exceções de domínio (§6.3). O `team` converte cada uma no seu `AppError`.

### 6.2. DTOs

```python
@dataclass(frozen=True, slots=True)
class MemberInfo:
    member_id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    is_active: bool              # company_members.is_active
    must_change_password: bool   # pending first access
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class IssuedTemporaryPassword:
    member: MemberInfo
    temporary_password: str = field(repr=False)   # never in logs or reprs


class EmailStatus(StrEnum):
    AVAILABLE = "available"
    SAME_COMPANY = "same_company"
    OTHER_COMPANY = "other_company"


class MemberStatusFilter(StrEnum):
    ACTIVE = "active"        # active membership, first access done
    PENDING = "pending"      # active membership, must_change_password = true
    INACTIVE = "inactive"    # membership deactivated


@dataclass(frozen=True, slots=True)
class MemberFilters:
    role: CompanyRole | None = None
    status: MemberStatusFilter | None = None
    search: str | None = None
```

- O `EmailStatus` usa nomes do `auth`. O `team` traduz para os valores da API dele (`available`, `already_member`, `email_in_use`, decisão 6).
- `repr=False` na senha impede que ela apareça num traceback ou num log de objeto.
- O status "pendente" é derivado (`is_active` + `must_change_password`). Um membro pendente **desativado** entra em `INACTIVE`.

### 6.3. Exceções de domínio

```python
class MemberContractError(Exception): ...
class EmailAlreadyInUseError(MemberContractError): ...
class MemberAlreadyVerifiedError(MemberContractError): ...
```

| Exceção | Lançada por | O `team` responde |
|---------|-------------|-------------------|
| `EmailAlreadyInUseError` | `create_member_user`, quando o `INSERT` cai em `uq_users_email` (cadastro simultâneo) | `409 EMAIL_ALREADY_REGISTERED` (decisão 14) |
| `MemberAlreadyVerifiedError` | `delete_pending_member`, quando o usuário já trocou a senha | `409 MEMBER_ALREADY_VERIFIED` |

### 6.4. Funções — `members.py`, reexportadas pelo `public.py`

| Função | O que faz | Usada em |
|--------|-----------|----------|
| `get_email_status(session, *, email, company_id) -> EmailStatus` | Procura o e-mail em `users` e, se existir, o vínculo dele | Team 02 |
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

Os comportamentos que importam:

#### `get_email_status`

- Recebe o e-mail **já normalizado** (o schema do `team` usa `NormalizedEmail`, Spec 03 §8.3). A constraint `ck_users_email_lowercase` garante que o banco também está em minúsculas.
- Uma consulta: `users` com `LEFT JOIN company_members`. Sem usuário → `AVAILABLE`; vínculo com `company_id` → `SAME_COMPANY`; caso contrário (outra empresa, ou usuário sem vínculo) → `OTHER_COMPANY`.
- O vínculo **inativo** na mesma empresa também é `SAME_COMPANY`: o e-mail continua ocupado.

#### `create_member_user`

```python
async def create_member_user(session, *, company_id, name, email, phone, role, issued_by):
    temporary_password = generate_temporary_password()
    password_hash = await hash_password(temporary_password)   # before any lock or insert
    now = datetime.now(UTC)
    try:
        async with session.begin_nested():
            user = await repository.add_user(session, User(
                name=name, email=email, phone=phone, password_hash=password_hash,
                must_change_password=True,
                temporary_password_expires_at=temporary_password_expires_at(now),
                temporary_password_issued_at=now,
                temporary_password_issued_by=issued_by,
            ))
            member = await repository.add_member(session, CompanyMember(
                user_id=user.id, company_id=company_id, role=role.value,
            ))
    except IntegrityError as exc:
        if _constraint_name(exc) == "uq_users_email":
            raise EmailAlreadyInUseError from None
        raise
    return IssuedTemporaryPassword(member=_to_member_info(user, member), temporary_password=temporary_password)
```

- **Hash antes do insert**, pelo mesmo motivo do cadastro (Spec 04 §6.4): o Argon2 é lento e não deve segurar linha travada.
- `terms_accepted_at`/`terms_version` ficam nulos. O aceite acontece na troca de senha (Spec 14, decisão 17). A `ck_users_terms_consistency` aceita os dois nulos.
- `from None` evita que a mensagem do Postgres (com o e-mail) vá parar no traceback.
- Uma violação de `uq_company_members_user_id` aqui é impossível (o usuário acabou de nascer). Se acontecer, sobe como erro inesperado (`500`), como diz a decisão 14.

#### `get_member` e `list_members`

- Sempre `WHERE company_members.company_id = :company_id`. `get_member` também filtra pelo `member_id`.
- `for_update=True` trava a linha do vínculo **e** a do usuário (`FOR UPDATE OF company_members, users`), para as operações da Team 03 que relêem e alteram.
- `list_members`: ordenação **ativos primeiro**, depois `joined_at` crescente e `company_members.id` como desempate (decisão 21). `search` busca em `users.name` e `users.email` com `ILIKE`, **escapando `%`, `_` e `\`** (`escape="\\"`). Paginação com `PaginationParams.offset`/`page_size` (CORE-01); devolve `(itens, total)`.

#### `set_member_active`

- Atualiza `company_members.is_active` e, quando passa para `false`, chama `revoke_member_sessions` na mesma transação (decisão 3).
- Reativar não cria nem restaura sessão. O funcionário entra de novo pelo login.

#### `update_member_profile`

- Atualiza `users.name` e `users.phone` do usuário dono do vínculo. O e-mail não muda (é o login).
- Com uma empresa por funcionário, editar o usuário só afeta essa empresa (ADR-001).

#### `reset_temporary_password`

- Gera senha e hash **antes** de travar a linha. Depois: `get_member(..., for_update=True)`, grava o hash novo, `must_change_password = true`, nova validade, `issued_at = now` e `issued_by`.
- Revoga **todas** as sessões do usuário (`revoke_all_user_tokens`, Spec 06), não só as da empresa: quem perdeu a senha não deve continuar logado em lugar nenhum.
- Vale para membro pendente ou verificado. Quem pode pedir (todos, menos o próprio admin) é regra do `team` (decisão 15).

#### `delete_pending_member`

- `get_member(..., for_update=True)`. Sem membro → `False`.
- Dentro do lock, confere `must_change_password` de novo. Se for `false` → `MemberAlreadyVerifiedError` (o usuário trocou a senha entre a tela e o clique).
- `DELETE FROM users WHERE id = :user_id`. O cascade da Spec 02 apaga o vínculo e os refresh tokens.
- `RESTRICT` não atrapalha: um pendente nunca teve sessão normal, então não criou registros de negócio (acordo §3.2).

#### `revoke_member_sessions`

```python
update(RefreshToken)
.where(RefreshToken.user_id == user_id,
       RefreshToken.company_id == company_id,
       RefreshToken.revoked_at.is_(None))
.values(revoked_at=func.now(), updated_at=func.now())
```

Mesmo cuidado do `revoke_all_user_tokens` (Spec 06 §6.4): só tokens ainda não revogados e `updated_at` explícito no `UPDATE` em massa.

### 6.5. Repository

As consultas e escritas acima ficam em `database/repository.py`, com o filtro de `company_id` lá dentro, como manda a regra de backend §2. O `members.py` monta os DTOs e decide a ordem das operações. Funções já existentes (`add_user`, `add_member`, `revoke_all_user_tokens`) são reaproveitadas.

### 6.6. Superfície do `public.py` depois desta spec

```python
# existing
SecurityContext, CurrentContext, AdminContext, get_security_context, require_roles, CompanyRole
# new (Spec 13)
MemberInfo, IssuedTemporaryPassword, EmailStatus, MemberStatusFilter, MemberFilters,
MemberContractError, EmailAlreadyInUseError, MemberAlreadyVerifiedError,
get_email_status, create_member_user, get_member, list_members,
count_active_members_by_role, lock_active_admins, update_member_role,
set_member_active, update_member_profile, reset_temporary_password,
delete_pending_member, revoke_member_sessions
```

`hash_password` e `generate_temporary_password` **não** entram no contrato: o `team` nunca manipula senha (decisão 2).

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Quatro colunas em `users`, sem tabela nova | A senha provisória é estado da credencial, que é do `users`. Uma tabela de histórico só se justifica quando houver auditoria geral |
| D2 | `issued_at`/`issued_by` guardam só a **última** emissão | Responde "quem redefiniu a senha do João?" e alimenta o aviso ao funcionário, se aprovado (preocupações §4, solução B), sem uma tabela de histórico |
| D3 | `UNIQUE(user_id)` no banco, mantendo a composta | ADR-001 §2.5; volta ao multiempresa removendo uma constraint |
| D4 | Exceções de domínio no contrato, não `AppError` | O `auth` não decide o código HTTP do `team`; o `team` mantém os códigos no próprio `errors.py` |
| D5 | Savepoint (`begin_nested`) nos inserts com corrida | A sessão do `team` continua utilizável depois de `EmailAlreadyInUseError`, sem `rollback` da transação inteira |
| D6 | `reset_temporary_password` revoga **todas** as sessões | Redefinir senha significa "essa pessoa não deve continuar logada com a credencial antiga" |
| D7 | Senha com hífens e alfabeto sem ambíguos | Decisão 9; legível em voz alta e no tablet |
| D8 | Contrato completo nesta spec, e não função por função nas specs do `team` | O acordo (§5) agrupa o contrato aqui; as Team 01 a 03 só consomem. Contrapartida: funções testadas antes de terem rota |

---

## 8. Correção no `docs/auth/README.md`

O README diz que o `POST /auth/refresh` devolve só `access_token` e `token_type`. Desde a Spec 06 (§2) ele devolve o **`AuthResponse` completo**, dentro do envelope da CORE-01. Trocar o exemplo de resposta do `/refresh` pelo mesmo do `/login`, com uma linha apontando para a Spec 06 §2.

O README é do time (o agente só propõe, `docs/README.md`). A aprovação desta spec vale como aprovação dessa correção.

---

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
