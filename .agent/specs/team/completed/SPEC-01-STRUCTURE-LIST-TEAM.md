# Team 01 — Estrutura do módulo e listagem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-01) — revisão 1 |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 13 (contrato de membros), CORE-01 |
| Bloqueia     | Team 02, Team 03, Team 04 |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 1, 8, 20, 21; Figma "Gestão de Equipe - RistoApp (Light)" (`225-2`, [`LINKS.md`](../../../docs/team/figma/LINKS.md)) |

> **Revisão 1 (2026-10-01) — implementação:** (1) **um só query model:** o FastAPI 0.141 não aceita dois `Annotated[..., Query()]` na mesma rota (os dois viram campos obrigatórios), então o `ListMembersQuery` herda do `PaginationParams` e é passado como `params` ao `auth.list_members` e ao `PaginatedResponse.build`; o `extra="forbid"` continua recusando parâmetros desconhecidos (caso 21). (2) O router usa `prefix="/api/v1/team"` e é registrado sem prefixo, como o do `auth`. (3) Sem `__init__.py` em `src/modules/team/` e em `tests/modules/team/`, seguindo o padrão atual (os pacotes do `auth` também não têm). (4) `NO_STORE_PREFIXES` fica no nível do módulo em `main.py`.

---

## 1. Objetivo

Criar o módulo `team` no backend e as duas leituras que alimentam a tela de equipe:

- `GET /api/v1/team/members`: lista paginada dos membros da empresa, com filtros por cargo e status e busca por nome ou e-mail;
- `GET /api/v1/team/members/summary`: os contadores do topo da tela (total e um por cargo).

Tudo restrito a admins e à empresa do token. O módulo não tem tabelas próprias: os dados vêm do `auth` pelo contrato da Spec 13.

## 2. Escopo

**Dentro do escopo**
- Estrutura do módulo `backend/src/modules/team/` e registro do router.
- `Cache-Control: no-store` também em `/api/v1/team/*` (decisão 8).
- Listagem e resumo, com o status derivado `active` / `pending` / `inactive`.

**Fora do escopo**
- Cadastro e `check-email` (Team 02).
- Troca de cargo, status, edição, nova senha e exclusão (Team 03).
- Tela (Team 04).
- `team/database/` e `team/public.py`: o módulo não tem tabelas próprias (decisão 1) e nenhum outro módulo o importa.
- `team/errors.py`: nenhuma leitura desta spec tem erro de negócio próprio. O arquivo nasce na Team 02.

---

## 3. Arquivos afetados

```
backend/src/
├── main.py                       # ALTERAR — include_router(team) e no-store em /api/v1/team (§6.4)
└── modules/team/
    ├── __init__.py               # CRIAR
    ├── router.py                 # CRIAR — GET /members, GET /members/summary
    ├── schema.py                 # CRIAR — filtros e respostas (§5)
    └── service.py                # CRIAR — list_members, get_summary (§6)
backend/tests/modules/team/
├── __init__.py                   # CRIAR
├── conftest.py                   # CRIAR — fábrica de membros e login de admin/estoquista
└── test_list_members.py          # CRIAR
specs/README.md                   # ALTERAR — módulo team na tabela de módulos
```

Nenhum arquivo do `auth` muda. O `team` importa **só** `src.modules.auth.public` (regra de backend §4); o `tests/test_architecture.py` já cobre isso.

---

## 4. Contrato da API

Prefixo `/api/v1/team`. Todas as rotas exigem `Authorization: Bearer <access_token>` de um **admin** (`AdminContext`, Spec 08 §4). Sem token: `401 ACCESS_TOKEN_INVALID`. Outro cargo: `403 FORBIDDEN_ROLE`.

### 4.1. `GET /api/v1/team/members`

**Query**

| Parâmetro | Tipo | Padrão | Regra |
|-----------|------|--------|-------|
| `page` | `int` | `1` | CORE-01 §4.2 |
| `page_size` | `int` | `20` | 1 a 100 |
| `role` | `admin` \| `stockist` \| `cook` | — | Filtro "Todos os Cargos" |
| `status` | `active` \| `pending` \| `inactive` | — | Filtro "Todos os Status" |
| `search` | `str` | — | Nome ou e-mail, sem diferenciar maiúsculas. Espaços nas pontas são removidos; vazio vira "sem busca". Até 100 caracteres |

