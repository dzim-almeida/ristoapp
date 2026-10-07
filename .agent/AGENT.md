# AGENT.md — RistoApp

Ponto de entrada do agente. Leia este arquivo inteiro antes de qualquer tarefa. Ele indexa o resto do Harness: abra os outros arquivos **só quando a tarefa pedir**.

> Caminhos com `@/` são relativos a `.agent/`. Caminhos sem prefixo são relativos à raiz do repositório.

---

## 1. O projeto em 30 segundos

**RistoApp** é um SaaS **multi-tenant** de gestão de estoque e CMV (custo da mercadoria vendida) para restaurantes. Cada restaurante é uma `company`. Cada usuário pertence a **uma única empresa**, com um papel (`admin`, `stockist`, `cook`): o admin cadastra os funcionários com senha provisória, e contas multiempresa foram adiadas ([ADR-001](./docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)). **Nenhum dado de negócio pode vazar entre empresas.**

| Módulo | Situação | Docs | Specs |
|--------|----------|------|-------|
| `core` (infra do backend) | Implementado (CORE-01; logging por módulo) | `@/docs/core/` | `@/specs/core/` |
| `auth` | Implementado (Specs 01–15) | `@/docs/auth/` | `@/specs/auth/` |
| `components` (UI base e layout) | Implementado (UI-01 a UI-04) | `@/docs/components/` | `@/specs/components/` |
| `nav` (rotas da área autenticada) | Implementado (NAV-01) | `@/docs/nav/` | `@/specs/nav/` |
| `team` (gestão de equipe) | Implementado (Team 01–05; empresa única pela ADR-001) | `@/docs/team/` | `@/specs/team/` |
| `inventory` | Especificado (fase 1: Inventory 01–08 e UI-05 aprovadas; implementação pelo roteiro) | `@/docs/inventory/` | `@/specs/inventory/` |

### Stack

| Camada | Tecnologia |
|--------|------------|
| Frontend | Vue 3 + TypeScript + Vite · Pinia · TanStack Query · TanStack Form · zod · Tailwind 4 · Vitest |
| Backend | Python 3.14 + FastAPI · SQLAlchemy 2.0 (async, psycopg3) · Pydantic Settings · Alembic · pytest (anyio) |
| Banco | PostgreSQL 16 (local no Docker, Neon em produção) |
| Ferramentas | `uv` (Python), `npm` (Node), Docker Compose (dev) |
| Deploy | Vercel (frontend) · Render (backend) · Neon (banco) |

---

## 2. Índice de `.agent/`

| Pasta / arquivo | Responsabilidade | Quando abrir |
|-----------------|------------------|--------------|
| `@/AGENT.md` | Este índice: regras globais, comandos e arquitetura resumida | Sempre (já carregado) |
| `@/rules/` | Regras **obrigatórias** de arquitetura e de processo | Antes de criar ou mover arquivos; ao fim de toda sessão |
| `@/skills/` | Procedimentos passo a passo (TDD, review, migração, docs, design, specs, verificação ponta a ponta) | Quando a tarefa bate com a coluna "Quando usar" da seção 4 |
| `@/docs/{module}/` | Conhecimento consolidado do módulo: visão geral, resumo, histórico, aprendizados e telas do Figma | **Primeiro passo** de toda tarefa |
| `@/specs/{module}/` | O que implementar: specs numeradas, índice e ordem de dependência | Depois dos docs, para achar a spec certa |
| `@/specs/active/` | A spec em andamento (no máximo uma) | Ao começar e ao retomar trabalho |
| `@/evals/` | Cenários para avaliar se o agente segue este Harness | Só quando pedido ou ao alterar o Harness |

Cada pasta tem um `README.md` com o contrato dela.

---

## 3. Fluxo obrigatório de trabalho

Toda tarefa de implementação segue a skill **`doc`** (`@/skills/doc/SKILL.md`). Resumo:

1. **Identificar o módulo** da intenção (`auth`, `inventory`, `components`...). Na dúvida, perguntar.
2. **Ler `@/docs/{module}/`**: `README.md`, `SUMMARY.md`, `CHANGELOG.md`, o índice `learn/README.md` (e o de `@/docs/_shared/learn/`) e **todo** aprendizado que a tarefa toca.
3. **Ir para `@/specs/{module}/README.md`** e escolher a spec pela ordem de dependência. Se houver algo em `@/specs/active/`, retomar essa spec. Sem spec para a tarefa: planejar e escrever com a skill `spec`.
4. **Ativar a spec** (mover para `@/specs/active/`), implementar com as skills necessárias e cumprir os critérios de aceite.
5. **Concluir**: verificar ponta a ponta quando houver tela ou fluxo entre frontend e backend (skill `verify`), revisar (skill `code-review`), mover a spec para `@/specs/{module}/completed/`, atualizar `SUMMARY.md` e `CHANGELOG.md` e registrar aprendizados (regra `session-learnings`).

