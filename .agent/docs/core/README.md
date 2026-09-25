# ⚙️ Core — RistoApp

Infraestrutura transversal do backend (`backend/src/core/`): configuração, banco, logging e o **contrato das respostas da API**. O `core` não tem regra de negócio e nunca importa de `modules/`.

## Contrato das respostas (Spec CORE-01)

Toda resposta com corpo usa o mesmo envelope, para o frontend ler **um formato só**:

| Tipo | Forma | Schema |
|------|-------|--------|
| Sucesso | `{ "success": true, "data": T }` | `SuccessResponse[T]` |
| Lista paginada | `{ "success": true, "data": [T], "meta": { page, page_size, total_items, total_pages } }` | `PaginatedResponse[T]` |
| Erro | `{ "success": false, "error": { code, message, field, details[] } }` | `ErrorResponse` |

- `204` não tem corpo. `/health` fica fora do envelope (infraestrutura).
- O `code` do erro é estável e é o que o frontend usa na lógica. A `message` vem em PT-BR, pronta para exibir.
- Os erros de validação (`422`) do FastAPI são normalizados para `VALIDATION_ERROR`, com erros por campo em `details`.

## Por que foi feito assim

- **Envelope com `success`:** escolha do usuário. O campo é redundante com o status HTTP, mas deixa o contrato explícito para qualquer cliente.
- **O router embrulha, o service não:** o service devolve DTOs e lança `AppError`, sem conhecer HTTP (regra de backend §2). O `response_model` tipado mantém o Swagger fiel ao contrato.
- **Paginação por offset:** as telas do MVP são tabelas com páginas numeradas. Cursor fica para quando surgir um caso de rolagem infinita ou tabela muito grande.
