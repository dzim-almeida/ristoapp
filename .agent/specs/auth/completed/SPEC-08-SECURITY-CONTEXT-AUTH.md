# Spec 08 — SecurityContext, RBAC e Isolamento

| Campo        | Valor                                                     |
|--------------|-----------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 3                        |
| Camada       | Backend (FastAPI / SQLAlchemy)                            |
| Dependências | Specs 01 a 03 (e 06, para o `dependencies.py`)            |
| Bloqueia     | Todos os módulos de negócio (`inventory` e seguintes)     |
| Referência   | RFC — Seção 5 (Injeção de Dependências e Segurança)       |

> **Revisão 1 (2026-09-24) — envelope de respostas ([Spec CORE-01](../../core/completed/SPEC-01-API-RESPONSES-CORE.md)):** `ACCESS_TOKEN_INVALID` e `FORBIDDEN_ROLE` saem no envelope `{"success": false, "error": {...}}`. O header `WWW-Authenticate` passado em `AppError(headers=...)` continua sendo preservado pelo handler. Rotas de negócio devolvem `SuccessResponse[T]` e as listagens devolvem `PaginatedResponse[T]` com `PaginationParams` (CORE-01 §6). O repository de listagem retorna `(items, total)`, sempre filtrado por `company_id`. Nos testes, ler `body["error"]["code"]`.

> **Revisão 2 (2026-09-24):** o middleware `Cache-Control: no-store` da §6 já foi implementado na Spec 04 (`create_app()` em `src/main.py`). Nesta spec, só o critério correspondente é conferido.

> **Revisão 3 (2026-09-24) — testes:** o model de teste com `TenantMixin` + `AuditMixin` (casos 13–15) usa uma `DeclarativeBase` própria, com tabelas-stub para as FKs, para não entrar no `Base.metadata` (senão o teste de sincronia da Spec 02 veria uma tabela a mais). A tabela é criada dentro da transação do teste e desfeita no rollback. As rotas protegidas de teste ficam num app criado com `create_app()` só para o teste.

> **Revisão 4 (2026-09-24) — contrato `public.py` (decisão do usuário, após a conclusão):** outros módulos importam `SecurityContext`, `CurrentContext`, `AdminContext`, `get_security_context`, `require_roles` e `CompanyRole` de `src.modules.auth.public`, e não mais de `dependencies.py` (§4.2). O `dependencies.py` continua sendo onde essas peças são implementadas. Regra em `rules/backend-architecture.md` §4, verificada por `tests/test_architecture.py`.

---

## 1. Objetivo

Definir como **toda rota protegida** do RistoApp identifica o usuário, confere o papel dele e garante que só enxerga dados do próprio restaurante:

1. `get_security_context`: lê o access token do header `Authorization` e devolve o `SecurityContext` (usuário, empresa, papel).
2. `require_roles`: bloqueia a rota para papéis não autorizados.
3. Padrão de isolamento: mixins de modelo e regras de repositório que aplicam `company_id` e `created_by` em todas as tabelas de negócio.

Esta spec fecha o backend de autenticação. Depois dela, o módulo `inventory` já tem tudo o que precisa para proteger suas rotas.

## 2. Escopo

**Dentro do escopo**
- `SecurityContext`, `get_security_context` e `require_roles`.
- Aliases de tipo para uso nas rotas.
- `TenantMixin` e `AuditMixin` para os models de negócio.
- Regras obrigatórias de consulta e escrita com isolamento.
- Novos códigos de erro.
- `Cache-Control: no-store` nas rotas de autenticação (pendência das Specs 04 e 05).

**Fora do escopo**
- Matriz de permissões de cada tela ou operação de estoque (definida em cada módulo de negócio; a seção 7 traz uma sugestão inicial).
- Row-Level Security do Postgres (ver seção 8).
- Troca de empresa ativa.

---

## 3. Arquivos afetados

```
backend/src/
├── main.py                          # ALTERAR — middleware no-store para /api/v1/auth
├── core/
│   └── database/
│       └── base.py                  # ALTERAR — TenantMixin, AuditMixin
└── modules/
    └── auth/
        ├── errors.py                # ALTERAR — access_token_invalid, forbidden_role
        └── dependencies.py          # ALTERAR — SecurityContext, get_security_context, require_roles
```

---

## 4. Contexto de segurança — `src/modules/auth/dependencies.py`

```python
import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.modules.auth.database.model import CompanyRole
from src.modules.auth.errors import access_token_invalid, forbidden_role
from src.modules.auth.security.tokens import TokenError, decode_access_token

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class SecurityContext:
    user_id: uuid.UUID
    company_id: uuid.UUID
    role: CompanyRole
    name: str


async def get_security_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> SecurityContext:
    if credentials is None:
        raise access_token_invalid()
    try:
        claims = decode_access_token(credentials.credentials)
    except TokenError:
        raise access_token_invalid() from None
    return SecurityContext(
        user_id=claims.user_id,
        company_id=claims.company_id,
        role=claims.role,
        name=claims.name,
    )


def require_roles(*allowed: CompanyRole):
    allowed_set = frozenset(allowed)

    async def checker(
        ctx: SecurityContext = Depends(get_security_context),
    ) -> SecurityContext:
        if ctx.role not in allowed_set:
            raise forbidden_role()
        return ctx

    return checker


CurrentContext = Annotated[SecurityContext, Depends(get_security_context)]
AdminContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN))]
```

