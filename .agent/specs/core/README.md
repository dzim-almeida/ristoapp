# Specs do Core — RistoApp

Specs da infraestrutura transversal do backend (`backend/src/core/`). O que está aqui vale para **todos** os módulos (`auth`, `inventory`...).

## 1. Mapa das specs

| Spec | Arquivo | Camada | O que entrega |
|------|---------|--------|---------------|
| CORE-01 | [`SPEC-01-API-RESPONSES-CORE.md`](./completed/SPEC-01-API-RESPONSES-CORE.md) | Backend | Envelope de respostas (`SuccessResponse`, `PaginatedResponse`, `ErrorResponse`), `AppError` e subclasses, handlers globais (422, 404, 405, 500) |

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| CORE-02 | [`SPEC-02-TENANT-CONTEXT-CORE.md`](./completed/SPEC-02-TENANT-CONTEXT-CORE.md) | Backend | Concluída | `TenantContext`, segredo do pareamento, parâmetros do cookie do aparelho, IP real atrás do proxy |

### Série da recuperação e troca de senha do `auth` (planejada)

Ordem da série no [acordo do `auth`](../../docs/auth/ACORDO.md) §5.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| CORE-03 | [`SPEC-03-EMAIL-CORE.md`](./completed/SPEC-03-EMAIL-CORE.md) | Backend | Concluída | `core/email` (mensagem, interface, motores `console`, `memory` e `resend`), variáveis `EMAIL_*` e checagem de produção |
| CORE-04 | [`SPEC-04-EMAIL-LAYOUT-CORE.md`](./completed/SPEC-04-EMAIL-LAYOUT-CORE.md) | Backend | Concluída | Layout único dos e-mails (logo, corpo, rodapé, pré-cabeçalho), `EMAIL_REPLY_TO` e `EMAIL_LOGO_URL`; os dois e-mails do `auth` passam a usá-lo |

### Specs avulsas

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| CORE-05 | [`SPEC-05-PING-CORE.md`](./completed/SPEC-05-PING-CORE.md) | Backend | Concluída | `GET /ping`, sem banco, para o agendador que mantém a API acordada; não substitui o `/health` |

### Série do acesso por link de e-mail do `auth` (planejada)

Ordem no [roteiro](../auth/ROTEIRO-EMAIL-LINK-ACCESS.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| CORE-06 | [`SPEC-06-PUBLIC-URL-EMAIL-BUTTON-CORE.md`](./completed/SPEC-06-PUBLIC-URL-EMAIL-BUTTON-CORE.md) | Backend | Concluída | `APP_BASE_URL`, `app_url()` e bloco `Button` no layout de e-mail |

## 2. Dependências

CORE-01 não depende de nada. Ela **altera** o formato de resposta das specs de auth 04 a 09 (notas de revisão nessas specs).

## 3. Roteamento por tarefa

| Preciso... | Onde |
|------------|------|
| Saber o formato de uma resposta de sucesso, paginada ou de erro | CORE-01 §4 |
| Lançar um erro de negócio | CORE-01 §5.2 · §6 |
| Paginar uma listagem | CORE-01 §4.2 · §6 |
| Entender por que todos os imports usam `src.` | CORE-01 Revisão 1 · §8 |

## 4. Roteamento por arquivo

| Arquivo | Spec |
|---------|------|
| `backend/src/core/schemas.py` | CORE-01 §5.1 |
| `backend/src/core/errors.py` | CORE-01 §5.2 |
| `backend/src/main.py` (handlers e `responses`) | CORE-01 §5.3 |
| `backend/src/__init__.py` | CORE-01 Revisão 1 |
