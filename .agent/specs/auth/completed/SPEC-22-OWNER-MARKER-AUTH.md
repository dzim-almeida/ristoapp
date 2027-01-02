# Auth 22 — Marcador de dono no vínculo

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 13 (contrato de membros) |
| Bloqueia     | Team 06, Team 07 |
| Referência   | [ADR-002](../../../docs/team/adr/ADR-002-DONO-DO-RESTAURANTE.md); [runbook](../../../docs/team/RUNBOOK-DONO.md); [roteiro](../ROTEIRO-SEGURANCA-LOGIN-DONO.md) |

## 1. Objetivo

Guardar quem é o dono de cada restaurante, com a invariante garantida pelo banco, e expor o dado ao `team` e à tela. Esta spec não muda nenhuma permissão: as regras são da Team 06.

## 2. Escopo

**Dentro:** coluna, constraints, migração com backfill, cadastro e seed marcando o dono, `MemberInfo.is_owner`, `AuthCompany.is_owner`.
**Fora:** regras de permissão (Team 06), tela (Team 07), transferência de propriedade (ADR-002 §4).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/database/model.py` | alterar | `CompanyMember.is_owner`, CHECK e índice |
| `backend/alembic/versions/<rev>_auth_mark_the_company_owner.py` | criar | coluna, backfill, constraints |
| `backend/src/modules/auth/service.py` | alterar | `register` marca o dono; `start_session` recebe `is_owner` |
| `backend/src/modules/auth/schema.py` | alterar | `AuthCompany.is_owner: bool` |
| `backend/src/modules/auth/members.py` | alterar | `MemberInfo.is_owner` e `_to_info` |
| `backend/scripts/seed.py` | alterar | admin do seed nasce dono |
| `backend/tests/modules/auth/`, `tests/scripts/test_seed.py`, `tests/modules/team/conftest.py` | alterar | casos da §10; `create_member` aceita `is_owner` |

## 4. Contrato da API

Acréscimo, sem quebra: `data.company.is_owner` (booleano) em `register`, `login` (`next_step = session`), `change-password` e `refresh`. Nada muda no JWT.

## 5. Especificação técnica

### 5.1. Model

```python
# The person the restaurant belongs to (ADR-002). Still an admin: a marker, not a role
is_owner: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
```

Em `__table_args__`: `CheckConstraint("NOT is_owner OR (role = 'admin' AND is_active)", name="owner_is_active_admin")` e `Index("uq_company_members_owner", "company_id", unique=True, postgresql_where=text("is_owner"))`.

### 5.2. Migração (pai `cb5e74e014fd`)

Ordem: `add_column` com `server_default=false` → backfill → CHECK → índice único parcial. Sem ORM. O autogenerate não gera o CHECK: escreva à mão, com o nome da convenção (`ck_company_members_owner_is_active_admin`).

```sql
UPDATE company_members AS m SET is_owner = true
FROM companies AS c
WHERE c.id = m.company_id
  AND m.created_at = c.created_at
  AND m.role = 'admin' AND m.is_active
  AND (SELECT count(*) FROM company_members AS o
       WHERE o.company_id = c.id AND o.created_at = c.created_at) = 1
```

`created_at` das duas linhas vem de `now()`, o horário da transação, então só é igual para quem nasceu no cadastro do restaurante. Dois ou mais vínculos iguais, ou dono já rebaixado ou desativado: a empresa fica sem dono, para o runbook. `updated_at` não muda. `downgrade()`: índice, CHECK, coluna.

### 5.3. Service e contrato

- `register`: `CompanyMember(..., is_owner=True)` e `start_session(..., is_owner=True)`.
- `start_session(..., is_owner: bool)` obrigatório; `login`, `change_password` e `refresh` passam `member.is_owner`.
- `create_member_user` nunca marca dono. `MemberInfo.is_owner: bool` entra depois de `role`; quem constrói `MemberInfo` à mão em testes é atualizado.

## 6. Decisões desta spec

1. O backfill não escolhe "o admin mais antigo" quando não há correspondência: daria o restaurante a quem pode tê-lo tomado.
2. `is_owner` fica fora do JWT, para nunca ser lido de um token velho.

## 7. Critérios de aceite

- [x] `uv run alembic heads` mostra um só head e `uv run alembic check` não acusa diferença.
- [x] Cadastro e seed criam um dono; funcionário criado pelo `team` nunca é dono.
- [x] O banco recusa dois donos na mesma empresa, dono que não é admin e dono inativo.
- [x] As quatro rotas devolvem `company.is_owner` correto.
- [x] `alembic downgrade` **não** é executado (pede autorização): fica registrado como não verificado. **Não verificado:** o `downgrade` não foi executado.

## 8. Casos de teste

`test_models.py`: **01** segundo dono na mesma empresa → `IntegrityError` (`uq_company_members_owner`); **02** dono em duas empresas diferentes é aceito; **03** dono `cook` → `ck_company_members_owner_is_active_admin`; **04** dono inativo → idem.
`test_owner_backfill.py` (roda o SQL do backfill, importado da migração, sobre linhas criadas no teste): **05** mesmo `created_at`, admin ativo → dono; **06** horário diferente → ninguém; **07** correspondente rebaixado → ninguém; **08** correspondente inativo → ninguém; **09** dois vínculos com o horário da empresa → ninguém.
`test_register.py`: **10** cadastro grava e devolve `is_owner = true`. `test_login.py`: **11** login do dono `true`, de outro admin `false`. `test_refresh.py`: **12** idem no refresh. `test_change_password.py`: **13** primeiro acesso de funcionário `false`.
`test_members_contract.py`: **14** `get_member` e `list_members` trazem `is_owner`; `create_member_user` cria com `false`.
`test_seed.py`: **15** admin do seed é dono.
