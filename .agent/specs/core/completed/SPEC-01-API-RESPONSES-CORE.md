# Spec CORE-01 — Padrão de respostas da API

| Campo        | Valor                                                                 |
|--------------|-----------------------------------------------------------------------|
| Status       | Concluída (2026-09-24)                                                |
| Camada       | Backend (FastAPI) — `src/core/`                                       |
| Dependências | Nenhuma                                                               |
| Bloqueia     | Specs auth 04 a 09 (formato de sucesso e de erro), módulo `inventory` |
| Referência   | Decisão do usuário (2026-09-24): envelope em toda a API, com `success` |

> **Revisão 1 (2026-09-24):** o import `src.core...` quebrava o `fastapi dev ./src/main.py` (`No module named 'src'`). Por decisão do usuário, a unificação dos imports em `src.` foi antecipada para esta spec: criado `src/__init__.py` (o CLI do FastAPI passa a importar `src.main:app` com `backend/` no path, sem mudar o comando), `main.py` passou a usar `from src.core...` e os loggers de `core/logging.py` foram renomeados para `src.core`, `src.modules.auth` e `src.modules.inventory`. A seção 8 foi atualizada.

## 1. Objetivo

Um contrato único para todas as respostas da API, em `src/core/`: sucesso com recurso (`SuccessResponse[T]`), sucesso paginado (`PaginatedResponse[T]`) e erro (`ErrorResponse`: negócio, validação 422, rota/método ou 500). O frontend lê um formato só.

## 2. Escopo

**Dentro:** schemas genéricos (`schemas.py`); `AppError`, subclasses e handlers globais (`errors.py`); registro dos handlers e envelope no Swagger (`main.py`); padrão de uso por camada (§6).

**Fora:** frontend (a Spec 09 recebe nota de revisão); `request_id`/correlação de logs; paginação por cursor; `/health`, que fica **fora** do envelope (infraestrutura; resposta fixa `{"status": "ok"}` da Spec 01).

## 3. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `backend/src/__init__.py` | criar (torna `src` um pacote; Revisão 1) |
| `backend/src/main.py` | alterar (imports `src.`, registrar handlers, documentar `ErrorResponse` 422/500) |
| `backend/src/core/logging.py` | alterar (loggers com prefixo `src.`; Revisão 1) |
| `backend/src/core/schemas.py` | criar (envelopes e paginação) |
| `backend/src/core/errors.py` | criar (`AppError`, subclasses, handlers) |
| `backend/tests/conftest.py` | criar (fixture `anyio_backend`) |
| `backend/tests/core/test_schemas.py`, `test_errors.py` | criar |

`core/` não importa nada de `modules/`.

## 4. Contrato

### 4.1. Sucesso — `SuccessResponse[T]`

`200`/`201`: `{"success": true, "data": {...}}`. `204` (ex.: logout) continua **sem corpo**.

### 4.2. Sucesso paginado — `PaginatedResponse[T]`

`{"success": true, "data": [...], "meta": {"page", "page_size", "total_items", "total_pages"}}`.

| Regra | Valor |
|-------|-------|
| Estratégia | Offset (`page` + `page_size`) |
| `page` | inteiro ≥ 1, padrão `1` |
| `page_size` | inteiro de 1 a 100, padrão `20` |
| `total_pages` | `ceil(total_items / page_size)`; `0` quando `total_items = 0` |
| `page` além do fim | `200` com `data = []` (não é 404) |
| `page` ou `page_size` fora dos limites | `422` no envelope de erro |

### 4.3. Erro de negócio — `AppError`

`{"success": false, "error": {"code": "EMAIL_ALREADY_REGISTERED", "message": "Este e-mail já está cadastrado.", "field": "email", "details": []}}` (exemplo: `409`).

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
- O prefixo `"Value error, "` das mensagens dos validadores do Pydantic é removido.

### 4.5. Erros genéricos

| Situação | Status | `code` | `message` |
|----------|--------|--------|-----------|
| Rota inexistente | 404 | `NOT_FOUND` | "Recurso não encontrado." |
| Método não permitido | 405 | `METHOD_NOT_ALLOWED` | "Método não permitido." |
| Outro `HTTPException` (Starlette/FastAPI) | status original | `HTTP_ERROR` | "Não foi possível processar a requisição." |
| Exceção não tratada | 500 | `INTERNAL_ERROR` | "Ocorreu um erro inesperado. Tente novamente." |

### 4.6. Regras gerais do erro

- `code`: estável, `UPPER_SNAKE_CASE`, usado pelo frontend na lógica. **Nunca muda depois de publicado.**
- `message`: PT-BR, pronta para exibir; pode mudar.
- `field`: campo do request relacionado ao erro, ou `null`. `details`: sempre lista (vazia sem itens).
- Stack trace, SQL, tokens e dados pessoais **nunca** aparecem na resposta. O 500 é logado com `logger.exception`.
- O 422 **não** devolve o `input` do FastAPI (não ecoar senhas nem documentos).
- Headers do erro (ex.: `WWW-Authenticate` da Spec 08, `Allow` do 405) são preservados.

## 5. Especificação técnica

### 5.1. `src/core/schemas.py`

Generics no estilo PEP 695 (`class SuccessResponse[T](BaseModel)`).

| Schema | Campos |
|--------|--------|
| `ErrorDetail` | `field: str \| None`, `message: str` |
| `ErrorBody` | `code: str`, `message: str`, `field: str \| None = None`, `details: list[ErrorDetail] = []` |
| `ErrorResponse` | `success: Literal[False] = False`, `error: ErrorBody` |
| `SuccessResponse[T]` | `success: Literal[True] = True`, `data: T` |
| `PaginationParams` | `page: int = Field(1, ge=1)`, `page_size: int = Field(20, ge=1, le=100)`, propriedade `offset` |
| `PaginationMeta` | `page`, `page_size`, `total_items`, `total_pages` |
| `PaginatedResponse[T]` | `success: Literal[True] = True`, `data: list[T]`, `meta: PaginationMeta`; classmethod `build(items, total_items, params)` |

`PaginationParams` é *query model*: `params: Annotated[PaginationParams, Query()]`.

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

`register_error_handlers(app)` e `FastAPI(..., responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})` (o Swagger mostra o envelope no lugar do `HTTPValidationError`).

## 6. Como os módulos usam

| Camada | Faz |
|--------|-----|
| `router.py` | Embrulha: `response_model=SuccessResponse[AuthResponse]` e `return SuccessResponse(data=result)`. Listas: `params: Annotated[PaginationParams, Query()]` e `PaginatedResponse.build(items, total, params)` |
| `service.py` | Devolve DTOs e lança `AppError` (ou subclasses). **Não conhece o envelope** |
| `database/repository.py` | Listagens devolvem `(items, total)` usando `params.offset` e `params.page_size`, sempre com filtro `company_id` |
| `errors.py` do módulo | Fábricas de `AppError` com `code` próprio (Spec 04 §5.1), podendo usar as subclasses |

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
