# Regra — Contrato da API (backend ↔ frontend)

**Status:** obrigatória · **Escopo:** `backend/src/**/router.py`, `schema.py`, `errors.py`; `frontend/src/shared/api/`, `features/*/service.ts`, `schemas/`, `composables/` · **Origem:** Spec CORE-01; padrões consolidados das specs `auth` (04–08, 13–15) e `team` (01–05); decisão do usuário (2026-10-05); acordo do `inventory`, decisão 18 (2026-10-07).

Esta regra cobre o **formato** da conversa entre frontend e backend: URLs, métodos, códigos HTTP, corpo de sucesso e de erro. Onde cada arquivo fica e o que cada camada faz estão em `backend-architecture.md` e `frontend-architecture.md`.

Se esta regra e uma spec divergirem, a spec ativa vence. Nesse caso, pare e pergunte se a regra deve ser atualizada.

---

## 1. URLs

1. Todo router de módulo usa `APIRouter(prefix="/api/v1/{module}", tags=["{module}"])`. `/health` (com banco) e `/ping` (sem banco, CORE-05) são as únicas rotas fora de `/api/v1` (infraestrutura).
2. Recursos no **plural** e em **kebab-case**: `/team/members`, `/members/{member_id}/temporary-password`.
3. Id no path tipado como `uuid.UUID` e nomeado `{recurso}_id` (`member_id`), nunca `id` solto.
4. Rotas estáticas (`/members/summary`) são declaradas **antes** das rotas com `/{member_id}` no mesmo router. Senão o FastAPI tenta ler `summary` como UUID.
5. **Dado pessoal ou sensível nunca vai em path nem em query string** (e-mail, telefone, senha, token). Ele aparece em logs de acesso e no histórico do navegador. Use `POST` com o dado no corpo, como `POST /team/members/check-email` (acordo do `team`, decisão 7). Exceção única: o token do acesso por link vai no **fragmento** (`#token=`) de uma URL do **frontend**, que o navegador não envia a servidor nenhum; nunca em path, query ou URL da API ([ADR-001 do auth](../docs/auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md)).
6. Campos JSON e parâmetros de query em **snake_case** nos dois sentidos (`is_active`, `page_size`). O frontend não converte para camelCase.

## 2. Métodos e códigos de sucesso

| Operação | Método e rota | Sucesso | Corpo |
|----------|---------------|---------|-------|
| Listar | `GET /{recursos}` | `200` | `PaginatedResponse[T]` |
| Ler um | `GET /{recursos}/{id}` | `200` | `SuccessResponse[T]` |
| Criar | `POST /{recursos}` | `201` (`status_code=status.HTTP_201_CREATED`) | `SuccessResponse[T]` com o recurso criado |
| Alterar | `PATCH /{recursos}/{id}` (ou `/{id}/{campo}` quando a mudança tem regra própria, como `/role` e `/status`) | `200` | `SuccessResponse[T]` com o recurso **já alterado** |
| Apagar | `DELETE /{recursos}/{id}` | `204` | Sem corpo (`return Response(status_code=204)`) |
| Ação que não é CRUD | `POST /{recursos}/{id}/{acao-em-kebab}` | `200` (ou `201` se cria algo) | `SuccessResponse[T]` |

- Não usamos `PUT`. Alteração é sempre parcial (`PATCH`), e o schema de entrada tem só os campos alteráveis. Exceção única: `PUT /api/v1/operational/me/pin`, que cadastra ou substitui o PIN inteiro (Operational 02, decisão do usuário em 2026-11-13).
- Toda rota com corpo declara `response_model=...`, para o Swagger mostrar o contrato real.
- O router embrulha (`SuccessResponse(data=...)`, `PaginatedResponse.build(...)`). O service devolve DTO e não conhece o envelope.

## 3. Corpo de sucesso (Spec CORE-01)

```
{ "success": true, "data": T }
{ "success": true, "data": [T], "meta": { "page", "page_size", "total_items", "total_pages" } }
```

