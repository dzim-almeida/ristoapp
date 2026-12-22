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

Criar o módulo `team` no backend e as duas leituras da tela de equipe, só para admins e só da empresa do token: `GET /api/v1/team/members` (lista paginada com filtros e busca) e `GET /api/v1/team/members/summary` (contadores). Sem tabelas próprias: os dados vêm do `auth` pelo contrato da Spec 13.

## 2. Escopo

- **Dentro:** estrutura de `backend/src/modules/team/` e registro do router; `Cache-Control: no-store` também em `/api/v1/team/*` (decisão 8); listagem e resumo com status derivado `active`/`pending`/`inactive`.
- **Fora:** cadastro e `check-email` (Team 02); cargo, status, edição, nova senha e exclusão (Team 03); tela (Team 04); `team/database/`, `team/public.py` (sem tabelas, ninguém importa o módulo) e `team/errors.py` (nenhuma leitura desta spec tem erro de negócio próprio; nasce na Team 02).

## 3. Arquivos afetados

```
backend/src/main.py                         # ALTERAR — include_router(team); no-store em /api/v1/team (§6.4)
backend/src/modules/team/{__init__,router,schema,service}.py   # CRIAR
backend/tests/modules/team/{__init__,conftest,test_list_members}.py   # CRIAR (conftest: fábrica de membros e login admin/estoquista)
specs/README.md                             # ALTERAR — módulo team na tabela de módulos
```

Nenhum arquivo do `auth` muda. O `team` importa **só** `src.modules.auth.public` (regra de backend §4; `tests/test_architecture.py` cobre).

## 4. Contrato da API

Prefixo `/api/v1/team`. Todas as rotas exigem `Authorization: Bearer <access_token>` de um admin (`AdminContext`, Spec 08 §4): sem token `401 ACCESS_TOKEN_INVALID`; outro cargo `403 FORBIDDEN_ROLE`.

### 4.1. `GET /api/v1/team/members`

Resposta `200`: `PaginatedResponse[TeamMemberOut]`.

| Parâmetro | Tipo | Padrão | Regra |
|-----------|------|--------|-------|
| `page` | `int` | `1` | CORE-01 §4.2 |
| `page_size` | `int` | `20` | 1 a 100 |
| `role` | `admin` \| `stockist` \| `cook` | — | Filtro "Todos os Cargos" |
| `status` | `active` \| `pending` \| `inactive` | — | Filtro "Todos os Status" |
| `search` | `str` | — | Nome ou e-mail, sem diferenciar maiúsculas; espaços nas pontas removidos; vazio = sem busca; até 100 caracteres |

Valor fora da lista, `search` > 100 ou parâmetro desconhecido: `422 VALIDATION_ERROR` (campo em `details`).

`TeamMemberOut` (`meta`: `page`, `page_size`, `total_items`, `total_pages`):

| Campo | Origem | Uso |
|-------|--------|-----|
| `id` | `company_members.id` | Identifica o membro nas ações da Team 03 |
| `user_id` | `users.id` | A tela compara com o logado ("Você" e cadeado) |
| `name`, `email` | `users` | Coluna "Colaborador" e iniciais do avatar |
| `phone` | `users.phone` (só dígitos), pode ser `null` | Edição (Team 03/04) |
| `role` | `company_members.role` | Coluna "Cargo" |
| `status` | Derivado (§6.2) | Coluna "Status": "Ativo", "Aguardando primeiro acesso", "Inativo" |
| `joined_at` | `company_members.joined_at` | Coluna "Data de entrada" |

**Ordenação fixa** (decisão 21): vínculos ativos primeiro (pendentes contam como ativos), depois `joined_at` crescente, `id` como desempate. Sem parâmetro de ordenação. "Exibindo N membros" = `meta.total_items`.

### 4.2. `GET /api/v1/team/members/summary`

Resposta `200`: `SuccessResponse[TeamSummaryOut]`, `data` = `{ "total": 8, "admin": 2, "stockist": 3, "cook": 3 }`

- Conta **só vínculos ativos**, pendentes incluídos (decisão 20); inativos ficam fora.
- `total` = soma dos três cargos; cargo sem ninguém vem `0`, nunca ausente.
- Não muda com os filtros da lista (empresa inteira).

