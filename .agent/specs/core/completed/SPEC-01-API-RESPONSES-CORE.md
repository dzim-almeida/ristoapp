# Spec CORE-01 — Padrão de respostas da API

| Campo        | Valor                                                                 |
|--------------|-----------------------------------------------------------------------|
| Status       | Concluída (2026-09-24)                                                |
| Camada       | Backend (FastAPI) — `src/core/`                                       |
| Dependências | Nenhuma                                                               |
| Bloqueia     | Specs auth 04 a 09 (formato de sucesso e de erro), módulo `inventory` |
| Referência   | Decisão do usuário (2026-09-24): envelope em toda a API, com `success` |

> **Revisão 1 (2026-09-24):** o import `src.core...` quebrava o `fastapi dev ./src/main.py` (`No module named 'src'`). Por decisão do usuário, a unificação dos imports em `src.` foi antecipada para esta spec: criado `src/__init__.py` (o CLI do FastAPI passa a importar `src.main:app` com `backend/` no path, sem mudar o comando), `main.py` passou a usar `from src.core...` e os loggers de `core/logging.py` foram renomeados para `src.core`, `src.modules.auth` e `src.modules.inventory`. A seção 8 foi atualizada.

---

## 1. Objetivo

Definir e implementar, em `src/core/`, **um contrato único** para todas as respostas da API:

1. sucesso com um recurso (`SuccessResponse[T]`);
2. sucesso com uma lista paginada (`PaginatedResponse[T]`);
3. erro (`ErrorResponse`), seja de negócio (`AppError`), de validação (422), de rota/método ou inesperado (500).

Assim o frontend lê **um formato só**, e todo módulo novo (`inventory`...) já nasce padronizado.

## 2. Escopo

**Dentro do escopo**
- Schemas genéricos em `src/core/schemas.py`.
- `AppError`, subclasses genéricas e handlers globais em `src/core/errors.py`.
- Registro dos handlers e documentação do envelope no Swagger (`src/main.py`).
- Padrão de uso por camada (seção 6).

**Fora do escopo**
- Código do frontend (a Spec 09 recebe nota de revisão; a implementação continua nela).
- `request_id` / correlação de logs.
- Paginação por cursor.
- `/health`: fica **fora** do envelope. É infraestrutura (health check do Render e do Docker), e a Spec 01 já fixa a resposta `{"status": "ok"}`.

---

## 3. Arquivos afetados

```
backend/
├── src/
│   ├── __init__.py          # CRIAR — torna `src` um pacote (Revisão 1)
│   ├── main.py              # ALTERAR — imports `src.`, registrar handlers, documentar ErrorResponse (422/500)
│   └── core/
│       ├── logging.py       # ALTERAR — nomes dos loggers com prefixo `src.` (Revisão 1)
│       ├── schemas.py       # CRIAR — envelopes e paginação
│       └── errors.py        # CRIAR — AppError, subclasses, handlers
└── tests/
    ├── conftest.py          # CRIAR — fixture anyio_backend
    └── core/
        ├── test_schemas.py  # CRIAR
        └── test_errors.py   # CRIAR
```

`core/` não importa nada de `modules/`.

---

## 4. Contrato

### 4.1. Sucesso — `SuccessResponse[T]`

```json
// 200 OK / 201 Created
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": { "id": "3fa8...", "name": "Carlos", "email": "carlos@x.com" },
    "company": { "id": "7d9b...", "trade_name": "Bella", "role": "admin" }
  }
}
```

- `204 No Content` (ex.: logout) continua **sem corpo**.

### 4.2. Sucesso paginado — `PaginatedResponse[T]`

```json
// GET /api/v1/inventory/items?page=2&page_size=20
{
  "success": true,
  "data": [ { "id": "...", "name": "Farinha 00" } ],
  "meta": {
    "page": 2,
    "page_size": 20,
    "total_items": 57,
    "total_pages": 3
  }
}
```

| Regra | Valor |
|-------|-------|
| Estratégia | Offset (`page` + `page_size`) |
| `page` | inteiro ≥ 1, padrão `1` |
| `page_size` | inteiro de 1 a 100, padrão `20` |
| `total_pages` | `ceil(total_items / page_size)`; `0` quando `total_items = 0` |
| `page` além do fim | `200` com `data = []` (não é 404) |
| `page` ou `page_size` fora dos limites | `422` no envelope de erro |

### 4.3. Erro de negócio — `AppError`

```json
// 409 Conflict
{
  "success": false,
  "error": {
    "code": "EMAIL_ALREADY_REGISTERED",
    "message": "Este e-mail já está cadastrado.",
    "field": "email",
    "details": []
  }
}
```

