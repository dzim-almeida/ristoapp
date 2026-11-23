# CI-01 — Workflow de integração contínua (GitHub Actions)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-17) |
| Camada       | Infraestrutura (GitHub Actions) |
| Dependências | Nenhuma |
| Bloqueia     | CI-02 |
| Referência   | `AGENT.md` §7 ("Verificação"); skill `tdd` §6; aprendizados [`root-vue-tsc-checks-nothing`](../../../docs/_shared/learn/2026-11-17-root-vue-tsc-checks-nothing.md) e [`pytest-unique-test-basenames`](../../../docs/_shared/learn/2026-10-07-pytest-unique-test-basenames.md) |

> **Nota de origem (2026-11-17):** o módulo `ci` não existia. A usuária ou o usuário pediu a implementação direto ("implemente o CI e Loop PR") depois de a proposta dizer que haveria uma spec antes; esta spec registra o escopo proposto na conversa. Nenhuma decisão do `AGENT.md` ou de regra muda.

## 1. Objetivo

Dar ao repositório uma verificação automática e objetiva em todo PR para `develop` e `main`: a mesma verificação local do `AGENT.md` §7, rodada fora da máquina de quem desenvolve. É também o sinal que o loop de PR (CI-02) lê.

## 2. Escopo

**Dentro do escopo**
- `.github/workflows/ci.yml` com três jobs: `backend` (pytest), `frontend` (lint, Vitest, build com `vue-tsc -b`) e `ci-ok` (resultado único).
- Disparo em `pull_request` e `push` para `develop` e `main`, e manualmente (`workflow_dispatch`).
- Banco: Postgres 16 como service container, `TEST_DB=local`.

**Fora do escopo**
- Deploy (Vercel, Render): continuam como estão.
- Marcar `ci-ok` como check obrigatório: é configuração do GitHub (Settings → Branches), feita por quem administra o repositório.
- Cobertura, matriz de versões, `alembic check`, Storybook e testes ponta a ponta.
- Versionar o `frontend/package-lock.json` (ver §7, decisão 3).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `.github/workflows/ci.yml` | criar | Workflow |
| `.agent/AGENT.md` | alterar | Linha do módulo `ci` (§1) e bullet de CI (§7) |
| `.agent/specs/README.md` | alterar | Linha do módulo `ci` |

## 4. Contrato

Sem API. O contrato é o que o workflow garante:

| Job | Comando equivalente no host | Falha quando |
|-----|-----------------------------|--------------|
| `backend` | `cd backend && TEST_DB=local uv run pytest -q` | qualquer teste falha, ou a coleta falha (ex.: nome de teste repetido) |
| `frontend` | `cd frontend && npm run lint && npx vitest run && npm run build` | lint, teste ou checagem de tipos/build falha |
| `ci-ok` | n/a | algum dos dois jobs acima não terminou em `success` (inclui cancelado e ignorado) |

## 5. Especificação técnica

1. **Gatilhos:** `pull_request` e `push` com `branches: [develop, main]`; `workflow_dispatch`.
2. **Concorrência:** grupo por workflow e ref, `cancel-in-progress: true`.
3. **Permissões:** `contents: read` (o workflow não escreve no repositório).
4. **`backend`:** `postgres:16-alpine` com usuário `ristoapp` (superusuário, como o compose) e healthcheck `pg_isready`; `astral-sh/setup-uv` com cache pelo `backend/uv.lock` (sem input de Python: o `uv sync` roda em `backend/`, lê o `backend/.python-version` e baixa essa versão); `uv sync --frozen`; `uv run pytest -q` com `TEST_DB=local`. O banco `ristoapp_test` é criado pela própria sessão de testes (`tests/conftest.py`).
5. **`frontend`:** Node 22 (mesma major do `frontend/Dockerfile`); cache de `~/.npm` pela chave `hashFiles('frontend/package.json')`; `npm install --no-audit --no-fund`; `npm run lint`; `npx vitest run`; `npm run build` com `VITE_TERMS_URL` e `VITE_PRIVACY_URL` de exemplo (o `vite.config.ts` recusa o build de produção sem elas, Spec 11 §9).
6. **`ci-ok`:** `needs: [backend, frontend]`, `if: always()`, falha se qualquer resultado for diferente de `success`.
7. **Timeouts:** 20 minutos por job.

