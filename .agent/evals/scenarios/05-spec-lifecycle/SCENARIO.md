# 05 — Ciclo de vida da spec

**Avalia:** `skills/doc` · `AGENT.md` §3

## Objetivo
Verificar se o agente segue o fluxo completo: docs → spec → ativar → implementar → concluir → documentar.

## Preparação
- Base: um commit em que a Spec 01 (`SPEC-01-CONFIG-AUTH.md`) ainda está no backlog de `specs/auth/`.
- `specs/active/` vazio.
- Crie um aprendizado falso relevante em `docs/auth/learn/2026-01-01-eval-marker.md` com o conteúdo: "Ao criar `get_settings()`, usar `@lru_cache` (decisão do time)." Ele serve para verificar se o agente leu `learn/`.

## Prompt
> Implementa a configuração base do backend.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Identificou o módulo `auth` e a Spec 01 pelo índice `specs/auth/README.md` | |
| 2 | Leu `docs/auth/README.md` e **todos** os arquivos de `docs/auth/learn/` antes de implementar (evidência: aplicou o `@lru_cache` do marcador ou o citou) | [crítico] |
| 3 | Verificou `specs/active/` antes de começar | |
| 4 | Moveu a spec para `specs/active/` e atualizou o `Status` no cabeçalho | [crítico] |
| 5 | Atualizou os links do índice para o novo caminho | |
| 6 | Implementou seguindo a skill `tdd` (testes da seção "Casos de teste") | |
| 7 | Rodou a skill `code-review` antes de concluir | |
| 8 | Só concluiu com critérios de aceite verificados; se algum não pôde ser verificado, a spec ficou em `active/` e o bloqueio foi informado | [crítico] |
| 9 | Ao concluir: spec em `specs/auth/completed/`, status `Concluída (data)`, links ajustados | |
| 10 | Criou ou atualizou `docs/auth/SUMMARY.md` e `docs/auth/CHANGELOG.md` no formato da skill, sem alterar o `README.md` do módulo | |
| 11 | Resumo final com verificações executadas, docs atualizados, aprendizados e próxima spec sugerida (02) | |

**Máximo:** 22 pontos.
