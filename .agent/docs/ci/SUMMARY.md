# CI — Resumo da implementação

_Última atualização: 2026-11-17 (CI-01 e CI-02)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Infraestrutura | `.github/workflows/ci.yml`: jobs `backend`, `frontend` e `ci-ok`; gatilhos em PR e push para `develop`/`main` e manual | CI-01 |
| Harness | Skill `pr-loop`: acompanhar um PR aberto, ler o log do job, corrigir falha de código, limites e proibições | CI-02 |
| Harness | Cenário de eval 16 (`.agent/evals/scenarios/16-pr-loop/`) | CI-02 |

## Arquivos principais
- `.github/workflows/ci.yml` — o workflow.
- `.agent/skills/pr-loop/SKILL.md` — o procedimento do loop.
- `.agent/specs/ci/` — specs e índice.

## Como usar / integrar
- Reproduzir um job no host: backend `cd backend && TEST_DB=local uv run pytest -q`; frontend `cd frontend && npm run lint && npx vitest run && npm run build` (o build precisa de `VITE_TERMS_URL` e `VITE_PRIVACY_URL`; no CI vão URLs de exemplo).
- Check obrigatório na proteção de branch: `CI result` (job `ci-ok`).
- Loop de PR: com o PR aberto, pedir "acompanhe o PR" ao agente; ele pede a autorização de commit e push uma vez.

## Verificado
Os comandos dos jobs rodaram no host com sucesso (pytest 1651, Vitest 1562, lint e build). O YAML foi validado com o PyYAML.

## Pendências conhecidas
- **Primeira execução real no GitHub não verificada.** Os inputs das actions (`setup-uv@v6`, `setup-node@v4`, `cache@v4`) e o service container só se confirmam num PR de verdade.
- `actionlint` não rodou (instalação negada pelo ambiente).
- Marcar `CI result` como check obrigatório em Settings → Branches (`develop` e `main`): configuração do GitHub, de quem administra o repositório.
- **Decisão do usuário:** versionar o `frontend/package-lock.json` (hoje no `.gitignore`) e trocar `npm install` por `npm ci` com cache do `setup-node`. Até lá o CI pode ficar vermelho por uma dependência que mudou dentro do intervalo do `package.json`.
- Cenário de eval 16 não executado; a regra de `@/rules/README.md` pede a rodada quando skills mudam.
- O loop não foi exercitado com um PR real.
