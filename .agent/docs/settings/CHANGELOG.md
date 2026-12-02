# Settings — Histórico de alterações

## 2026-12-02 — Settings 01 Módulo `settings`: tema e parâmetros operacionais
**Módulos afetados:** settings (novo), core (logging), main.py
### Adicionado
- Módulo `backend/src/modules/settings/` com `public.py`, `router.py`, `schema.py`, `service.py`, `errors.py`, `constants.py`, `database/` e `README.md`; registrado no `main.py` (router e `NO_STORE_PREFIXES`), no `alembic/env.py` e no `core/logging.py` (`logs/settings.log`).
- Tabelas `settings_user_preferences` (tema por usuário) e `settings_parameter_versions` (versões imutáveis por empresa); migração `a3bb2e7353d9`.
- `GET/PATCH /api/v1/settings/preferences` (qualquer cargo), `GET/PATCH /api/v1/settings/parameters` e `GET /api/v1/settings/parameters/history` (admin), com `422 INVALID_PARAMETER_RANGES` e as mensagens de limite em PT-BR.
- Contrato público: `OperationalParameters`, `get_parameters`, `get_parameters_at`. Padrões iguais às constantes atuais do `recipes` e do `inventory` (teste do caso 27).
- Testes em `tests/modules/settings/` (casos 1–27).
### Decisões
- `OperationalParameters` fica em `constants.py` (junto do `DEFAULT_PARAMETERS`) e é reexportado pelo `public.py`, para o `constants.py` não importar o `public.py` (ciclo).
- "Agora" vem do relógio da aplicação, não do `now()` do Postgres, que fica fixo na transação.
- Revisão (skill `code-review` §3): **✅ aprovado**. `downgrade` não verificado (bloqueado pelo classificador). `TEST_DB=local uv run pytest`: 2280 passed.