## 5. Schemas — `team/schema.py`

- `MemberStatus(StrEnum)`: `active`, `pending`, `inactive`. É da API do `team`; o service converte para o `MemberStatusFilter` do `auth` (Spec 13 §6.2, mesmos três valores), para não depender de nome interno do `auth`.
- `ListMembersQuery` (`extra="forbid"`): `role: CompanyRole | None`, `status: MemberStatus | None`, `search: str | None` (`strip_whitespace`, `max_length=100`; validador converte `""` em `None`).
- `TeamMemberOut`: `id`, `user_id` (UUID), `name`, `email`, `phone: str | None`, `role: CompanyRole`, `status: MemberStatus`, `joined_at: datetime`.
- `TeamSummaryOut`: `total`, `admin`, `stockist`, `cook` (int).
- `ListMembersQuery` e `PaginationParams` são dois *query models* (`Annotated[..., Query()]`), como na CORE-01 §5.1.

## 6. Especificação técnica

### 6.1. `team/service.py`

- `list_members(session, ctx, query, params)` chama `auth.list_members(session, company_id=ctx.company_id, filters=auth.MemberFilters(role, status=_to_auth_status(query.status), search), params)` e devolve `(itens convertidos por _to_out, total)`.
- `get_summary(session, ctx)` chama `auth.count_active_members_by_role(session, company_id=ctx.company_id)`, preenche `0` para cargo ausente e soma o `total`.
- `auth` = `from src.modules.auth import public as auth`. O `company_id` vem **só** do `SecurityContext` (Spec 08 §5.2, Regra 1); nenhum parâmetro da rota aceita empresa. Leituras não fazem `commit`.

### 6.2. Status derivado

| `is_active` | `must_change_password` | `status` |
|-------------|------------------------|----------|
| `true` | `false` | `active` |
| `true` | `true` | `pending` |
| `false` | qualquer | `inactive` |

Desativado vale mais que pendente (pendente desativado = "Inativo"), como no filtro do `auth` (Spec 13 §6.2).

### 6.3. `team/router.py`

- `router = APIRouter(prefix="/team", tags=["team"])`; `GET /members` (`PaginatedResponse[TeamMemberOut]`) e `GET /members/summary` (`SuccessResponse[TeamSummaryOut]`), ambas com `ctx: AdminContext` e `db = Depends(get_db)`; cada rota chama um método do service. Registrado no `main.py` com o prefixo `/api/v1`.
- `/members/summary` é declarada **antes** de qualquer `/members/{member_id}` (Team 03), para o FastAPI não ler `summary` como um id.

### 6.4. `Cache-Control: no-store` — `main.py`

`NO_STORE_PREFIXES = ("/api/v1/auth", "/api/v1/team")`; o middleware da Spec 08 §6 põe `Cache-Control: no-store` nos dois (a listagem traz e-mail e telefone; a Team 02 devolve a senha provisória).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Status como enum de três valores, não `is_active` + `must_change_password` | A tela tem três selos e um filtro de três opções; o frontend não conhece a precedência |
| D2 | Filtro `status` no lugar do `is_active` do plano original (`docs/team/archive/PLANO-ORIGINAL.md` §14) | `is_active` não filtra pendentes |
| D3 | Resumo separado da lista | Contadores são da empresa inteira e não mudam com filtros |
| D4 | `phone` na lista | A edição (Team 03) abre sem rota de detalhe; só admins da mesma empresa veem |
| D5 | Sem `team/errors.py`, `team/database/`, `team/public.py` por enquanto | YAGNI (regra de backend §4.2). Cada um nasce quando houver uso |
| D6 | Ordenação fixa, sem parâmetro | Decisão 21. Ordenar por coluna fica para quando a tela pedir |

**Divergências do Figma** (valem para a Team 04): abas "Notificações" e "Sistema & Segurança" não existem (decisão 24); "Chef Executivo" na sidebar é exemplo (decisão 27); "Total de Colaboradores" = 8 com 6 linhas é dado de exemplo: aqui o total conta ativos e a lista mostra todos.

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
