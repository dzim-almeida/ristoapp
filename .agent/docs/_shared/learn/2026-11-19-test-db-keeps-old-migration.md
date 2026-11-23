# Migração editada antes do commit: o banco de testes local continua com a versão antiga

- **Data:** 2026-11-19
- **Módulo:** _shared
- **Spec relacionada:** Sales 01
- **Tipo:** ambiente

## Contexto
Um teste da Sales 01 mostrou um `CHECK` errado numa migração nova, ainda não commitada. O `CHECK` foi corrigido no model e na migração, mas a suíte com `TEST_DB=local` continuou falhando igual.

## Aprendizado
O `tests/conftest.py` roda `alembic upgrade head` no banco `ristoapp_test`: uma revisão que já está aplicada nele não roda de novo, então a correção de uma migração (mesma revisão) nunca chega ao banco de testes. Apagar o banco não é saída: `DROP DATABASE` é proibido (`AGENT.md` §6.3) e o bloqueio de permissões recusa o comando. O `conftest` cria sozinho um banco que não existe.

## Como aplicar
Depois de editar uma migração ainda não commitada: no banco do Alembic (`ristoapp_dev`), `downgrade -1` e `upgrade head` (com a confirmação do usuário); na suíte, aponte para um banco novo, `TEST_DATABASE_URL=postgresql+psycopg://ristoapp:<senha do compose>@localhost:5432/ristoapp_test_<spec> TEST_DB=local uv run pytest`. Use esse mesmo banco até a próxima migração editada.