### 4.4. Erro de validação — 422 normalizado

```json
// 422 Unprocessable Content
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Verifique os campos destacados.",
    "field": null,
    "details": [
      { "field": "cnpj",  "message": "CNPJ inválido." },
      { "field": "phone", "message": "Telefone inválido." }
    ]
  }
}
```

- `details[].field` = `loc` sem o primeiro elemento (`body`, `query`, `path`, `header`, `cookie`), unido por `.` (ex.: `company.cnpj`). Se sobrar vazio (corpo inteiro inválido), `field` é `null`.
- O prefixo `"Value error, "` que o Pydantic põe nas mensagens dos validadores é removido.

### 4.5. Erros genéricos

| Situação | Status | `code` | `message` |
|----------|--------|--------|-----------|
| Rota inexistente | 404 | `NOT_FOUND` | "Recurso não encontrado." |
| Método não permitido | 405 | `METHOD_NOT_ALLOWED` | "Método não permitido." |
| Outro `HTTPException` (Starlette/FastAPI) | status original | `HTTP_ERROR` | "Não foi possível processar a requisição." |
| Exceção não tratada | 500 | `INTERNAL_ERROR` | "Ocorreu um erro inesperado. Tente novamente." |

### 4.6. Regras gerais do erro

- `code`: estável, em `UPPER_SNAKE_CASE`. É o que o frontend usa na lógica. **Nunca muda depois de publicado.**
- `message`: PT-BR, pronta para exibir. Pode mudar.
- `field`: campo do request relacionado ao erro, ou `null`.
- `details`: sempre uma lista (vazia quando não há itens).
- Stack trace, SQL, tokens e dados pessoais **nunca** aparecem na resposta. O 500 é logado com `logger.exception`.
- O 422 **não** devolve o `input` que o FastAPI inclui por padrão, para não ecoar senhas nem documentos.
- Headers do erro (ex.: `WWW-Authenticate` da Spec 08, `Allow` do 405) são preservados.

---

## 5. Especificação técnica

### 5.1. `src/core/schemas.py`

| Schema | Campos |
|--------|--------|
| `ErrorDetail` | `field: str \| None`, `message: str` |
| `ErrorBody` | `code: str`, `message: str`, `field: str \| None = None`, `details: list[ErrorDetail] = []` |
| `ErrorResponse` | `success: Literal[False] = False`, `error: ErrorBody` |
| `SuccessResponse[T]` | `success: Literal[True] = True`, `data: T` |
| `PaginationParams` | `page: int = Field(1, ge=1)`, `page_size: int = Field(20, ge=1, le=100)`, propriedade `offset` |
| `PaginationMeta` | `page`, `page_size`, `total_items`, `total_pages` |
| `PaginatedResponse[T]` | `success: Literal[True] = True`, `data: list[T]`, `meta: PaginationMeta`; classmethod `build(items, total_items, params)` |

Generics no estilo PEP 695 (`class SuccessResponse[T](BaseModel)`).

`PaginationParams` é usado como *query model* do FastAPI: `params: Annotated[PaginationParams, Query()]`.

### 5.2. `src/core/errors.py`

- `AppError(Exception)` — `status_code`, `code`, `message`, `field=None`, `details=None`, `headers=None`. Mesma assinatura posicional da Spec 04 §5 (mais `details`), para as fábricas das Specs 04 a 08 continuarem válidas.
- Subclasses com padrão sobrescrevível (`code`, `message`, `field`, `details`, `headers` por keyword):

| Classe | Status | `code` padrão | `message` padrão |
|--------|--------|---------------|------------------|
| `BadRequestError` | 400 | `BAD_REQUEST` | "Requisição inválida." |
| `UnauthorizedError` | 401 | `UNAUTHORIZED` | "Autenticação necessária." |
| `ForbiddenError` | 403 | `FORBIDDEN` | "Você não tem permissão para esta ação." |
| `NotFoundError` | 404 | `NOT_FOUND` | "Recurso não encontrado." |
| `ConflictError` | 409 | `CONFLICT` | "O recurso entra em conflito com o estado atual." |

- Handlers: `AppError`, `RequestValidationError`, `StarletteHTTPException` e `Exception`, registrados por `register_error_handlers(app)`.

### 5.3. `src/main.py`

- `register_error_handlers(app)`.
- `FastAPI(..., responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})`, para o Swagger mostrar o envelope no lugar do `HTTPValidationError` padrão.

---

## 6. Como os módulos usam

