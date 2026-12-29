---
name: environment
description: Descobre em que ambiente o agente está (sessão na nuvem, sem Docker, ou máquina local com Docker Desktop) e aplica o caminho certo para banco de testes, migrações, frontend, navegador, Figma e git, com a tabela sintoma → causa → correção das falhas de ambiente. Use antes de rodar a suíte do backend, validar uma migração ou verificar no navegador, e sempre que um comando falhar por causa do ambiente (Docker, Postgres, porta, proxy, navegador) e não do código.
---

# Skill `environment` — onde estou e o que isso muda

> Caminhos com `@/` são relativos a `.agent/`. Os links levam ao aprendizado com o porquê; esta skill diz **o que fazer**.

## 0. Quando usar

| Situação | Use esta skill? |
|----------|-----------------|
| Vai rodar a suíte do backend, validar migração, verificar no navegador ou ler um frame do Figma | **Sim**, antes (§1 e §2) |
| Um comando falhou e a causa parece ser o ambiente, não o código | **Sim**, direto na §3 |
| Editar código ou docs, rodar o Vitest, rodar o validador do Harness | Não |

## 1. Descobrir onde você está

Rode uma vez, no começo da tarefa que precisa do ambiente:

```bash
uname -s                                # Linux = nuvem
docker info >/dev/null 2>&1 && echo docker-ok || echo docker-ausente
pg_lsclusters 2>/dev/null               # cluster Postgres 16 do sistema (só existe na nuvem)
test -f backend/.env && echo env-existe || echo env-ausente
```

| Resultado | Ambiente | Siga |
|-----------|----------|------|
| `Linux` + `docker-ausente` + cluster `16 main` | **Sessão na nuvem** (o binário `docker` existe, o daemon não) | Coluna "Nuvem" da §2 |
| Windows (ou `docker-ok`) | **Máquina local** com Docker Desktop | Coluna "Local" da §2 |
| Windows + `docker-ausente` | Quase certo o sandbox do terminal escondendo o Docker | Repita `docker info` **fora do sandbox** antes de concluir que ele está desligado ([aprendizado](../../docs/_shared/learn/2026-10-07-agent-sandbox-hides-docker.md)) |

Na nuvem desta sessão (2026-11-17): Linux, sem daemon do Docker, cluster `16 main` parado, sem `backend/.env`, `python3` do sistema em 3.13 e `uv run` em 3.14 (o do projeto). Scripts do Harness usam só a biblioteca padrão por isso.

## 2. Matriz tarefa × ambiente

| Tarefa | Nuvem | Local |
|--------|-------|-------|
| **Suíte do backend** | Ligue o cluster (`pg_ctlcluster 16 main start`), crie a role e os bancos, rode `TEST_DB=local uv run pytest`. O cluster para quando o container é reciclado: confira com `pg_lsclusters` ([passos](../../docs/_shared/learn/2026-10-22-cloud-session-local-postgres-without-docker.md)). Sem Python 3.14 e com o download do `uv` recusado: [aprendizado](../../docs/_shared/learn/2026-12-12-cloud-session-has-no-python-314.md) | `docker compose up -d db` e `TEST_DB=local uv run pytest` (banco dos testes: `@/skills/tdd/SKILL.md` §5.1) Em 2026-12-19 a pilha (backend, Vite, Playwright) subiu na nuvem: [aprendizado](../../docs/_shared/learn/2026-12-19-cloud-session-can-run-backend-now.md). |
| **Alembic** | Sem `.env`: exporte `DATABASE_URL`, `DATABASE_URL_MIGRATIONS` **e** os demais valores de `Settings` a partir de um arquivo no scratchpad, sem abrir o `.env` | `docker compose exec backend alembic ...`. **Nunca** do host: o `backend/.env` aponta para o Neon ([aprendizado](../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md)) |
| **Frontend e navegador** | Chromium e Playwright já instalados (`/opt/pw-browsers`); não instale outro. Fluxo no navegador: `@/skills/verify/SKILL.md` | Opção A ou B de `verify` §1.2. Na opção A confira a URL da API ([aprendizado](../../docs/_shared/learn/2026-10-08-host-vite-without-api-url.md)). Painel oculto: veja a §3 |
| **Figma** | `get_screenshot` pode voltar `403` do proxy: peça ao usuário o SVG do frame e renderize-o ([aprendizado](../../docs/_shared/learn/2026-10-13-figma-screenshot-blocked-render-svg.md)) | Idem, se o download for recusado |
| **Git** | Antes de commitar com um `git mv` de spec no índice, confira `git diff --cached --stat` ([aprendizado](../../docs/_shared/learn/2026-11-13-activated-spec-rename-sweeps-into-commit.md)) | Idem |
| **Scripts de edição no Bash** | Mais que algumas linhas: grave com a ferramenta de escrita no scratchpad e rode o arquivo ([aprendizado](../../docs/_shared/learn/2026-10-01-agent-bash-heredoc-with-quotes.md)) | Idem |

