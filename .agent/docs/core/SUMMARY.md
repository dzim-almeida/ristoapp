# Core — Resumo da implementação

_Última atualização: 2027-01-02 (CORE-06)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Envelopes genéricos `SuccessResponse[T]`, `PaginatedResponse[T]`, `ErrorResponse` e `PaginationParams` | CORE-01 |
| Backend | `AppError` + subclasses (`BadRequestError`, `UnauthorizedError`, `ForbiddenError`, `NotFoundError`, `ConflictError`) | CORE-01 |
| Backend | Handlers globais: `AppError`, 422 normalizado (`VALIDATION_ERROR`), 404/405/HTTP genérico, 500 (`INTERNAL_ERROR`) | CORE-01 |
| Backend | Swagger documenta `ErrorResponse` em 422 e 500 | CORE-01 |
| Backend | `src` como pacote: imports unificados em `src.` e loggers renomeados | CORE-01 (Revisão 1) |
| Backend | `core/email`: `EmailMessage`, `EmailSender` (`Protocol`), `EmailSendError`, `get_email_sender()` e os motores `console`, `memory` e `resend` (API HTTP via `httpx`); `EMAIL_BACKEND`, `EMAIL_FROM` e `RESEND_API_KEY` no `Settings`, com a checagem de produção (só `resend`, com chave e domínio verificado) | CORE-03 |
| Backend | Layout único dos e-mails (`compose_email`, blocos `Paragraph` e `Highlight`, `EmailBrand`): HTML e texto juntos, logo ou nome no cabeçalho, rodapé, pré-cabeçalho, tudo escapado; `EmailMessage.reply_to` enviado à Resend; `EMAIL_REPLY_TO` e `EMAIL_LOGO_URL` opcionais no `Settings` | CORE-04 |
| Backend | `GET /ping`: API no ar, sem consultar o banco, para o agendador externo. O `/health` continua conferindo o banco | CORE-05 |
| Backend | `APP_BASE_URL` no `Settings` (endereço público do app, obrigatório em produção), `app_url()` e o bloco `Button` no layout de e-mail | CORE-06 |
| Frontend | `public/email/logo.png` (332×80, fundo transparente), servido em `/email/logo.png` para o cabeçalho dos e-mails | CORE-04 |

## Arquivos principais
- `backend/src/core/schemas.py`: envelopes e paginação
- `backend/src/core/email/`: envio de e-mail sem acoplar ao provedor (CORE-03) e layout em `layout.py` (CORE-04), com o botão e o `app_url()` (CORE-06)
- `frontend/public/email/logo.png`: logo dos e-mails (CORE-04)
- `backend/src/core/errors.py`: `AppError`, subclasses, handlers, `register_error_handlers`
- `backend/src/core/health.py`: `GET /health` (com banco) e `GET /ping` (sem banco)
- `backend/src/main.py`: registro dos handlers e `responses` globais do OpenAPI
- `backend/tests/core/`: 192 testes

## Como usar / integrar
- Router: `response_model=SuccessResponse[Dto]` e `return SuccessResponse(data=dto)`.
- Listagem: `params: Annotated[PaginationParams, Query()]` → repository `(items, total)` → `PaginatedResponse.build(items, total, params)`.
- Erro: fábricas no `errors.py` do módulo, que devolvem `AppError(...)` ou subclasses com `code` próprio.
- E-mail: `from src.core.email import EmailMessage, EmailSender, get_email_sender`; na rota, `sender: EmailSender = Depends(get_email_sender)` e o envio em `BackgroundTasks` depois do commit. Nos testes, o motor `memory` e a fixture `email_outbox`.
- Conteúdo do e-mail: `compose_email(to=..., subject=..., preheader=..., blocks=[Paragraph(...), Highlight(...)])`. Os blocos são texto puro; nenhum módulo escreve HTML. O pré-cabeçalho aparece na tela bloqueada: nunca um código ou segredo nele. Nos testes do layout, `brand=EmailBrand(...)` explícito.
- Link num e-mail: `Button("Definir senha", app_url("/definir-senha", fragment=...))`. O caminho começa com `/`, e um segredo vai só no fragmento, nunca no caminho nem na query.

## Pendências conhecidas
- **Antes do próximo deploy**, cadastrar `APP_BASE_URL` no Render (endereço `https` do frontend): sem ela a API não sobe. Desligar o rastreamento de cliques no domínio do Resend (CORE-06 D3).
- Criar no cron-job.org o job do `/ping`, com o endereço do Render, depois do deploy (`README.md`, "Manter a API acordada"). Com a API acordada o mês inteiro, a checagem do Render no `/health` consome cerca de 182 CU-horas do Neon, acima das 100 do plano grátis: acompanhar no painel.
- Produção exige `EMAIL_BACKEND=resend`, `RESEND_API_KEY` e `EMAIL_FROM` num domínio verificado no Resend; sem domínio próprio o deploy da série do `auth` espera (acordo do `auth`, L12 e P1 a P3).
- Quando houver domínio, configurar no Render `EMAIL_REPLY_TO` (caixa do suporte) e `EMAIL_LOGO_URL` (`https://<domínio do frontend>/email/logo.png`). A entrega real no Gmail e no Outlook (CORE-04) não foi verificada: depende do domínio (P4).
- Frontend (Spec 09): ler o envelope (`successEnvelope`, `error.code`, `error.details`). Está registrado na Revisão 3 da Spec 09.
- O 500 aparece duas vezes no log: uma no nosso handler e outra no uvicorn, porque o `ServerErrorMiddleware` do Starlette relança a exceção.
- `backend/.gitignore` ignora `tests/`, então os testes não entram no Git.