Valor fora da lista ou `search` acima de 100 caracteres: `422 VALIDATION_ERROR`, com o campo em `details`.

**Response `200`** (`PaginatedResponse[TeamMemberOut]`)

```json
{
  "success": true,
  "data": [
    {
      "id": "6b1f…",
      "user_id": "3fa8…",
      "name": "Beatriz Helena Lima",
      "email": "beatriz.lima@ristoapp.com",
      "phone": "11987654321",
      "role": "admin",
      "status": "active",
      "joined_at": "2024-06-15T12:00:00Z"
    }
  ],
  "meta": { "page": 1, "page_size": 20, "total_items": 6, "total_pages": 1 }
}
```

| Campo | Origem | Uso na tela |
|-------|--------|-------------|
| `id` | `company_members.id` | Identifica o membro nas ações da Team 03 |
| `user_id` | `users.id` | A tela compara com o usuário logado para o selo "Você" e o cadeado |
| `name`, `email` | `users` | Coluna "Colaborador" e iniciais do avatar |
| `phone` | `users.phone` (só dígitos) | Edição de dados (Team 03/04). Pode ser `null` |
| `role` | `company_members.role` | Coluna "Cargo" |
| `status` | Derivado (§6.2) | Coluna "Status": "Ativo", "Aguardando primeiro acesso", "Inativo" |
| `joined_at` | `company_members.joined_at` | Coluna "Data de entrada" |

**Ordenação fixa:** vínculos ativos primeiro (pendentes contam como ativos), depois `joined_at` crescente e `id` como desempate (decisão 21). Sem parâmetro de ordenação no MVP.

**"Exibindo N membros"** do Figma é o `meta.total_items`.

### 4.2. `GET /api/v1/team/members/summary`

**Response `200`** (`SuccessResponse[TeamSummaryOut]`)

```json
{
  "success": true,
  "data": { "total": 8, "admin": 2, "stockist": 3, "cook": 3 }
}
```

- Conta **só vínculos ativos**, incluindo pendentes (decisão 20). Inativos ficam fora.
- `total` é a soma dos três cargos. Cargo sem ninguém vem `0`, nunca ausente.
- Não muda com os filtros da lista: são os números da empresa inteira.

---

## 5. Schemas — `team/schema.py`

```python
class MemberStatus(StrEnum):
    ACTIVE = "active"
    PENDING = "pending"
    INACTIVE = "inactive"


class ListMembersQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: CompanyRole | None = None
    status: MemberStatus | None = None
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class TeamMemberOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    status: MemberStatus
    joined_at: datetime


class TeamSummaryOut(BaseModel):
    total: int
    admin: int
    stockist: int
    cook: int
```

- O `MemberStatus` é da API do `team`. O filtro do `auth` (`MemberStatusFilter`, Spec 13 §6.2) tem os mesmos três valores, e o service converte um no outro, para a API do `team` não depender de um nome interno do `auth`.
- `ListMembersQuery` e `PaginationParams` são dois *query models* (`Annotated[..., Query()]`), como na CORE-01 §5.1.

---

## 6. Especificação técnica

### 6.1. `team/service.py`

```python
async def list_members(
    session: AsyncSession, ctx: SecurityContext, query: ListMembersQuery, params: PaginationParams,
) -> tuple[list[TeamMemberOut], int]:
    items, total = await auth.list_members(
        session,
        company_id=ctx.company_id,
        filters=auth.MemberFilters(
            role=query.role,
            status=_to_auth_status(query.status),
            search=query.search,
        ),
        params=params,
    )
    return [_to_out(item) for item in items], total


async def get_summary(session: AsyncSession, ctx: SecurityContext) -> TeamSummaryOut:
    counts = await auth.count_active_members_by_role(session, company_id=ctx.company_id)
    by_role = {role: counts.get(role, 0) for role in CompanyRole}
    return TeamSummaryOut(
        total=sum(by_role.values()),
        admin=by_role[CompanyRole.ADMIN],
        stockist=by_role[CompanyRole.STOCKIST],
        cook=by_role[CompanyRole.COOK],
    )
```