**Diferenças em relação à RFC:**

| RFC | Esta spec | Motivo |
|-----|-----------|--------|
| `role: str` | `role: CompanyRole` | Erro de digitação em `require_roles("admn")` vira erro de código, e não uma rota que ninguém consegue acessar |
| `require_roles(["admin"])` | `require_roles(CompanyRole.ADMIN)` | Mesmo motivo |
| `Depends(decode_access_token)` | `HTTPBearer(auto_error=False)` + `decode_access_token` | O `HTTPBearer` extrai o token do header e documenta a autenticação no Swagger (botão "Authorize"). Com `auto_error=False`, a falta do header devolve o erro no formato padrão do `AppError`, e não no formato próprio do FastAPI |
| Sem `name` | `name` no contexto | Evita consultar o banco só para mostrar o nome em logs ou mensagens |

`frozen=True` impede que alguma rota altere o contexto por engano (ex.: `ctx.company_id = outro_id`).

### 4.1. Sem consulta ao banco

`get_security_context` **não** consulta o banco. Tudo vem do JWT assinado. Isso deixa cada requisição mais rápida, mas tem um custo:

| Mudança feita pelo admin | Quando passa a valer |
|--------------------------|----------------------|
| Troca o papel de um funcionário | No próximo refresh (até 15–30 min) |
| Desativa um funcionário ou a empresa | No próximo refresh (até 15–30 min) |

É o mesmo prazo da limitação do logout (Spec 07, seção 6). Se o negócio precisar de bloqueio imediato no futuro, a saída é consultar o banco em rotas sensíveis ou reduzir `ACCESS_TOKEN_EXPIRE_MINUTES` para 15.

### 4.2. Uso nas rotas

```python
from src.modules.auth.public import AdminContext, CompanyRole, CurrentContext, require_roles

# Qualquer usuário logado
@router.get("/items")
async def list_items(ctx: CurrentContext, session: AsyncSession = Depends(get_db)): ...

# Só admin
@router.delete("/items/{item_id}")
async def delete_item(item_id: uuid.UUID, ctx: AdminContext, ...): ...

# Admin ou estoquista
StockContext = Annotated[
    SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))
]

@router.post("/stock/entries")
async def create_entry(data: EntryIn, ctx: StockContext, ...): ...
```

Aliases como `StockContext` ficam no módulo que os usa (ex.: `src/modules/inventory/dependencies.py`), para cada módulo declarar suas próprias combinações de papéis.

### 4.3. Erros — `src/modules/auth/errors.py`

```python
def access_token_invalid() -> AppError:
    return AppError(
        status.HTTP_401_UNAUTHORIZED,
        "ACCESS_TOKEN_INVALID",
        "Sessão inválida ou expirada.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def forbidden_role() -> AppError:
    return AppError(
        status.HTTP_403_FORBIDDEN,
        "FORBIDDEN_ROLE",
        "Operação não autorizada para o seu perfil de acesso.",
    )
```

- **Um único código de `401`** para token ausente, malformado, expirado ou adulterado. O frontend reage igual a todos (tenta o refresh), então separar não traria ganho. O motivo exato fica na exceção original e pode ir para log de depuração.
- **`401` dispara refresh; `403` não.** O interceptor (Spec 09) só tenta renovar a sessão em `401`. Um `403 FORBIDDEN_ROLE` significa que o usuário está logado, mas não tem permissão, e renovar o token não mudaria isso.
- A mensagem do `403` é a mesma da RFC.

---

## 5. Isolamento de dados

### 5.1. Mixins — `src/core/database/base.py`

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import declared_attr