- Schemas de entrada têm sufixo `Request` (corpo) ou `Query` (query string) e usam `extra="forbid"`. Schemas de saída têm sufixo `Out` (`TeamMemberOut`). O `auth` usa `*Response` (`AuthResponse`) por ser anterior a esta regra. Não renomeie sem spec.
- **Decimais** (quantidade, dinheiro, custo): string em ponto fixo nos dois sentidos (`"1234.500"`), sem expoente nem separador de milhar. A entrada recusa número JSON, porque o Pydantic converte números grandes por `float` e perde precisão (conferido em 2026-10-07). Use `Annotated[Decimal, DecimalText, Field(...)]` (`core/validators`). A saída tem casas fixas por tipo de valor, definidas na spec. O frontend valida com `z.string()` e não faz conta com `Number`.
- Datas e horas: `datetime` com fuso (`DateTime(timezone=True)` no banco), serializado em ISO 8601 pelo Pydantic. Nunca string montada à mão.
- A saída nunca traz `company_id`, hash, token de outro usuário ou campo interno que a tela não usa.

## 4. Listas e paginação

1. Toda lista é paginada. O schema de query **herda de `PaginationParams`** (`page` ≥ 1, padrão 1; `page_size` de 1 a 100, padrão 20) e soma os filtros: `class ListMembersQuery(PaginationParams)`.
2. Os filtros ficam no **mesmo** model de query (`Annotated[ListXQuery, Query()]`): o FastAPI aceita um único model de query por rota.
3. Filtros são opcionais. Texto em branco vira `None` (validator no schema), e a busca textual se chama `search`, com `max_length`.
4. A resposta é montada com `PaginatedResponse.build(items, total, query)`.
5. O frontend só envia os filtros preenchidos.
6. **Ordenação.** Quando a lista aceita ordenação, o parâmetro é `sort`, com o campo em `snake_case` (crescente) ou precedido de `-` (decrescente). Os valores aceitos ficam num enum do schema de query de cada rota; valor fora dele é `422`. Sem `sort`, a lista tem ordem fixa documentada na spec, sempre com `id` como último desempate.
7. **Lista sem paginação.** Só para opções de seleção com tamanho limitado por uma regra de negócio da spec (ex.: até 200 categorias por empresa, Inventory 01). Resposta `SuccessResponse[list[T]]`, em rota própria (`/{recursos}/options`), ou resultado com limite fixo declarado na spec (ex.: até 5 nomes parecidos em `/items/similar`, Inventory 02).

## 5. Erros

### 5.1. Corpo (Spec CORE-01)

```
{ "success": false, "error": { "code", "message", "field", "details": [{ "field", "message" }] } }
```

- `code`: `UPPER_SNAKE_CASE`, **estável**. É o que o frontend usa na lógica. Mudar um código já publicado é mudança de contrato (§7).
- `message`: em PT-BR, pronta para exibir ao usuário final.
- `field`: nome do campo da API (snake_case) quando o erro é de um campo do formulário. Senão, `null`.
- `details`: erros por campo. Hoje vem preenchido só no `VALIDATION_ERROR`.

### 5.2. Backend

1. Erro de negócio = função-fábrica no `errors.py` do módulo, que devolve uma subclasse de `AppError` de `core/errors.py` (`NotFoundError`, `ConflictError`...) com `code` e `message` próprios. O service lança o erro e não monta status nem corpo.
2. Nunca `HTTPException` em service ou repository. Exceção inesperada sobe sem tratamento: o handler global responde `500 INTERNAL_ERROR` e registra no log.
3. O mesmo significado usa o mesmo código, mesmo em módulos diferentes (`EMAIL_ALREADY_REGISTERED` no cadastro e no `team`).

### 5.3. Qual status usar

| Status | Quando | Exemplos |
|--------|--------|----------|
| `401` | Sem autenticação válida (token ausente, expirado, credencial errada) | `UNAUTHORIZED`, `INVALID_CREDENTIALS` |
| `403` | Autenticado, mas sem permissão para a ação (papel, regra de acesso) | `FORBIDDEN`, `CANNOT_MODIFY_SELF` |
| `404` | Recurso não existe **ou é de outra empresa** (nunca `403` nesse caso: não revela que existe) | `MEMBER_NOT_FOUND` |
| `409` | Conflito com o estado atual: duplicidade, regra de estado | `MEMBER_ALREADY_EXISTS`, `LAST_ADMIN_CANNOT_BE_REMOVED` |
| `423` | Bloqueio temporário por excesso de tentativas. `details` traz `{ "field": "locked_until", "message": "<ISO 8601>" }` | `PAIRING_BLOCKED`, `OPERATOR_BLOCKED`, `DEVICE_BLOCKED` (Modo Operacional) |
| `422` | Entrada inválida. O FastAPI gera `VALIDATION_ERROR` sozinho. Regra de negócio ligada a **um campo** também usa `422`, com código próprio e `field` | `VALIDATION_ERROR`, `PASSWORD_REUSED` |
| `500` | Falha inesperada. Nunca lançado de propósito | `INTERNAL_ERROR` |