- `auth` aqui é `src.modules.auth.public` (`from src.modules.auth import public as auth`).
- O `company_id` vem **só** do `SecurityContext` (Spec 08 §5.2, Regra 1). Nenhum parâmetro da rota aceita empresa.
- Leituras não fazem `commit`.

### 6.2. Status derivado

```python
def _status(info: auth.MemberInfo) -> MemberStatus:
    if not info.is_active:
        return MemberStatus.INACTIVE
    if info.must_change_password:
        return MemberStatus.PENDING
    return MemberStatus.ACTIVE
```

| `is_active` | `must_change_password` | `status` |
|-------------|------------------------|----------|
| `true` | `false` | `active` |
| `true` | `true` | `pending` |
| `false` | qualquer | `inactive` |

O vínculo desativado vale mais que a pendência: para a tela, um pendente desativado é "Inativo". É a mesma regra do filtro do `auth` (Spec 13 §6.2).

### 6.3. `team/router.py`

```python
router = APIRouter(prefix="/team", tags=["team"])


@router.get("/members", response_model=PaginatedResponse[TeamMemberOut])
async def list_members(
    ctx: AdminContext,
    query: Annotated[ListMembersQuery, Query()],
    params: Annotated[PaginationParams, Query()],
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[TeamMemberOut]:
    items, total = await service.list_members(db, ctx, query, params)
    return PaginatedResponse.build(items, total, params)


@router.get("/members/summary", response_model=SuccessResponse[TeamSummaryOut])
async def get_summary(ctx: AdminContext, db: AsyncSession = Depends(get_db)) -> SuccessResponse[TeamSummaryOut]:
    return SuccessResponse(data=await service.get_summary(db, ctx))
```

- `/members/summary` é declarada **antes** de qualquer rota `/members/{member_id}` (Team 03), para o FastAPI não tentar ler `summary` como um id.
- O router é registrado no `main.py` com o mesmo prefixo `/api/v1` dos outros módulos.

### 6.4. `Cache-Control: no-store` — `main.py`

O middleware da Spec 08 §6 passa a cobrir os dois prefixos:

```python
NO_STORE_PREFIXES = ("/api/v1/auth", "/api/v1/team")

if request.url.path.startswith(NO_STORE_PREFIXES):
    response.headers["Cache-Control"] = "no-store"
```

A listagem traz e-mail e telefone, e a Team 02 devolve a senha provisória. Nada disso deve ficar em cache de navegador ou de proxy.

---

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Status como enum de três valores (`active`/`pending`/`inactive`), e não `is_active` + `must_change_password` | A tela tem três selos e um filtro com três opções. O frontend não precisa conhecer a regra de precedência |
| D2 | Filtro `status` no lugar do `is_active` do plano original (`docs/team/archive/PLANO-ORIGINAL.md` §14) | O `is_active` não consegue filtrar os pendentes |
| D3 | Resumo separado da lista | Os contadores são da empresa inteira e não mudam com os filtros; a lista é paginada |
| D4 | `phone` na lista | A edição de dados (Team 03) abre com os valores atuais sem uma rota de detalhe. Só admins da mesma empresa veem |
| D5 | Sem `team/errors.py`, `team/database/` e `team/public.py` por enquanto | YAGNI (regra de backend §4.2). Cada um nasce quando houver uso |
| D6 | Ordenação fixa, sem parâmetro | Decisão 21. Ordenar por coluna fica para quando a tela pedir |

**Divergências do Figma registradas** (valem para a Team 04): as abas "Notificações" e "Sistema & Segurança" não existem (decisão 24); "Chef Executivo" na sidebar é só exemplo (decisão 27); no Figma, "Total de Colaboradores" = 8 com 6 linhas na lista, o que é só dado de exemplo: aqui o total conta ativos e a lista mostra todos.

---

## 8. Critérios de aceite

