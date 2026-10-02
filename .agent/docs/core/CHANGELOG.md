# Core — Histórico de alterações

## 2026-10-01 — Logger do módulo `team`
**Módulos afetados:** core (`logging.py`), team (testes de log)
### Adicionado
- Logger `src.modules.team` com `logs/team.log` (`INFO`, sem propagar, como o `auth`). Antes, os eventos `team_member_*` de nível `info` não chegavam a nenhum handler.
- `tests/core/test_logging.py`; fixture `team_logs` no `conftest.py` do `team`, que liga o `caplog` ao logger do módulo.

## 2026-09-24 — CORE-01 Padrão de respostas da API
**Módulos afetados:** core, auth (specs 04–09 revisadas)
### Adicionado
- `src/core/schemas.py` com `SuccessResponse`, `PaginatedResponse`, `PaginationParams`, `PaginationMeta`, `ErrorResponse`, `ErrorBody`, `ErrorDetail`.
- `src/core/errors.py` com `AppError`, subclasses genéricas e handlers globais (AppError, 422, HTTPException, 500).
- `src/__init__.py`.
- `tests/conftest.py` (`anyio_backend`), `tests/core/test_schemas.py` e `tests/core/test_errors.py`.
### Alterado
- `src/main.py`: imports `src.`, `register_error_handlers(app)`, `responses` 422/500 com `ErrorResponse`.
- `src/core/logging.py`: loggers `src.core`, `src.modules.auth` e `src.modules.inventory`.
- Notas de revisão nas specs de auth 04–09 e no índice de auth; regra de backend (estrutura, respostas, imports); índices de módulos.
### Decisões
- Envelope em toda a API, com o campo `success`, e 422 normalizado (usuário, 2026-09-24).
- Unificação dos imports em `src.` antecipada da Spec 01, via `src/__init__.py`, sem mudar o comando `fastapi dev ./src/main.py` (usuário, 2026-09-24).
- `/health` fica fora do envelope.