| Camada | Faz |
|--------|-----|
| `router.py` | Embrulha: `response_model=SuccessResponse[AuthResponse]` e `return SuccessResponse(data=result)`. Listas: `PaginatedResponse.build(items, total, params)` |
| `service.py` | Devolve DTOs e lança `AppError` (ou subclasses). **Não conhece o envelope** |
| `database/repository.py` | Listagens devolvem `(items, total)` usando `params.offset` e `params.page_size`, sempre com filtro `company_id` |
| `errors.py` do módulo | Fábricas de `AppError` com `code` próprio (Spec 04 §5.1), podendo usar as subclasses |

```python
@router.get("/items", response_model=PaginatedResponse[ItemOut])
async def list_items(
    params: Annotated[PaginationParams, Query()],
    ctx: SecurityContext = Depends(get_security_context),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ItemOut]:
    items, total = await service.list_items(db, ctx, params)
    return PaginatedResponse.build(items, total, params)
```

---

## 7. Critérios de aceite

- [x] Toda resposta de sucesso com corpo segue `{"success": true, "data": ...}`.
- [x] Listas paginadas seguem `{"success": true, "data": [...], "meta": {...}}` com as regras de 4.2.
- [x] `AppError` e subclasses geram `{"success": false, "error": {...}}` com status e headers corretos.
- [x] 422 normalizado com `VALIDATION_ERROR` e `details[]` (campo e mensagem sem prefixo).
- [x] 404 de rota, 405 e 500 seguem o envelope; o 500 não expõe detalhes internos.
- [x] Swagger (`/docs`) mostra `ErrorResponse` nas respostas 422 e 500.
- [x] `core/` não importa de `modules/`.
- [x] Specs 04 a 09 e o índice de auth receberam nota de revisão apontando para esta spec.

## 8. Riscos e pendências

- **Import duplicado de `AppError` (resolvido na Revisão 1):** se o handler fosse registrado com `core.errors.AppError` e um módulo lançasse `src.core.errors.AppError`, seriam classes diferentes e o erro viraria 500. Com `src/__init__.py` e todos os imports em `src.`, existe uma classe só. **Nunca** importar `core...` sem o prefixo `src.`.
- **Nomes dos loggers:** seguem o `__name__` (`src.core.errors`, `src.modules.auth.service`...). Logger novo em `core/logging.py` usa o prefixo `src.`.

## 9. Casos de teste

| # | Cenário | Resultado esperado |
|---|---------|--------------------|
| 01 | `SuccessResponse(data={...})` serializado | `{"success": true, "data": {...}}` |
| 02 | `PaginatedResponse.build` com 57 itens, `page_size=20` | `total_pages = 3` |
| 03 | `PaginatedResponse.build` com 0 itens | `total_pages = 0`, `data = []` |
| 04 | `PaginationParams(page=3, page_size=20).offset` | `40` |
| 05 | `ErrorResponse` serializado | `success = false`, `details = []` |
| 06 | Rota de sucesso com `response_model=SuccessResponse[T]` | `200` no envelope |
| 07 | Rota lança `AppError(409, "X", "msg", field="email")` | `409` no envelope com `code`, `message`, `field` |
| 08 | `AppError` com `headers={"WWW-Authenticate": "Bearer"}` | Header presente na resposta |
| 09 | Rota lança `NotFoundError()` | `404` `NOT_FOUND` com mensagem padrão |
| 10 | Subclasse com `code` e `message` sobrescritos | Valores sobrescritos no corpo |
| 11 | Corpo com campo inválido (validador com `ValueError`) | `422` `VALIDATION_ERROR`, `details[].field` correto, sem `"Value error, "` |
| 12 | Campo aninhado inválido | `details[].field = "company.cnpj"` |
| 13 | `page=0` na rota paginada | `422` no envelope, `field = "page"` |
| 14 | `page_size=101` na rota paginada | `422` no envelope, `field = "page_size"` |
| 15 | Rota paginada, `page` além do fim | `200`, `data = []`, `meta` correto |
| 16 | Rota inexistente | `404` `NOT_FOUND` |
| 17 | Método não permitido | `405` `METHOD_NOT_ALLOWED` |
| 18 | Rota lança `RuntimeError("secret")` | `500` `INTERNAL_ERROR`, sem `"secret"` no corpo |
| 19 | `HTTPException(418)` lançada na rota | `418` `HTTP_ERROR` no envelope |
| 20 | Senha curta no corpo (422) | O valor enviado **não** aparece na resposta (o `input` do FastAPI é descartado) |
