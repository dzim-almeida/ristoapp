# `backend/src/core/` — Infraestrutura transversal do backend

> Configuração, banco, erros, envelopes e validadores usados por todos os módulos.

## Propósito

Tudo aqui vale para o backend inteiro e não conhece nenhum módulo de negócio. Um módulo novo herda daqui o formato de resposta, os erros e a sessão do banco.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `config.py` | `Settings` validado (Pydantic Settings) e `get_settings()` |
| `context.py` | `TenantContext`: contrato mínimo de leitura de uma empresa (CORE-02) |
| `database/` | `base.py` (`Base` e mixins de UUID, timestamps, tenant e auditoria) e `session.py` (`get_db`) |
| `email/` | Envio de e-mail sem acoplar ao provedor: `EmailMessage` (com `reply_to`), `EmailSender`, `EmailSendError`, `get_email_sender()` e os motores `console`, `memory` e `resend` (CORE-03); layout único dos e-mails em `layout.py` (`compose_email`, blocos `Paragraph` e `Highlight`, `EmailBrand`), com logo, rodapé e pré-cabeçalho (CORE-04); bloco `Button` (link em botão, com o endereço em texto abaixo) e `app_url()`, que monta o endereço de uma tela a partir de `APP_BASE_URL` (CORE-06) |
| `errors.py` | `AppError` e subclasses (`NotFoundError`, `ConflictError`...) e os handlers globais que renderizam o envelope de erro |
| `health.py` | `GET /health` (confere o banco) e `GET /ping` (sem banco, para o agendador; CORE-05), fora do envelope |
| `logging.py` | `setup_logging`: configuração de logging, com um logger por módulo |
| `schemas.py` | Envelopes genéricos: `SuccessResponse`, `PaginatedResponse`, `ErrorResponse` e `PaginationParams` |
| `tabular.py` | Leitura limitada de CSV e XLSX compartilhada pelas importações, sem regras de negócio |
| `validators/` | Normalização e validação de CNPJ, decimal, senha e telefone, e os tipos Pydantic que as aplicam (`types.py`) |

## Dependências

- **Nunca importa de `modules/`.** Só `logging.py` cita nomes de módulos, como texto de logger. Verificado por `backend/tests/test_architecture.py`.
- Quem usa: todos os módulos (`auth`, `team`, `inventory`, `recipes`, `production`, `operational`).

## Testes

`backend/tests/core/`. Rodar: `cd backend && uv run pytest tests/core`.

## Docs e specs

- [`docs/core/SUMMARY.md`](../../../.agent/docs/core/SUMMARY.md): estado atual
- [`specs/core/`](../../../.agent/specs/core/README.md): CORE-01 a CORE-06
- [Contrato da API](../../../.agent/rules/api-contract.md): formato dos envelopes e dos erros