- [x] O módulo `team` existe com `router.py`, `schema.py` e `service.py`, registrado no `main.py`, e importa do `auth` só o `public.py`.
- [x] As duas rotas exigem admin: sem token `401`, estoquista ou cozinheiro `403`.
- [x] A lista só traz membros da empresa do token.
- [x] O status de cada membro segue a tabela da §6.2.
- [x] Os filtros `role`, `status` e `search` funcionam sozinhos e combinados; `%` e `_` na busca são literais.
- [x] A ordenação segue a §4.1 e a paginação segue a CORE-01 (`meta` certo, página além do fim devolve lista vazia).
- [x] Parâmetros inválidos e parâmetros extras geram `422 VALIDATION_ERROR`.
- [x] O resumo conta só vínculos ativos (pendentes incluídos), sempre com os quatro campos.
- [x] Respostas de `/api/v1/team/*`, inclusive erros, têm `Cache-Control: no-store`; as de `/api/v1/auth/*` continuam com o header.

## 9. Casos de teste

Arquivo: `tests/modules/team/test_list_members.py`. Membros criados pelo `create_member_user` da Spec 13 (pendentes) e ajustados direto no banco quando o caso pede ativo ou inativo. Duas empresas em todos os casos de isolamento.

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | `GET /members` sem token | `401 ACCESS_TOKEN_INVALID` |
| 02 | `GET /members` com estoquista e com cozinheiro | `403 FORBIDDEN_ROLE` |
| 03 | `GET /members/summary` com cozinheiro | `403 FORBIDDEN_ROLE` |
| 04 | Admin da empresa A com membros em A e em B | Só os membros de A |
| 05 | Conferir campos de um item | `id`, `user_id`, `name`, `email`, `phone`, `role`, `status`, `joined_at` |
| 06 | Membro ativo verificado, pendente, inativo e pendente inativo | `active`, `pending`, `inactive`, `inactive` |
| 07 | Ordenação com ativos e inativos em datas misturadas | Ativos (pendentes incluídos) antes, depois `joined_at` crescente |
| 08 | `role=cook` | Só cozinheiros |
| 09 | `status=pending` | Só pendentes ativos |
| 10 | `status=inactive` | Inativos, pendentes desativados incluídos |
| 11 | `search=BEATRIZ` | Encontra "Beatriz Helena Lima" |
| 12 | `search` por parte do e-mail | Encontra pelo e-mail |
| 13 | `search=%` e `search=_` | Só nomes ou e-mails que contêm o caractere literal |
| 14 | `search="   "` | Mesma resposta de sem busca |
| 15 | `role=cook&status=active&search=ma` | Os três filtros combinados |
| 16 | `page_size=2` com 5 membros | 2 itens; `meta.total_items = 5`, `total_pages = 3` |
| 17 | `page=10` com 5 membros | `200`, `data = []` |
| 18 | `role=manager` | `422`, `details[].field = "role"` |
| 19 | `status=deleted` | `422`, `details[].field = "status"` |
| 20 | `search` com 101 caracteres | `422`, `details[].field = "search"` |
| 21 | Parâmetro desconhecido (`company_id=…`) | `422` |
| 22 | Resumo com 2 admins, 3 estoquistas (1 pendente), 3 cozinheiros e 2 inativos | `{ total: 8, admin: 2, stockist: 3, cook: 3 }` |
| 23 | Resumo de empresa só com o admin | `{ total: 1, admin: 1, stockist: 0, cook: 0 }` |
| 24 | Resumo não conta membros de outra empresa | — |
| 25 | Headers de `GET /members` (`200`) e de um `403` | `Cache-Control: no-store` |
| 26 | `POST /api/v1/auth/login` com corpo inválido | Continua com `Cache-Control: no-store` |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).

> **Revisão 2 (2026-12-01):** [Auth 18](../../auth/completed/SPEC-18-COMPANY-PROFILE-AUTH.md) D5: o helper `_blank_to_none` do `team/schema.py` foi para o `core` (`blank_to_none` em `core/validators/types.py`), e o `team` passa a importá-lo de lá. Comportamento igual.