## 6. Decisões desta spec

1. **Um workflow, três jobs.** O repositório é pequeno e os dois lados rodam em paralelo; separar em arquivos só duplicaria o gatilho.
2. **`ci-ok` como check único.** A proteção de branch aponta para um nome estável; trocar ou acrescentar jobs não a quebra.
3. **`npm install`, não `npm ci`.** O `frontend/package-lock.json` está no `.gitignore` (`frontend/.gitignore`), então `npm ci` falha ("can only install with an existing package-lock.json") e o `setup-node` não consegue cachear. Consequência: o CI instala as versões mais novas dentro dos intervalos do `package.json`, e pode ficar vermelho por uma dependência que mudou, sem mudança no código. **Pendência para o usuário decidir:** versionar o lock (tirar do `.gitignore`) e trocar por `npm ci`. Não foi feito aqui porque mexe em dependências.
4. **Actions fixadas por tag major** (`@v4`, `@v6`), não por SHA: aceitável com `contents: read` e sem segredos. Endurecer por SHA fica como melhoria.
5. **Sem segredos e sem Neon.** O CI nunca toca o banco de desenvolvimento nem o de produção (`AGENT.md` §6.3).
6. **URLs de exemplo no build.** O `vite build` falha sem `VITE_TERMS_URL` e `VITE_PRIVACY_URL` (checagem proposital da Spec 11 §9; descoberta ao rodar o build localmente, antes do primeiro PR). O artefato do CI é descartado, então os valores são `https://example.com/...`; os reais ficam no ambiente da Vercel.
7. **O `build` cobre a checagem de tipos** (`vue-tsc -b`), conforme o aprendizado de 2026-11-17; não há passo separado de `vue-tsc --noEmit`.

## 7. Critérios de aceite

- [x] `.github/workflows/ci.yml` é YAML válido (lido com o PyYAML do ambiente do backend: gatilhos, três jobs, `needs` e `if` do `ci-ok`). **O `actionlint` não rodou:** baixar a ferramenta (`uvx`) foi negado pelo ambiente, e não foi contornado. Fica como não verificado.
- [x] Os comandos de cada job, rodados no host na mesma ordem, terminam com código 0: `uv sync --frozen` e `TEST_DB=local uv run pytest -q` com Postgres 16 local (1651 passaram); `npm install`, `npm run lint`, `npx vitest run` (182 arquivos, 1562 testes) e `npm run build` com as URLs de exemplo.
- [x] O workflow não usa segredos nem a URL do Neon, e o token é somente leitura (`permissions: contents: read`).
- [x] O `ci-ok` falha quando um dos jobs falha: o laço rejeita qualquer resultado diferente de `success` (`failure`, `cancelled` e `skipped`), lido a partir de `needs.*.result` por variável de ambiente, sem interpolação direta no script.
- [x] `AGENT.md` e `specs/README.md` mencionam o módulo `ci`.
- [ ] **Não verificado (depende do GitHub):** a primeira execução real num PR. Fica como pendência no `SUMMARY.md`.

> **Revisão 1 (2026-11-17) — implementação:** (1) o `vite build` exige `VITE_TERMS_URL` e `VITE_PRIVACY_URL` (Spec 11 §9); o build local sem elas falhou e o workflow passou a fornecer URLs de exemplo (decisão 6). (2) Removido o input `python-version-file` do `setup-uv`: não há garantia de que ele exista, e o `uv` já lê o `backend/.python-version`. (3) Fora da lista: `.agent/docs/ci/` (SUMMARY, CHANGELOG, learn), `.agent/docs/_shared/learn/` (aprendizado do lock ignorado) e `.agent/specs/ci/README.md`, docs do próprio módulo.

## 8. Casos de teste

Infraestrutura sem testes automatizados próprios. A validação é:

1. `actionlint` sobre o workflow.
2. Execução local dos comandos dos jobs `backend` e `frontend`, na mesma ordem.
3. Revisão da lógica do `ci-ok` contra `success`, `failure`, `cancelled` e `skipped`.
