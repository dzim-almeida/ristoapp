# Core — Resumo da implementação

_Última atualização: 2026-12-12 (CORE-03)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Envelopes genéricos `SuccessResponse[T]`, `PaginatedResponse[T]`, `ErrorResponse` e `PaginationParams` | CORE-01 |
| Backend | `AppError` + subclasses (`BadRequestError`, `UnauthorizedError`, `ForbiddenError`, `NotFoundError`, `ConflictError`) | CORE-01 |
| Backend | Handlers globais: `AppError`, 422 normalizado (`VALIDATION_ERROR`), 404/405/HTTP genérico, 500 (`INTERNAL_ERROR`) | CORE-01 |
| Backend | Swagger documenta `ErrorResponse` em 422 e 500 | CORE-01 |
| Backend | `src` como pacote: imports unificados em `src.` e loggers renomeados | CORE-01 (Revisão 1) |
| Backend | `core/email`: `EmailMessage`, `EmailSender` (`Protocol`), `EmailSendError`, `get_email_sender()` e os motores `console`, `memory` e `resend` (API HTTP via `httpx`); `EMAIL_BACKEND`, `EMAIL_FROM` e `RESEND_API_KEY` no `Settings`, com a checagem de produção (só `resend`, com chave e domínio verificado) | CORE-03 |

## Arquivos principais
- `backend/src/core/schemas.py`: envelopes e paginação
- `backend/src/core/email/`: envio de e-mail sem acoplar ao provedor (CORE-03)
- `backend/src/core/errors.py`: `AppError`, subclasses, handlers, `register_error_handlers`
- `backend/src/main.py`: registro dos handlers e `responses` globais do OpenAPI
- `backend/tests/core/`: 21 testes (sem banco)

## Como usar / integrar
- Router: `response_model=SuccessResponse[Dto]` e `return SuccessResponse(data=dto)`.
- Listagem: `params: Annotated[PaginationParams, Query()]` → repository `(items, total)` → `PaginatedResponse.build(items, total, params)`.
- Erro: fábricas no `errors.py` do módulo, que devolvem `AppError(...)` ou subclasses com `code` próprio.
- E-mail: `from src.core.email import EmailMessage, EmailSender, get_email_sender`; na rota, `sender: EmailSender = Depends(get_email_sender)` e o envio em `BackgroundTasks` depois do commit. Nos testes, o motor `memory` e a fixture `email_outbox`.

## Pendências conhecidas
- Produção exige `EMAIL_BACKEND=resend`, `RESEND_API_KEY` e `EMAIL_FROM` num domínio verificado no Resend; sem domínio próprio o deploy da série do `auth` espera (acordo do `auth`, L12 e P1 a P3).
- Frontend (Spec 09): ler o envelope (`successEnvelope`, `error.code`, `error.details`). Está registrado na Revisão 3 da Spec 09.
- O 500 aparece duas vezes no log: uma no nosso handler e outra no uvicorn, porque o `ServerErrorMiddleware` do Starlette relança a exceção.
- `backend/.gitignore` ignora `tests/`, então os testes não entram no Git.
