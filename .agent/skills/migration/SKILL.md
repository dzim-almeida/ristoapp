---
name: migration
description: Como criar, revisar, aplicar e testar migrações Alembic no backend do RistoApp (SQLAlchemy 2.0, PostgreSQL, psycopg3, uv). Cobre o registro de models no env.py, a revisão manual do autogenerate, o ciclo upgrade/downgrade e as regras para não quebrar o histórico. Use sempre que um model for criado ou alterado.
---

# Skill `migration` — Alembic no RistoApp

> Caminhos com `@/` são relativos a `.agent/`. Comandos rodam em `backend/`.
> Referência completa: Spec 02 §5–6 (`@/specs/auth/`).

## 0. Configuração atual (Spec 02, concluída)

- `alembic/env.py` **síncrono** (psycopg3 aceita), o que evita o problema de event loop no Windows;
- URL via `get_settings().migrations_database_url` (usa `DATABASE_URL_MIGRATIONS`, sem pooler, quando definida);
- `compare_type=True` no `context.configure(...)` online e offline;
- nenhuma URL no `alembic.ini`;
- cada módulo com models importado no `env.py` (`import src.modules.<module>.database.model  # noqa: F401`). Esse é o único ponto de registro;
- a suíte de testes cria o schema com `alembic upgrade head` (`tests/conftest.py`).

Antes de agir, confira `alembic/versions/` (revisões e head) e leia `@/docs/_shared/learn/` (há armadilhas registradas sobre migrações).

---

## 1. Fluxo padrão

### 1.1. Alterar o model

- Arquivo: `src/modules/{module}/database/model.py`.
- Herde de `Base` e use os mixins de `src/core/database/base.py`: `UUIDPrimaryKeyMixin`, `TimestampMixin` e, em tabelas de negócio, `TenantMixin` + `AuditMixin` (Spec 08 §5.1).
- Nomeie **toda** `CheckConstraint` (`name="..."`). A `NAMING_CONVENTION` gera o resto (`uq_`, `ix_`, `fk_`, `pk_`).
- FK para outro módulo: `ForeignKey("companies.id", ondelete=...)` como string, sem importar o model.
- Defaults no banco com `server_default` (`text("gen_random_uuid()")`, `func.now()`, `text("true")`), não só `default=` do Python.
- Relacionamentos com `lazy="raise"`.

### 1.2. Registrar o módulo

Se o módulo é novo, adicione o import dos models dele no `alembic/env.py`. **Módulo não registrado = o autogenerate propõe `drop_table` das tabelas dele.**

Abra o `alembic/env.py` **antes de gerar**, mesmo num módulo antigo. O relatório final diz o que você conferiu nele (o import do módulo) e no arquivo gerado.

### 1.3. Conferir o estado do banco

```bash
uv run alembic heads      # deve haver exatamente 1 head
uv run alembic current    # o banco local deve estar no head
```

Se houver mais de um head (branches paralelas), **pare e avise o usuário**. Não crie merge revision sem combinar.

### 1.4. Gerar a revisão

```bash
uv run alembic revision --autogenerate -m "<module>: <verb> <object>"
```

Mensagem em inglês, curta: `auth: create auth schema`, `inventory: add unit to items`.

### 1.5. Revisar o arquivo gerado (obrigatório)

O autogenerate é um rascunho. Confira, linha a linha:

- [ ] Só contém operações ligadas à mudança pedida. Nada em tabelas de outros módulos.
- [ ] Nenhum `drop_table` / `drop_column` inesperado (sinal de model não registrado ou renomeação).
- [ ] **Renomeações** aparecem como drop + add: troque por `op.alter_column(..., new_column_name=...)` / `op.rename_table(...)` para não perder dados.
- [ ] `CheckConstraint`s presentes (o autogenerate às vezes não detecta).
- [ ] `server_default`s presentes (`gen_random_uuid()`, `now()`, `true`).
- [ ] Nomes de constraints e índices seguem a convenção.
- [ ] Ordem de criação respeita as FKs (tabelas referenciadas primeiro).
- [ ] `downgrade()` desfaz **tudo**, na ordem inversa, inclusive tipos `ENUM` criados.
- [ ] Remova os comentários `# ### commands auto generated ...` só depois de revisar.

### 1.6. Aplicar e provar que volta

Somente em banco **local ou de testes**:

```bash
uv run alembic upgrade head
uv run alembic downgrade -1      # pedir confirmação ao usuário (AGENT.md §6.2)
uv run alembic upgrade head
uv run alembic check             # models e banco sincronizados: "No new upgrade operations detected"
```

No Docker: prefixe com `docker compose exec backend` (o compose monta `alembic/` e `alembic.ini`). Sem Docker (sessão na nuvem) ou com dúvida sobre o banco de destino: skill `environment` §2.

### 1.7. Testar

- Os testes de model (Spec 02 §9) rodam contra o schema criado por `alembic upgrade head`. Uma migração quebrada quebra a suíte.
- Adicione testes para constraints novas (valores aceitos e rejeitados → `IntegrityError` com o nome da constraint).

---

## 2. Regras que não se quebram

1. **Nunca edite nem apague uma migração que já foi aplicada em outro ambiente ou já está na `main`.** Corrija com uma revisão nova.
2. Uma revisão por mudança lógica. Não junte mudanças de módulos diferentes.
3. **Nada de ORM dentro de migração.** Migração de dados usa `op.execute(sa.text(...))` ou tabelas leves (`sa.table(...)`), porque o model muda com o tempo e a migração não.
4. Nunca `alembic downgrade base`, `DROP` ou `TRUNCATE` fora do banco de testes (bloqueado no `settings.json`).
5. Credenciais nunca no `alembic.ini` nem na migração.
6. **Constraint sem nome em migração antiga tem nomes diferentes conforme o banco.** O `op.create_table` aplica a `NAMING_CONVENTION` do `target_metadata` no momento em que roda: a `4622fa727f96` (`users` com `PrimaryKeyConstraint('id')` sem nome) gerou `users_pkey` nos bancos migrados antes da convenção e `pk_users` nos bancos novos. Ao alterar uma constraint dessas, trate os dois nomes (`DO $$ ... IF EXISTS (SELECT 1 FROM pg_constraint ...) ... $$`) e valide a migração num banco novo (a suíte já faz isso) **e** num banco que já estava no head anterior.

## 3. Mudanças arriscadas (tabelas com dados)

| Mudança | Como fazer |
|---------|------------|
| Nova coluna `NOT NULL` em tabela com dados | 3 passos: adicionar nullable → preencher (`op.execute`) → `alter_column(nullable=False)`. Ou `server_default` quando fizer sentido |
| Remover coluna usada pelo código | Expand/contract: primeiro o código deixa de usar (deploy), depois uma migração remove |
| Trocar tipo de coluna | `alter_column(..., type_=..., postgresql_using="col::novo_tipo")` e teste com dados reais de exemplo |
| Índice em tabela grande | `op.create_index(..., postgresql_concurrently=True)` dentro de `with op.get_context().autocommit_block():` |
| Novo valor em `ENUM` do Postgres | `op.execute("ALTER TYPE ... ADD VALUE ...")`. O downgrade não remove valor de enum: documente |

Em qualquer uma dessas, descreva o plano ao usuário antes de gerar a migração.

## 4. Produção

O Render roda `uv run alembic upgrade head` como *Pre-Deploy Command* (Spec 02 §6.4). O agente **não** executa migrações contra o Neon de produção.
