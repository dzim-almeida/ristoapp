# Sessão na nuvem subiu o backend e o Vite para verificar no navegador (Postgres 16 do sistema, sem Docker)

- **Data:** 2026-12-19
- **Módulo:** _shared
- **Spec relacionada:** Purchasing 14 a 19 (verificação)
- **Tipo:** ambiente

## Contexto
O aprendizado de 2026-12-12 diz que a nuvem não tinha Python 3.14. Em 2026-12-19, numa sessão da série Purchasing, `uv run uvicorn src.main:app --port 8000` (em `backend/`) funcionou, com o Postgres 16 do sistema (`pg_lsclusters`, porta 5432) em vez do Docker, e o Vite em `:5173` com o Chromium do Playwright (`require('playwright')`). Foi possível verificar os fluxos com a pilha real em 1280 e 390 px, inclusive com contas de cozinheiro (criada por `POST /team/members`; o login com a senha provisória devolve `next_step: change_password`, então troque a senha por `POST /auth/change-password` antes de entrar pelo navegador).

## Aprendizado
Antes de declarar "não verificado: sem pilha", tente subir a pilha local: o ambiente pode ter mudado desde o aprendizado de 2026-12-12. Não imprima nem leia o `.env`; guarde a senha do admin de teste num arquivo do scratchpad.

## Como aplicar
- Tente `uv run` no backend e o `npm run dev` no frontend; registre o resultado como verificado ou "não verificado, com o motivo" (`AGENT.md` §7).
- Pare só os processos que você subiu (pids guardados no scratchpad).