## 3. Sintoma → causa → correção

Procure pelo que você **viu**. O link tem o contexto completo.

| Sintoma | Causa | Correção | Detalhe |
|---------|-------|----------|---------|
| `docker` falha ou `localhost:5432` recusa, com o Docker Desktop aberto (Windows) | O sandbox do terminal não enxerga o pipe do Docker | Repita fora do sandbox. Só peça ao usuário para abrir o Docker Desktop se falhar lá também | [sandbox](../../docs/_shared/learn/2026-10-07-agent-sandbox-hides-docker.md) |
| Nuvem: o binário `docker` existe, mas o daemon não responde | Sessão na nuvem não tem Docker | Use o cluster Postgres 16 do sistema (§2, "Suíte do backend") | [Postgres local](../../docs/_shared/learn/2026-10-22-cloud-session-local-postgres-without-docker.md) |
| Nuvem: `docker compose build` falha com `UnknownIssuer` (certificado) | A imagem não confia no certificado do proxy da sessão | Não altere o Dockerfile: rode backend e frontend no host, com o Postgres do sistema (§2) | Visto em 2026-12-25 |
| `alembic` recusa por falta de `SECRET_KEY` ou `CORS_ORIGINS` | O Alembic carrega o `Settings` inteiro, não só as URLs | Exporte também os valores que o `tests/conftest.py` fixa | [Postgres local](../../docs/_shared/learn/2026-10-22-cloud-session-local-postgres-without-docker.md) |
| `alembic` do host mexe em banco que não é o local | O `backend/.env` aponta para o Neon | Confira o destino sem imprimir segredo, ou use o Docker | [Alembic no Neon](../../docs/_shared/learn/2026-10-08-host-alembic-uses-neon.md) |
| `downgrade -1` desfez a migração errada | `alembic ... \| tail` esconde a falha do `upgrade` | Um passo por comando, sem pipe, e confira `alembic current` antes | [cadeia do Alembic](../../docs/_shared/learn/2026-10-13-alembic-chain-hides-failed-upgrade.md) |
| Script de edição longo quebra no Bash | Aspas e apóstrofos num heredoc grande | Grave o script no scratchpad e rode `uv run --project backend python <arquivo>` | [heredoc](../../docs/_shared/learn/2026-10-01-agent-bash-heredoc-with-quotes.md) |
| Login com `404` em `localhost:5173/api/v1` na verificação | Sem `VITE_API_BASE_URL` o Vite do host recebe as chamadas da API | Opção B, ou peça ao usuário para copiar a variável do `frontend/.env.example` | [Vite no host](../../docs/_shared/learn/2026-10-08-host-vite-without-api-url.md) |
| `read_page` volta vazio ("Viewport: 0x0") ou o menu some | Painel do navegador oculto: aba com largura 0 | `resize_window` 1280×800 e recarregue | [painel oculto](../../docs/_shared/learn/2026-10-13-hidden-browser-pane-zero-viewport.md) |
| A aba do painel para de responder depois de "Imprimir etiquetas" | `window.print()` abre um diálogo que o painel não mostra | Antes de imprimir, troque `window.print` por um stub pelo `javascript_tool`, a cada carga da página | [impressão](../../docs/_shared/learn/2026-12-04-window-print-freezes-browser-pane.md) |
| Opção B: a tela segue com o defeito depois de editar o frontend | O Vite do contêiner não vê as edições feitas no Windows | `docker compose stop frontend` e `docker compose up -d frontend`, depois recarregue | [Vite no contêiner](../../docs/_shared/learn/2026-12-04-container-vite-misses-windows-edits.md) |
| A verificação local não acha a pendência do `PROGRESSO`, ou o código não bate com o que a sessão na nuvem descreveu | O checkout está atrás do `origin`: o `git status` só compara com a última busca | `git fetch origin <branch>`, compare `HEAD` com `origin/<branch>`, `git pull --ff-only`, `docker compose up -d --build` e `alembic upgrade head` | [checkout atrás](../../docs/_shared/learn/2026-12-07-local-checkout-behind-cloud-pushes.md) |
| Campo com máscara fica com o texto anexado | `focus()` + `type` acrescenta ao valor | `select()` no mesmo script do `focus()` | [campo mascarado](../../docs/_shared/learn/2026-10-26-masked-field-typing-appends.md) |
| `get_screenshot` do Figma devolve `403` | O proxy bloqueia a imagem | Peça ao usuário o SVG exportado do frame e renderize com o Chromium headless (cópia sem `#` no nome) | [Figma](../../docs/_shared/learn/2026-10-13-figma-screenshot-blocked-render-svg.md) |
| O `git mv` que ativou a spec entrou no commit errado | O `git mv` grava no índice e todo commit leva o índice | `git commit <arquivos>` ou confira `git diff --cached --stat` | [git mv](../../docs/_shared/learn/2026-11-13-activated-spec-rename-sweeps-into-commit.md) |
| A suíte local falha igual depois de corrigir uma migração não commitada | O `ristoapp_test` já tem a revisão aplicada e o `upgrade head` não a roda de novo; `DROP DATABASE` é proibido | `downgrade -1` + `upgrade head` no banco do Alembic e `TEST_DATABASE_URL` para um banco de testes novo | [migração editada](../../docs/_shared/learn/2026-11-19-test-db-keeps-old-migration.md) |
| `alembic downgrade -1` recusado ("Permission ... denied") mesmo com a autorização do usuário na conversa | O classificador de permissões da sessão bloqueia a ação destrutiva | Não repita nem contorne: valide `upgrade head` e `check`, registre o `downgrade` como "não verificado" e peça ao usuário | [downgrade recusado](../../docs/_shared/learn/2026-11-25-cloud-downgrade-blocked-by-permission.md) |
| Verificação com Playwright: tela vazia e `409` no `POST /auth/refresh` a partir do segundo contexto | O cookie de refresh gira a cada uso; o `storageState` reaproveitado leva um cookie velho | Login pela API em cada contexto (`context.request.post('/auth/login')`) | [refresh por contexto](../../docs/_shared/learn/2026-11-26-playwright-refresh-rotates-login-per-context.md) |
| `python3` é 3.13 e o projeto pede 3.14 | O `python3` do sistema não é o do projeto | Use `uv run`. Scripts fora do projeto: só a biblioteca padrão | Visto em 2026-11-17 |

## 4. Limites

- **Falha de ambiente persistente:** o mesmo comando falhou duas vezes com o mesmo sintoma → pare, registre como "não verificado" com o motivo e siga (`@/AGENT.md` §7). Nunca espere em laço.
- **Não pare** processo nem container que você não subiu; **não leia nem imprima** `backend/.env`; **nenhuma escrita** no Neon (`@/AGENT.md` §6.3).
- Migração só contra banco local ou de testes (`@/skills/migration/SKILL.md`).
- **`downgrade -1`: pergunte antes**, mesmo quando o usuário pediu "sobe e desce" (`@/AGENT.md` §6.2). Diga que ele apaga os dados das tabelas que desfaz, confira `alembic current` e só rode depois do "sim". Depois do `downgrade`, `current` de novo e `upgrade head`.

## 5. Quando o sintoma é novo

Registre o aprendizado (`@/rules/session-learnings.md`) com `Tipo: ambiente` e **acrescente a linha na §3 e, se couber, na §2**. O validador (`python3 .agent/tools/check_harness.py --check environment`) falha se um aprendizado `Tipo: ambiente` de `_shared` não estiver linkado nesta skill.