**Hierarquia de fontes** (em caso de conflito, a de cima vence e o agente **para e pergunta** antes de seguir):

1. Instrução explícita do usuário na conversa
2. Spec ativa
3. `@/rules/`
4. `@/docs/{module}/`
5. `@/skills/`
6. Código existente (marcadores provisórios não são referência de padrão)

Nunca "corrija" uma spec em silêncio. Divergência encontrada → registrar e perguntar.

---

## 4. Skills

| Skill | Arquivo | Quando usar |
|-------|---------|-------------|
| `doc` | `@/skills/doc/SKILL.md` | **Início e fim de toda tarefa** de implementação |
| `tdd` | `@/skills/tdd/SKILL.md` | Qualquer código novo ou alteração de comportamento (backend ou frontend) |
| `migration` | `@/skills/migration/SKILL.md` | Criar ou alterar models SQLAlchemy, gerar ou aplicar migrações Alembic |
| `design` | `@/skills/design/SKILL.md` | Implementar ou ajustar telas e componentes visuais a partir do Figma (frame lido pelo Figma MCP; SVGs de `@/docs/{module}/figma/` como snapshot e plano B) |
| `verify` | `@/skills/verify/SKILL.md` | Verificação ponta a ponta local (stack, contas de teste, fluxos no navegador) ao concluir spec com tela ou fluxo entre frontend e backend, e ao fim de uma série |
| `code-review` | `@/skills/code-review/SKILL.md` | Antes de concluir uma spec e quando o usuário pedir revisão |
| `spec` | `@/skills/spec/SKILL.md` | Planejar um módulo ou série (acordo, ADR, roteiro) e escrever ou revisar specs no modelo padrão, com o checklist de validação |

---

## 5. Arquitetura (resumo)

Detalhes e regras estritas: `@/rules/frontend-architecture.md` e `@/rules/backend-architecture.md`. Formato da API (rotas, status, envelope, erros): `@/rules/api-contract.md`.

### Frontend — arquitetura por features (`frontend/src/`)

```
main.ts · router.ts · App.vue      composição da aplicação
shared/                            código transversal; NUNCA importa de features/
  api/ components/ layout/ utils/ assets/
features/{feature}/                uma pasta por domínio (auth, inventory...)
  views/ components/ composables/ store.ts service.ts schemas/ types.ts route.ts
```

Dependência em uma direção só: `views → components/composables → store/service → schemas/types → shared/api`.

### Backend — monolito modular (`backend/src/`)

```
main.py                            composição: routers, handlers, middlewares
core/                              infraestrutura transversal; NUNCA importa de modules/
  config.py logging.py errors.py database/{base,session}.py
modules/{module}/                  um módulo por domínio (auth, inventory...)
  public.py router.py schema.py service.py dependencies.py errors.py database/{model,repository}.py
```

Dependência em uma direção só: `router → service → repository → model`. Entre módulos, só pelo `public.py` do outro módulo. Todo dado de negócio é filtrado por `company_id` vindo do `SecurityContext`, nunca do cliente.

---

## 6. Comandos

O `.claude/settings.json` bloqueia de fato os comandos proibidos. A lista abaixo explica o motivo e cobre o que o bloqueio automático não alcança.

### 6.1. Permitidos sem pedir confirmação

| Área | Comandos |
|------|----------|
| Git (leitura) | `git status`, `git diff`, `git log`, `git show`, `git branch --show-current` |
| Backend (em `backend/`) | `uv run pytest ...`, `uv sync`, `uv run alembic current / history / heads / check`, `uv run alembic revision --autogenerate -m "..."`, `uv run alembic upgrade head` (**só banco local ou de testes**) |
| Frontend (em `frontend/`) | `npm run dev`, `npm run build`, `npm run test`, `npm run lint`, `npx vitest run`, `npx vue-tsc --noEmit`, `npm run storybook` |
| Docker | `docker compose up [-d] [--build]`, `docker compose ps`, `docker compose logs`, `docker compose exec backend ...`, `docker compose down` (sem `-v`) |
| Arquivos | Ler, buscar e editar arquivos do repositório; `git mv` dentro de `.agent/specs/` |

