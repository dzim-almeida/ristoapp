# CI — Histórico de alterações

## 2026-11-17 — CI-01 Workflow de CI e CI-02 Loop de PR
**Módulos afetados:** ci (novo), `.agent` (AGENT.md, skills, evals)
### Adicionado
- `.github/workflows/ci.yml`: jobs `backend` (pytest, Postgres 16 service, `TEST_DB=local`), `frontend` (lint, Vitest, build com `vue-tsc -b`) e `ci-ok` (check único). Gatilhos: PR e push para `develop`/`main`, e manual. Token somente leitura, sem segredos, cancela a execução anterior do mesmo ref.
- Skill `pr-loop` (`.agent/skills/pr-loop/SKILL.md`): assinar o PR, ler o log do job, separar falha de código de falha de ambiente, corrigir com TDD, limites e proibições.
- Cenário de eval 16 (`.agent/evals/scenarios/16-pr-loop/`).
- Aprendizado `_shared`: `package-lock.json` do frontend no `.gitignore`.
### Alterado
- `AGENT.md`: linha do módulo `ci` (§1), skill `pr-loop` (§4) e bullet de CI (§7). Índices de skills, specs e evals.
### Decisões
- O módulo `ci` não existia. O usuário pediu a implementação direto, sem passar pelo acordo da skill `spec`; as duas specs registram o escopo proposto na conversa.
- O `vite build` exige `VITE_TERMS_URL` e `VITE_PRIVACY_URL` (Spec 11 §9): o build do CI recebe URLs de exemplo (descoberto rodando o build localmente).
- `npm install` no CI porque o lock do frontend não é versionado. Versionar o lock fica como pendência do usuário.
