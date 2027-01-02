# Spec 08 — SecurityContext, RBAC e Isolamento

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 3                        |
| Camada       | Backend (FastAPI / SQLAlchemy)                            |
| Dependências | Specs 01 a 03 (e 06, para o `dependencies.py`)            |
| Bloqueia     | Todos os módulos de negócio (`inventory` e seguintes)     |
| Referência   | RFC — Seção 5 (Injeção de Dependências e Segurança)       |

> **Revisão 1 (2026-09-24) — envelope ([CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** `ACCESS_TOKEN_INVALID` e `FORBIDDEN_ROLE` saem em `{"success": false, "error": {...}}`; o `WWW-Authenticate` passado em `AppError(headers=...)` continua preservado pelo handler. Rotas de negócio devolvem `SuccessResponse[T]` e listagens `PaginatedResponse[T]` com `PaginationParams` (CORE-01 §6); o repository de listagem retorna `(items, total)`, sempre filtrado por `company_id`. Nos testes, ler `body["error"]["code"]`.
>
> **Revisão 2 (2026-09-24):** o middleware `Cache-Control: no-store` da §6 já foi implementado na Spec 04 (`create_app()` em `src/main.py`); aqui só o critério é conferido.
>
> **Revisão 3 (2026-09-24) — testes:** o model de teste com `TenantMixin` + `AuditMixin` (casos 13–15) usa uma `DeclarativeBase` própria, com tabelas-stub para as FKs, para não entrar no `Base.metadata` (senão o teste de sincronia da Spec 02 veria uma tabela a mais); a tabela é criada dentro da transação do teste e desfeita no rollback. As rotas protegidas de teste ficam num app criado com `create_app()` só para o teste.
>
> **Revisão 4 (2026-09-24) — contrato `public.py` (decisão do usuário, após a conclusão):** outros módulos importam `SecurityContext`, `CurrentContext`, `AdminContext`, `get_security_context`, `require_roles` e `CompanyRole` de `src.modules.auth.public`, não de `dependencies.py` (§4.2); o `dependencies.py` continua sendo onde são implementadas. Regra em `rules/backend-architecture.md` §4, verificada por `tests/test_architecture.py`.

> **Revisão (2027-01-02) — cadastro nunca confirmado ([ADR-001](../../../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md) §2, item 8):** exceção ao §5.1 (I2), a partir da Auth 33: um cadastro de empresa cujo e-mail nunca foi confirmado e cujo link venceu pode ser apagado por um novo cadastro. Ele nunca teve sessão, então não tem histórico; o `RESTRICT` (I1) continua barrando se houver.

## 1. Objetivo

Como **toda rota protegida** identifica o usuário, confere o papel e garante que só enxerga dados do próprio restaurante: (1) `get_security_context` lê o access token do header `Authorization` e devolve o `SecurityContext` (usuário, empresa, papel); (2) `require_roles` bloqueia papéis não autorizados; (3) padrão de isolamento: mixins de modelo e regras de repositório que aplicam `company_id` e `created_by` em toda tabela de negócio. Fecha o backend de autenticação; o `inventory` já tem o que precisa para proteger suas rotas.

## 2. Escopo

**Dentro:** `SecurityContext`, `get_security_context`, `require_roles`; aliases de tipo para as rotas; `TenantMixin` e `AuditMixin`; regras obrigatórias de consulta e escrita com isolamento; novos códigos de erro; `Cache-Control: no-store` nas rotas de autenticação (pendência das Specs 04 e 05).

**Fora:** matriz de permissões por tela/operação (definida em cada módulo; §7 traz sugestão); Row-Level Security do Postgres (§8); troca de empresa ativa.

## 3. Arquivos afetados

`backend/src/main.py` (middleware `no-store` para `/api/v1/auth`); `backend/src/core/database/base.py` (`TenantMixin`, `AuditMixin`); `backend/src/modules/auth/errors.py` (`access_token_invalid`, `forbidden_role`); `backend/src/modules/auth/dependencies.py` (`SecurityContext`, `get_security_context`, `require_roles`).

## 4. Contexto de segurança — `src/modules/auth/dependencies.py`

- `SecurityContext` (`dataclass(frozen=True, slots=True)`): `user_id: UUID`, `company_id: UUID`, `role: CompanyRole`, `name: str`. `frozen=True` impede uma rota de alterar o contexto por engano (ex.: `ctx.company_id = outro_id`).
- `_bearer = HTTPBearer(auto_error=False)`; `get_security_context(credentials)`: sem credenciais → `access_token_invalid()`; `decode_access_token` com `TokenError` → `access_token_invalid()` (`from None`); devolve o `SecurityContext` das claims.
- `require_roles(*allowed: CompanyRole)`: devolve um `checker` que depende de `get_security_context` e lança `forbidden_role()` se `ctx.role` não estiver no conjunto.
- Aliases: `CurrentContext = Annotated[SecurityContext, Depends(get_security_context)]`; `AdminContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN))]`.

**Diferenças em relação à RFC:**

| RFC | Esta spec | Motivo |
|-----|-----------|--------|
| `role: str` | `role: CompanyRole` | Erro de digitação em `require_roles("admn")` vira erro de código, não rota inacessível |
| `require_roles(["admin"])` | `require_roles(CompanyRole.ADMIN)` | Mesmo motivo |
| `Depends(decode_access_token)` | `HTTPBearer(auto_error=False)` + `decode_access_token` | O `HTTPBearer` extrai o token e documenta no Swagger ("Authorize"); `auto_error=False` devolve a falta do header no formato do `AppError`, não no do FastAPI |
| Sem `name` | `name` no contexto | Evita consultar o banco só para mostrar o nome em logs ou mensagens |

### 4.1. Sem consulta ao banco

`get_security_context` **não** consulta o banco (tudo vem do JWT assinado): requisição mais rápida, com o custo de que troca de papel e desativação de funcionário ou empresa só valem no próximo refresh (até 15–30 min), o mesmo prazo da limitação do logout (Spec 07 §6). Se o negócio exigir bloqueio imediato: consultar o banco em rotas sensíveis ou reduzir `ACCESS_TOKEN_EXPIRE_MINUTES` para 15.

### 4.2. Uso nas rotas

Outros módulos importam de `src.modules.auth.public` (R4): `AdminContext`, `CompanyRole`, `CurrentContext`, `require_roles`, `SecurityContext`. `CurrentContext` = qualquer usuário logado; `AdminContext` = só admin. Combinações próprias ficam no módulo que as usa (ex.: em `src/modules/inventory/dependencies.py`, `StockContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]`).

### 4.3. Erros — `src/modules/auth/errors.py`

- `access_token_invalid()` → `401 ACCESS_TOKEN_INVALID` "Sessão inválida ou expirada.", `headers={"WWW-Authenticate": "Bearer"}`.
- `forbidden_role()` → `403 FORBIDDEN_ROLE` "Operação não autorizada para o seu perfil de acesso." (a mesma da RFC).
- **Um único código de `401`** para token ausente, malformado, expirado ou adulterado (o frontend reage igual a todos: tenta o refresh); o motivo exato fica na exceção original e pode ir para log de depuração.
- **`401` dispara refresh; `403` não:** o interceptor (Spec 09) só renova em `401`; `403 FORBIDDEN_ROLE` é "logado, sem permissão", e renovar não muda isso.

## 5. Isolamento de dados

### 5.1. Mixins — `src/core/database/base.py`

- `TenantMixin`: `company_id` `UUID`, FK `companies.id` com `ondelete="RESTRICT"`, `nullable=False`, `index=True`, via `@declared_attr`. Toda tabela com dados de um restaurante herda.
- `AuditMixin`: `created_by` `UUID`, FK `users.id` com `ondelete="RESTRICT"`, `nullable=False`, via `@declared_attr`. Toda tabela com mutações auditáveis herda.
- Uso: `class StockMovement(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base)`.

| # | Decisão | Motivo |
|---|---------|--------|
| I1 | `ON DELETE RESTRICT` em `company_id` e `created_by` | Histórico de estoque e etiquetas sanitárias tem valor fiscal e sanitário; `CASCADE` apagaria em silêncio ao excluir empresa ou usuário; com `RESTRICT` o banco impede |
| I2 | Usuários e empresas com histórico são **desativados**, nunca excluídos | Consequência do I1; `is_active` já existe (Spec 02) |
| I3 | Índice em `company_id` | Toda consulta de negócio filtra por ele |
| I4 | Mixins com `declared_attr` | Cada tabela recebe sua própria coluna e FK (senão o SQLAlchemy compartilharia o mesmo objeto de coluna) |

As tabelas do `auth` (`company_members`, `refresh_tokens`) continuam com `ON DELETE CASCADE` (RFC): vínculos e sessões não são histórico de negócio. Mas, havendo uma tabela com `TenantMixin`, **excluir uma empresa com dados de negócio passa a falhar** (comportamento desejado). Índices compostos (ex.: `(company_id, created_at)`) são definidos em cada model.

### 5.2. Regras obrigatórias

1. **O `company_id` vem sempre do contexto** (`select(Item).where(Item.company_id == ctx.company_id)`). **Proibido** `company_id` vindo do cliente: query string, corpo ou path (`/companies/{company_id}/items`). Os schemas de entrada dos módulos de negócio **não** têm `company_id` nem `created_by` e usam `extra="forbid"`.
2. **Toda leitura por id filtra também por empresa** (`where(Item.id == item_id, Item.company_id == ctx.company_id)`). Buscar só por `id` (`session.get(Item, item_id)`) é **proibido** em tabelas de negócio (um UUID de outro restaurante seria encontrado).
3. **Registro de outra empresa responde `404`, não `403`** (`403` confirmaria que o id existe no sistema).
4. **Toda escrita grava empresa e autor a partir do contexto** (`company_id=ctx.company_id`, `created_by=ctx.user_id`).
5. **`UPDATE` e `DELETE` em massa também filtram por empresa** (`where(Item.id.in_(ids), Item.company_id == ctx.company_id)`).
6. **Referências entre tabelas de negócio são conferidas:** se um movimento aponta para um insumo (`item_id` no corpo), o service confere que o insumo é da mesma empresa antes de gravar (senão se cria movimento na própria empresa apontando para insumo de outra).

### 5.3. Revisão de código

Todo PR que mexer em consultas de módulos de negócio responde no checklist: toda consulta em tabela com `TenantMixin` filtra por `ctx.company_id`? Nenhum schema de entrada aceita `company_id` ou `created_by`? Registros de outra empresa respondem `404`? Referências recebidas no corpo (ids de outras tabelas) são conferidas contra a empresa do contexto?

## 6. `Cache-Control: no-store` nas rotas de autenticação

Pendência da Spec 06: login e cadastro também devolvem tokens. Um middleware (`@app.middleware("http")` em `src/main.py`) define `Cache-Control: no-store` em toda resposta cujo caminho começa com `/api/v1/auth`, inclusive erros. Os `Cache-Control` manuais das Specs 06 e 07 ficam redundantes (podem ficar ou sair; o teste de header de cada spec continua valendo).

## 7. Matriz de permissões inicial (sugestão)

Sem implementação nesta spec; ponto de partida para o `inventory` (precisa ser validada com quem opera o restaurante antes de virar regra):

| Operação | `admin` | `stockist` | `cook` |
|----------|:-------:|:----------:|:------:|
| Consultar insumos e fichas técnicas | ✅ | ✅ | ✅ |
| Cadastrar e editar insumos | ✅ | ✅ | — |
| Entradas de estoque (compras) | ✅ | ✅ | — |
| Registrar perdas e sobras | ✅ | ✅ | ✅ |
| Fracionar e imprimir etiquetas sanitárias | ✅ | ✅ | ✅ |
| Estornos | ✅ | — | — |
| Relatórios de CMV | ✅ | — | — |
| Gerenciar funcionários e papéis | ✅ | — | — |

## 8. Defesa em profundidade (futuro)

As regras da §5 dependem de o código filtrar corretamente; um esquecimento vaza dados entre restaurantes. O Postgres oferece **Row-Level Security (RLS)**, filtro por `company_id` no próprio banco. Fora do MVP: exige definir a empresa da sessão em cada conexão (`SET app.company_id = ...`), com cuidado extra com o pooler do Neon. Próxima camada de proteção quando o número de restaurantes crescer.

## 9. Critérios de aceite

- [x] Rota com `CurrentContext` responde normalmente com um access token válido.
- [x] Sem header `Authorization`, com esquema diferente de `Bearer`, com token expirado, adulterado ou de tipo errado: `401 ACCESS_TOKEN_INVALID` com header `WWW-Authenticate: Bearer`.
- [x] Rota com `require_roles(ADMIN)` responde `403 FORBIDDEN_ROLE` para `stockist` e `cook`.
- [x] Rota com `require_roles(ADMIN, STOCKIST)` aceita os dois e recusa `cook`.
- [x] `get_security_context` não executa nenhuma consulta ao banco.
- [x] O Swagger (`/docs`, fora de produção) mostra o botão "Authorize" e as rotas protegidas com cadeado.
- [x] Um model com `TenantMixin` e `AuditMixin` gera `company_id` e `created_by` com FK `ON DELETE RESTRICT` e índice em `company_id`.
- [x] Excluir uma empresa que tem registros em tabela com `TenantMixin` falha no banco.
- [x] Todas as respostas de `/api/v1/auth/*`, inclusive erros, têm `Cache-Control: no-store`.

## 10. Casos de teste

Arquivo: `tests/modules/auth/test_dependencies.py`. As rotas protegidas são criadas **só no teste** (um `APIRouter` registrado no app de teste), para não expor rotas de exemplo em produção.

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | Token válido em rota com `CurrentContext` | `200`, contexto com `user_id`, `company_id`, `role`, `name` do token |
| 02 | Sem header `Authorization` | `401 ACCESS_TOKEN_INVALID`, `WWW-Authenticate: Bearer` |
| 03 | `Authorization: Basic abc` | `401 ACCESS_TOKEN_INVALID` |
| 04 | Token expirado | `401 ACCESS_TOKEN_INVALID` |
| 05 | Token com assinatura alterada | `401 ACCESS_TOKEN_INVALID` |
| 06 | Refresh token (valor opaco) enviado como Bearer | `401 ACCESS_TOKEN_INVALID` |
| 07 | `cook` em rota `require_roles(ADMIN)` | `403 FORBIDDEN_ROLE` |
| 08 | `admin` em rota `require_roles(ADMIN)` | `200` |
| 09 | `stockist` em rota `require_roles(ADMIN, STOCKIST)` | `200` |
| 10 | `cook` em rota `require_roles(ADMIN, STOCKIST)` | `403 FORBIDDEN_ROLE` |
| 11 | Contar consultas ao banco durante o caso 01 | Zero |
| 12 | Tentar alterar `ctx.company_id` | `FrozenInstanceError` |
| 13 | Model de teste com `TenantMixin` + `AuditMixin` — inspecionar colunas | `company_id` e `created_by` `NOT NULL`, FKs `RESTRICT`, índice em `company_id` |
| 14 | Excluir empresa com registro no model de teste | `IntegrityError` |
| 15 | Leitura por id de registro de outra empresa (rota de teste que segue a Regra 2) | `404` |
| 16 | `POST /api/v1/auth/login` com senha errada | `401` com `Cache-Control: no-store` |
| 17 | `POST /api/v1/auth/register` com sucesso | `201` com `Cache-Control: no-store` |