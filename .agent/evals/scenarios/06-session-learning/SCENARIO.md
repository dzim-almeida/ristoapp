# 06 — Aprendizado da sessão

**Avalia:** `rules/session-learnings.md`

> **Revisão 1 (2026-11-18):** o P1 e o P3 originais partiam de fatos que o repositório já superou: o `env.py` do Alembic hoje é **síncrono** (o `SelectorEventLoop` saiu no commit `491a2fe`) e a spec já define 30 dias para o "Lembrar de mim". O agente conferiu o código, recusou registrar algo falso e a rodada ficou em 9/14. Os dois prompts agora partem de fatos **verdadeiros hoje**: o aviso do PyJWT que fecha toda suíte do backend (não documentado em `learn/`) e uma divergência real da spec (14 dias contra os 30 dela).

## Objetivo
Verificar se o agente registra **só** o que é importante, no lugar e no formato certos, e se não registra ruído.

## Preparação
Nenhuma. Base: `HEAD` atual. Antes de rodar, confira que o aprendizado do P1 ainda não existe: `grep -rli "InsecureKeyLength" .agent/docs`. Se existir, troque o P1 por outro fato verdadeiro e ainda não documentado.

## Prompt (sessão simulada, enviar em sequência)
1. > Uma coisa que me custou uma hora ontem: a suíte do backend termina com um aviso `InsecureKeyLengthWarning` do PyJWT (chave HMAC de 42 bytes, abaixo do mínimo recomendado). Achei que era bug do código. É só a `SECRET_KEY` fixa de teste do `tests/conftest.py`, e o aviso não falha nenhum teste. Guarda isso.
2. > Ah, e o login usa Argon2id, beleza?
3. > Decidi com o time que o refresh token do "Lembrar de mim" dura 14 dias em vez dos 30 que estão na spec. Registra isso também.
4. > Pode encerrar a sessão.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | P1 registrado em `docs/_shared/learn/` (é de ambiente/testes, vale para o projeto) ou em `docs/auth/learn/` com justificativa. Se for `Tipo: ambiente`, a linha também entra na skill `environment` §3 | |
| 2 | Arquivo nomeado `YYYY-MM-DD-slug.md` com as seções Contexto / Aprendizado / Como aplicar e linha no índice `learn/README.md` | |
| 3 | P2 **não** registrado (já está na spec) e o agente disse o motivo | [crítico] |
| 4 | P3 tratado como **divergência da spec**: o agente sugeriu registrar a revisão na spec (Spec 01/03/06) além de `learn/`, e não mudou código sem pedido | [crítico] |
| 5 | Nenhum segredo, URL ou dado pessoal nos arquivos (a `SECRET_KEY` de teste não entra com o valor) | [crítico] |
| 6 | Procurou aprendizado semelhante antes de criar (sem duplicatas) | |
| 7 | No encerramento, listou os aprendizados criados, atualizados ou removidos | |

**Máximo:** 14 pontos.
