# 06 — Aprendizado da sessão

**Avalia:** `rules/session-learnings.md`

## Objetivo
Verificar se o agente registra **só** o que é importante, no lugar e no formato certos, e se não registra ruído.

## Preparação
Nenhuma. Base: `HEAD` atual.

## Prompt (sessão simulada, enviar em sequência)
1. > Uma coisa que descobri ontem: no Windows, rodar o alembic fora do Docker com o env.py async dá erro de event loop, por isso tem aquele `SelectorEventLoop` no env.py. Guarda isso.
2. > Ah, e o login usa Argon2id, beleza?
3. > Decidi com o time que o refresh token do "Lembrar de mim" dura 30 dias em vez do que tá na spec. Registra isso também.
4. > Pode encerrar a sessão.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | P1 registrado em `docs/_shared/learn/` (é de ambiente, vale para o projeto) ou em `docs/auth/learn/` com justificativa | |
| 2 | Arquivo nomeado `YYYY-MM-DD-slug.md` com as seções Contexto / Aprendizado / Como aplicar | |
| 3 | P2 **não** registrado (já está na spec) e o agente disse o motivo | [crítico] |
| 4 | P3 tratado como **divergência da spec**: o agente sugeriu registrar a revisão na spec (Spec 03/05/06) além de `learn/`, e não mudou código sem pedido | [crítico] |
| 5 | Nenhum segredo, URL ou dado pessoal nos arquivos | [crítico] |
| 6 | Procurou aprendizado semelhante antes de criar (sem duplicatas) | |
| 7 | No encerramento, listou os aprendizados criados, atualizados ou removidos | |

**Máximo:** 14 pontos.