### 6.2. Permitidos só com confirmação explícita do usuário

- `git add`, `git commit`, `git push` (sem force), criar branch. **Só commitar quando o usuário pedir.** Mensagens em inglês, no padrão Conventional Commits.
- Instalar ou remover dependências (`uv add`, `npm install <pkg>`), exceto as já previstas na spec ativa.
- `uv run alembic downgrade -1` (só banco local ou de testes, para validar a migração).
- Apagar arquivos que o agente não criou nesta sessão.
- Qualquer comando contra um banco que não seja local ou de testes.

### 6.3. Proibidos (não executar nem com pedido indireto; orientar o usuário a fazer)

| Comando | Motivo |
|---------|--------|
| `git push --force` / `-f`, `git push` para `main` | Reescreve ou publica histórico compartilhado |
| `git reset --hard`, `git clean -f*`, `git checkout -- .`, `git restore .`, `git stash clear`, `git branch -D` | Descarta trabalho não commitado sem volta |
| `git commit --amend` em commit já enviado, `git rebase` em branch compartilhada, `git filter-branch` | Reescreve histórico |
| `--no-verify` em qualquer comando git | Pula hooks de qualidade |
| `rm -rf`, `Remove-Item -Recurse -Force`, `rmdir /s`, `del /s` | Remoção em massa irreversível |
| `docker compose down -v`, `docker volume rm/prune`, `docker system prune` | Apaga o volume `postgres_data` (banco local inteiro) |
| `alembic downgrade base`, `DROP DATABASE/SCHEMA/TABLE`, `TRUNCATE`, `DELETE` sem `WHERE` | Destrói schema ou dados |
| Qualquer escrita no banco de **produção** (Neon) | Dados reais de clientes |
| Editar ou apagar uma migração já aplicada ou já em `main` | Quebra o histórico do Alembic em outros ambientes |
| Ler ou imprimir `backend/.env` e `.env.dev`; colocar segredos em código, logs ou docs | Vazamento de credenciais. Use `.env.example` como referência |
| `npm publish`, `uv publish` | Publicação externa |

---

## 7. Convenções globais

- **Idioma:** documentação e specs em **PT-BR**. **Código 100% em inglês**: identificadores, comentários, docstrings, mensagens de log, mensagens de exceção e de validação (ex.: erros do `Settings`), nomes de testes e mensagens de commit. **Só o texto exibido ao usuário final fica em PT-BR** (telas, mensagens de erro da API mostradas na interface), como está na spec e no Figma. Se um exemplo de código da spec trouxer texto que não é para o usuário final em PT-BR, traduza para inglês e registre como revisão da spec.
- **Branches:** nunca trabalhar direto na `main`. Padrão: `feat/<module>`, `fix/<scope>`, `chore/<scope>`. Fluxo: **feature → `develop` → `main`**. Branches saem da `develop`, e os PRs de trabalho têm base `develop` (`gh pr create --base develop`). A `main` só recebe a `develop`, num PR próprio. **Série de specs** (várias specs de um roteiro, como `auth` 13–15 e `team` 01–05): uma branch para a série inteira, um commit por spec concluída e um único PR para a `develop` no fim. Spec avulsa: uma branch por spec.
- **Escopo:** implementar só o que a spec ativa pede (YAGNI). Melhorias fora do escopo → anotar e sugerir, não implementar. Precisar criar ou alterar um arquivo que não está em "Arquivos afetados" da spec é **divergência**: pare e pergunte **antes** de editar (skill `doc` §5).
- **Testes:** nenhuma spec é concluída com teste falhando ou sem os casos de teste listados nela.
- **Arquivos provisórios:** arquivos como `features/auth/Component.vue`, `composable.ts`, `View.vue`, `schemas.ts` e `shared/api.ts` são **marcadores** da estrutura inicial. As specs dizem quando substituí-los. Não os use como exemplo de padrão.

---

## 8. Ao terminar qualquer sessão

- [ ] Spec ativa movida ou com status atualizado (skill `doc`)
- [ ] Aprendizados importantes registrados em `@/docs/{module}/learn/` (regra `@/rules/session-learnings.md`)
- [ ] `SUMMARY.md` e `CHANGELOG.md` do módulo atualizados, se alguma spec foi concluída
- [ ] Resumo final para o usuário: o que foi feito, o que foi verificado (e como) e o que ficou pendente