`400` (`BadRequestError`) existe no `core`, mas ainda não tem uso. Antes de usá-lo, veja se o caso não é `422` ou `409`.

### 5.4. Frontend

1. **Só `toApiError` (`shared/api/errors.ts`) lê o corpo de erro.** Ele devolve um `ApiError` com `status`, `code`, `message` e `fields` (mapa campo → mensagem, juntando `field` e `details`).
2. Composables decidem pelo **`code`**, nunca pelo texto da `message` e nunca só pelo `status`. Errado: `if (error.status === 404) ...`. Certo: `if (error.code === 'MEMBER_NOT_FOUND') ...` (o mesmo `404` pode vir de outro recurso, e o `code` é o que o contrato garante).
3. `fields` alimenta os erros do formulário. Nomes de campo da API (snake_case) são traduzidos para os campos do form no composable, quando forem diferentes.
4. Código sem tratamento específico mostra a `message` do servidor. Códigos locais do cliente (`NETWORK_ERROR`, `INVALID_RESPONSE`, `UNKNOWN`) têm `status` 0.

## 6. Consumo no frontend (`service.ts`)

1. Uma função por endpoint. Caminhos relativos a `/api/v1` (o `baseURL` do cliente já tem o prefixo): `http.get('/team/members')`.
2. Toda resposta é validada com o envelope inteiro: `successEnvelope(schema)` ou `paginatedEnvelope(schema)` de `shared/api/envelope.ts`. O service devolve só `data` (ou `{ data, meta }` em listas).
3. O schema zod da resposta espelha o schema `Out` do backend, campo a campo (snake_case).
4. Id em URL passa por `encodeURIComponent`.

## 7. Mudança de contrato

1. Alterar um schema `Out`, um código de erro ou uma rota exige ajustar **na mesma spec** o backend, o schema zod e o service do frontend, com testes dos dois lados.
2. Remover ou renomear campo, rota ou código já publicado é **mudança que quebra**: pare e pergunte antes. Acrescentar campo opcional na saída não quebra.
3. Módulo cujas respostas carregam dado pessoal ou segredo entra em `NO_STORE_PREFIXES` (`backend/src/main.py`), que aplica `Cache-Control: no-store`.

### 7.1. Upload de arquivo (ADR-002 do `sales`)

Todo corpo é JSON, com **uma exceção**: `POST /api/v1/sales/imports` (`multipart/form-data`). Regras para uma rota multipart:

1. A rota recebe só `request: Request` e lê o corpo com `MultiPartParser` e um teto por soma de blocos (o FastAPI com `UploadFile` lê tudo antes da rota; `request.form(max_part_size=)` não limita arquivo). Corpo acima do teto → `422` com código próprio, sem ler o resto.
2. Erros de formato, tamanho e conteúdo são `422` com código do módulo (`IMPORT_*`).
3. O arquivo não é guardado; só o que a spec do módulo disser.
4. No cliente HTTP, a chamada passa `headers: { 'Content-Type': undefined }` (o padrão JSON do cliente faria o `axios` enviar o `FormData` como JSON) e um `timeout` maior.

---

## 8. Checklist rápido ao criar ou alterar um endpoint

- [ ] Rota em `/api/v1/{module}/{recursos}` no plural e em kebab-case, sem dado pessoal na URL?
- [ ] Método e status de sucesso conforme a tabela da §2, com `response_model`?
- [ ] Lista paginada com query herdando `PaginationParams`?
- [ ] Erros via fábrica do `errors.py` do módulo, com `code` estável e status conforme a §5.3?
- [ ] Registro de outra empresa → `404`?
- [ ] Frontend valida o envelope com zod e decide pelo `code`?

---

## 9. Decisões pendentes

Nenhuma no momento. As três da primeira versão (decimais, ordenação e lista sem paginação) foram fechadas pelo acordo do `inventory` (decisão 18) e estão nas §3 e §4.