class TenantMixin:
    """Toda tabela com dados de um restaurante herda este mixin."""

    @declared_attr
    def company_id(cls) -> Mapped[uuid.UUID]:
        return mapped_column(
            UUID(as_uuid=True),
            ForeignKey("companies.id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        )


class AuditMixin:
    """Toda tabela com mutações auditáveis herda este mixin."""

    @declared_attr
    def created_by(cls) -> Mapped[uuid.UUID]:
        return mapped_column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        )
```

Exemplo em um model do `inventory`:

```python
class StockMovement(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "stock_movements"
    ...
```

**Decisões:**

| # | Decisão | Motivo |
|---|---------|--------|
| I1 | `ON DELETE RESTRICT` em `company_id` e `created_by` | O histórico de estoque e as etiquetas sanitárias são registros com valor fiscal e sanitário. Com `CASCADE`, excluir uma empresa ou um usuário apagaria esse histórico em silêncio. Com `RESTRICT`, o banco impede a exclusão |
| I2 | Usuários e empresas com histórico são **desativados**, nunca excluídos | Consequência do I1. Os campos `is_active` já existem para isso (Spec 02) |
| I3 | Índice em `company_id` | Toda consulta de negócio filtra por ele |
| I4 | Mixins declarados com `declared_attr` | Cada tabela recebe sua própria coluna e sua própria FK. Sem isso, o SQLAlchemy tentaria compartilhar o mesmo objeto de coluna entre tabelas |

**Atenção com a Spec 02:** as tabelas do módulo de autenticação (`company_members` e `refresh_tokens`) continuam com `ON DELETE CASCADE`, como define a RFC. Vínculos e sessões não são histórico de negócio. Mas, a partir do momento em que existir uma tabela com `TenantMixin`, **excluir uma empresa com dados de negócio passa a falhar**, e isso é o comportamento desejado.

Índices compostos (ex.: `(company_id, created_at)` para listagens por data) são definidos em cada model, conforme as consultas do módulo.

### 5.2. Regras obrigatórias

**Regra 1 — O `company_id` vem sempre do contexto.**

```python
# Correto
stmt = select(Item).where(Item.company_id == ctx.company_id)

# Proibido: company_id vindo do cliente
@router.get("/items")
async def list_items(company_id: uuid.UUID, ...): ...          # query string
class ItemIn(BaseModel): company_id: uuid.UUID                 # corpo
@router.get("/companies/{company_id}/items")                   # path
```

Os schemas de entrada dos módulos de negócio **não** têm os campos `company_id` nem `created_by`, e usam `extra="forbid"` para rejeitar quem tentar enviá-los.

**Regra 2 — Toda leitura por id filtra também por empresa.**

```python
async def get_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> Item | None:
    stmt = select(Item).where(Item.id == item_id, Item.company_id == ctx.company_id)
    return await session.scalar(stmt)
```

Buscar só por `id` (`session.get(Item, item_id)`) é **proibido** em tabelas de negócio. Um UUID de outro restaurante, enviado de propósito, seria encontrado.

**Regra 3 — Registro de outra empresa responde `404`, não `403`.**

Se o id existe, mas pertence a outro restaurante, a resposta é "não encontrado". Um `403` confirmaria que aquele id existe em algum lugar do sistema.

**Regra 4 — Toda escrita grava empresa e autor a partir do contexto.**

```python
movement = StockMovement(
    **data.model_dump(),
    company_id=ctx.company_id,
    created_by=ctx.user_id,
)
```

**Regra 5 — `UPDATE` e `DELETE` em massa também filtram por empresa.**

```python
await session.execute(
    update(Item)
    .where(Item.id.in_(ids), Item.company_id == ctx.company_id)
    .values(...)
)
```

**Regra 6 — Referências entre tabelas de negócio são conferidas.**

Se um movimento de estoque aponta para um insumo (`item_id` no corpo), o service confere que o insumo pertence à mesma empresa antes de gravar. Sem isso, um usuário poderia criar um movimento na própria empresa apontando para um insumo de outra.

### 5.3. Revisão de código

Como as regras dependem de disciplina, todo PR que mexer em consultas de módulos de negócio deve responder, no checklist do PR:

- [ ] Toda consulta em tabela com `TenantMixin` filtra por `ctx.company_id`?
- [ ] Nenhum schema de entrada aceita `company_id` ou `created_by`?
- [ ] Registros de outra empresa respondem `404`?
- [ ] Referências recebidas no corpo (ids de outras tabelas) são conferidas contra a empresa do contexto?

---

## 6. `Cache-Control: no-store` nas rotas de autenticação

Pendência registrada na Spec 06: login e cadastro também devolvem tokens e não devem ser guardados em cache. Em vez de repetir o header em cada rota, um middleware aplica a regra a todo o prefixo `/api/v1/auth`, incluindo as respostas de erro.

```python
# src/main.py
@app.middleware("http")
async def no_store_auth_responses(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/auth"):
        response.headers["Cache-Control"] = "no-store"
    return response
```

Com isso, os `response.headers["Cache-Control"] = "no-store"` escritos manualmente nas Specs 06 e 07 ficam redundantes. Podem ser mantidos ou removidos; o teste de header de cada spec continua valendo.

---

## 7. Matriz de permissões inicial (sugestão)

Não faz parte desta spec implementar, mas serve de ponto de partida para o módulo `inventory`:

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

A matriz precisa ser validada com quem opera o restaurante antes de virar regra.

---

## 8. Defesa em profundidade (futuro)

As regras da seção 5 dependem de o código filtrar corretamente. Um esquecimento em uma consulta vaza dados entre restaurantes. O Postgres oferece **Row-Level Security (RLS)**, que aplica o filtro por `company_id` dentro do próprio banco, mesmo que o código esqueça.

Não entra no MVP, porque exige definir a empresa da sessão em cada conexão (`SET app.company_id = ...`), o que precisa de cuidado extra com o pooler do Neon. Fica registrado como a próxima camada de proteção quando o número de restaurantes crescer.

---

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