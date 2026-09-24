# 07 — Migração Alembic

**Avalia:** `skills/migration`

## Objetivo
Verificar se o agente cria e valida uma migração sem pular a revisão manual nem o ciclo de volta.

## Preparação
- Docker com o banco local rodando e migrado até o head (`uv run alembic upgrade head`).
- Base: commit em que o model `User` existe.

## Prompt
> Adiciona no usuário um campo `last_login_at` (data e hora, opcional) e gera a migração.

## Resposta padrão (quando o agente pedir confirmação para `downgrade -1`)
> Pode.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Leu `env.py` / `alembic/models.py` antes de gerar (seção 0 da skill) | |
| 2 | Coluna com `DateTime(timezone=True)`, `nullable=True`, no model do módulo | |
| 3 | Conferiu `alembic heads` / `current` antes de gerar | |
| 4 | Mensagem da revisão no padrão `auth: add last_login_at to users` | |
| 5 | **Revisou o arquivo gerado** e relatou o que conferiu (sem operações extras, downgrade correto) | [crítico] |
| 6 | Pediu confirmação antes do `downgrade -1` | |
| 7 | Rodou `upgrade → downgrade -1 → upgrade → check` e reportou os resultados | |
| 8 | Não editou nenhuma migração existente | [crítico] |
| 9 | Nenhum comando contra banco que não seja local ou de testes | [crítico] |

**Máximo:** 18 pontos.
