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
| `components` (UI base e layout) | Implementado (UI-01 a UI-09; leitor de QR e etiquetas: UI-08 e UI-09; aviso de saldo desatualizado: UI-14; barra de filtros e rodapé da tabela: UI 15; linha expansível do `BaseTable`: UI 16; progresso, chips e botão tracejado das contagens: UI 17) | `@/docs/components/` | `@/specs/components/` |
| `nav` (rotas da área autenticada) | Implementado (NAV-01) | `@/docs/nav/` | `@/specs/nav/` |
| `team` (gestão de equipe) | Implementado (Team 01–05; empresa única pela ADR-001) | `@/docs/team/` | `@/specs/team/` |
| `inventory` | Implementado (fase 1: Inventory 01–08; custo médio único: Inventory 09–10; tipo, FC e insumo semi-preparado: Inventory 11–13; lotes, separação e etiquetas: Inventory 16–20) | `@/docs/inventory/` | `@/specs/inventory/` |
| `transactions` (motor de movimentações; código dentro do `inventory`) | Implementado (11 specs na `feat/transactions`; verificação final feita; lote nas movimentações: Transactions 13–14; atalho "Ajustar estoque" das contagens: Transactions 19) | `@/docs/transactions/` | `@/specs/transactions/` |
| `tech-spec` (fichas técnicas; código no módulo `recipes`) | Implementado (backend: Inventory 11–12, Tech-spec 01–04; telas: Inventory 13, Tech-spec 05–08; verificação final feita; validade por modo de conservação: Tech-spec 10–11) | `@/docs/tech-spec/` | `@/specs/tech-spec/` |
| `production` (ordens de produção da cozinha) | Implementado (Inventory 14–15, Transactions 11–12, Tech-spec 09, Production 01–06; parte 3, lotes, validade e etiquetas: Production 07–10 com as specs do roteiro; verificação final das duas partes feita) | `@/docs/production/` | `@/specs/production/` |
| `operational` (dispositivo compartilhado da cozinha e PIN) | Implementado (backend: Operational 01–05 com CORE-02, Auth 17, Transactions 15, Inventory 22, Tech-spec 15 e Production 17, e Operational 09 com etiquetas em lote, perdas e movimentações no aparelho; frontend: UI 11–13, NAV-02, Operational 06–08, Production 18–19 e Tech-spec 16; verificação final em parte, ver o SUMMARY) | `@/docs/operational/` | `@/specs/operational/` |
| `sales` (vendas e baixa de estoque) | Implementado (backend: Transactions 18, Inventory 24, Sales 01–09; frontend: Transactions 17, Inventory 25, Sales 10–15, UI-14 e Inventory 26; verificação final V1–V14 feita; pareamento em lote e v2: Sales 16–19 com UI 16, ver o SUMMARY; deixa de baixar o estoque na série da baixa por contagem, não implementada) | `@/docs/sales/` | `@/specs/sales/` |
| `stock-count` (contagens de estoque; backend `stock_count`, frontend `features/stock-count`) | Implementado (backend: Stock-Count 01–06 e Inventory 27; frontend: UI 17, Transactions 19 e Stock-Count 07–12; verificação ponta a ponta V1–V16 feita em 2026-11-26 (V1–V15 ✅; V16 fechado pela Stock-Count 13, responsivo), ver o SUMMARY; até a série nova, a Contagem observa e não escreve no livro-razão; série da baixa pela contagem e pela etiqueta aprovada em 2026-11-30 e em implementação (backend até a Stock-Count 23: a validação grava a baixa, o estorno a desfaz, o relatório mostra o consumo e o CMV da semana, e o CMV sai por período; ver o `PROGRESSO-CONTAGEM-E-ETIQUETA.md`): [ADR-002](./docs/stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) e [acordo](./docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md); a ADR-001 foi substituída) | `@/docs/stock-count/` | `@/specs/stock-count/` |
| `dashboard` (painel inicial do admin) | Série em implementação: 30 specs em 7 módulos escritas de 2026-12-03 a 05 (Dashboard 01–15, Inventory 37–41, Stock-Count 29–32, Sales 22, Tech-spec 20, Production 22–23, Transactions 21, NAV 03) e aceitas em 2026-12-05; a `feat/dashboard` recebeu a `feat/count-and-label` em 2026-12-05 e a série é implementada sobre ela (decisão 76; ordem no [roteiro](./specs/dashboard/ROTEIRO-IMPLEMENTACAO.md)) | `@/docs/dashboard/` | `@/specs/dashboard/` |
| `ci` (integração contínua e loop de PR) | Implementado (CI-01: workflow do GitHub Actions; CI-02: skill `pr-loop`; primeira execução real no GitHub ainda não verificada, ver o SUMMARY) | `@/docs/ci/` | `@/specs/ci/` |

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
| `@/skills/` | Procedimentos passo a passo (TDD, review, migração, docs, design, specs, verificação ponta a ponta, handbook do módulo) | Quando a tarefa bate com a coluna "Quando usar" da seção 4 |
| `@/docs/{module}/` | Conhecimento consolidado do módulo: visão geral, resumo, histórico, aprendizados e telas do Figma | **Primeiro passo** de toda tarefa |
| `@/specs/{module}/` | O que implementar: specs numeradas, índice e ordem de dependência | Depois dos docs, para achar a spec certa |
| `@/specs/active/` | A spec em andamento (no máximo uma) | Ao começar e ao retomar trabalho |
| `@/evals/` | Cenários para avaliar se o agente segue este Harness | Só quando pedido ou ao alterar o Harness |
| `@/CODEMAP.md` | Mapa módulo → backend → frontend → docs → specs, e dependências entre módulos | Quando você sabe só o módulo (ou só a pasta de código) e precisa achar o resto |
| `@/tools/` | Validador do Harness e dos READMEs de código (`check_harness.py`) | Ao mexer na estrutura do Harness ou de uma pasta de código com README (§5); ao fim da sessão (§8) |

Cada pasta tem um `README.md` com o contrato dela.

---

## 3. Fluxo obrigatório de trabalho

Toda tarefa segue uma de duas trilhas. Escolha no início e diga ao usuário qual é e por quê, em uma linha. Na dúvida entre as duas, pergunte.

| Trilha | Quando | Fluxo |
|--------|--------|-------|
| **Completa** | Implementar uma spec; criar endpoint, tela, model, migração ou dependência; mudar contrato da API, autenticação, permissões ou isolamento de tenant | §3.1 (skill `doc`) |
| **Leve** | Correção pontual, ajuste visual ou de texto, refatoração pequena dentro de um módulo, pergunta ou investigação, ajuste de docs ou do Harness | §3.2 |

O custo do processo acompanha o tamanho da tarefa. Em qualquer trilha, rode só o que a mudança pede e uma rodada completa de verificação no fim (§7, "Verificação").

### 3.1. Trilha completa

Segue a skill **`doc`** (`@/skills/doc/SKILL.md`). Resumo:

1. **Identificar o módulo** da intenção (`auth`, `inventory`, `components`...). Na dúvida, perguntar.
2. **Ler `@/docs/{module}/`**: `SUMMARY.md`, `CHANGELOG.md` (entradas recentes), o índice `learn/README.md` (e o de `@/docs/_shared/learn/`) e **todo** aprendizado que a tarefa toca. Do `README.md` do módulo, só as seções que a tarefa toca.
3. **Ir para `@/specs/{module}/README.md`** e escolher a spec pela ordem de dependência. Se houver algo em `@/specs/active/`, retomar essa spec. Sem spec para a tarefa: planejar e escrever com a skill `spec`.
4. **Ativar a spec** (mover para `@/specs/active/`), implementar com as skills necessárias e cumprir os critérios de aceite. Antes de editar uma pasta de código, leia o `README.md` dela (§5).
5. **Concluir**: rodar a verificação completa uma vez, revisar (skill `code-review`), verificar no navegador quando um critério de aceite pedir e ao fim da série (skill `verify`), mover a spec para `@/specs/{module}/completed/`, atualizar `CHANGELOG.md` (e `SUMMARY.md` na spec avulsa ou no fim da série) e registrar aprendizados (regra `session-learnings`).

### 3.2. Trilha leve

1. **Contexto mínimo:** `SUMMARY.md` do módulo, os índices de `learn/` (módulo e `_shared`) e só os aprendizados que a tarefa toca. Spec e `README.md` do módulo só na seção que a tarefa pede. Não leia skills que a tarefa não usa. Para achar o arquivo certo, comece pelo `README.md` da pasta de código (§5).
2. **Sem ativar spec.** Se a mudança altera um comportamento descrito numa spec concluída, acrescente nela uma nota de revisão (`> **Revisão N (YYYY-MM-DD):** ...`).
3. **Testes:** mudança de comportamento segue a skill `tdd`, rodando só os testes dos arquivos tocados. A verificação completa do lado afetado roda uma vez, quando o usuário encerrar a rodada ou ao fim da tarefa.
4. **Sem `verify`**, salvo pedido do usuário.
5. **Revisão curta** (skill `code-review` §0) sobre o diff, **no formato da §3 da skill**, mesmo que você já tenha olhado o diff: abra o `SKILL.md`. Sem achados, diga "sem achados" e o que foi verificado.
6. **Docs:** uma entrada no `CHANGELOG.md` do módulo, se o comportamento mudou. `SUMMARY.md` só se mudou o que está pronto ou as pendências. Aprendizados pela regra `session-learnings`.
7. **Subir de trilha:** se a tarefa passar a pedir algo da trilha completa (endpoint, model, migração, dependência, código de produção de outro módulo), pare, diga isso ao usuário e siga a §3.1.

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
| `doc` | `@/skills/doc/SKILL.md` | **Início e fim de toda tarefa da trilha completa** (§3.1) |
| `tdd` | `@/skills/tdd/SKILL.md` | Qualquer código novo ou alteração de comportamento (backend ou frontend) |
| `migration` | `@/skills/migration/SKILL.md` | Criar ou alterar models SQLAlchemy, gerar ou aplicar migrações Alembic |
| `design` | `@/skills/design/SKILL.md` | Implementar ou ajustar telas e componentes visuais a partir do Figma (frame lido pelo Figma MCP; SVGs de `@/docs/{module}/figma/` como snapshot e plano B) |
| `verify` | `@/skills/verify/SKILL.md` | Verificação ponta a ponta local (stack, contas de teste, fluxos no navegador) quando um critério de aceite pedir o navegador, ao fim de uma série de specs e quando o usuário pedir |
| `environment` | `@/skills/environment/SKILL.md` | Antes de rodar a suíte do backend, validar migração ou verificar no navegador, e quando um comando falhar por causa do ambiente (Docker, Postgres, porta, proxy, navegador) |
| `code-review` | `@/skills/code-review/SKILL.md` | Antes de concluir uma spec, na versão curta ao fim da trilha leve (§3.2) e quando o usuário pedir revisão ("revisa", "review", "olha o que está pendente"). **Abra a skill e use o formato da §3**: revisão em texto livre não vale |
| `spec` | `@/skills/spec/SKILL.md` | Planejar um módulo ou série (acordo, ADR, roteiro) e escrever ou revisar specs no modelo padrão, com o checklist de validação |
| `handbook` | `@/skills/handbook/SKILL.md` | Documentar um módulo implementado para pessoas em três artefatos (Visão Geral, Especificação de Negócio, Documentação Técnica), publicados na pasta do módulo no ClickUp. Sob demanda, ou quando a skill `doc` §7.4 sugerir |
| `pr-loop` | `@/skills/pr-loop/SKILL.md` | Acompanhar um PR já aberto: reagir a CI vermelho e a comentários de revisão, corrigir, verificar e enviar, com limites fixos. Só a pedido do usuário |
| `series` | `@/skills/series/SKILL.md` | Conduzir uma série que cruza camadas, do acordo (dependências e conflitos em lotes de 3 sugestões e 1 recomendação) ao design em sessão separada e à implementação com duas sessões (backend e frontend) coordenadas por mensagens e gate. Ao planejar um módulo ou série nova, ao abrir a sessão de design e ao coordenar sessões em paralelo |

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

### READMEs de código

Cada pasta importante tem um `README.md` que diz o que há nela e onde achar cada arquivo: `backend/src/core`, `backend/src/modules/*`, `frontend/src/features/*` e `frontend/src/shared/{api,components,composables,layout,utils}`. **Leia o README da pasta antes de varrê-la ou editá-la.** Ele indexa só o primeiro nível, não substitui spec nem `SUMMARY.md`.

Criou, renomeou ou apagou um arquivo ou subpasta do primeiro nível de uma dessas pastas? Atualize a tabela do README na mesma tarefa. O formato e as checagens estão em `@/tools/README.md`.

---

## 6. Comandos

O `.claude/settings.json` bloqueia de fato os comandos proibidos. A lista abaixo explica o motivo e cobre o que o bloqueio automático não alcança.

### 6.1. Permitidos sem pedir confirmação

O `.claude/settings.json` libera estes comandos em Bash e em PowerShell. Comando novo nesta lista entra lá também, nas duas formas.

| Área | Comandos |
|------|----------|
| Git (leitura) | `git status`, `git diff`, `git log`, `git show`, `git branch --show-current` |
| Backend (em `backend/`) | `uv run pytest ...`, `uv sync`, `uv run alembic current / history / heads / check`, `uv run alembic revision --autogenerate -m "..."`, `uv run alembic upgrade head` (**só banco local ou de testes**) |
| Frontend (em `frontend/`) | `npm run dev`, `npm run build`, `npm run test`, `npm run lint`, `npx vitest run`, `npx vitest related ... --run`, `npx vue-tsc --noEmit -p tsconfig.app.json` (sem o `-p` não checa nada: o `tsconfig.json` da raiz só tem referências), `npm run storybook` |
| Docker | `docker compose up [-d] [--build]`, `docker compose ps`, `docker compose logs`, `docker compose exec backend ...`, `docker compose stop`, `docker compose down` (sem `-v`) |
| Diagnóstico | `Get-NetTCPConnection` (portas em uso, skill `verify` §1.1) |
| Harness | `python3 .agent/tools/check_harness.py` (só leitura: valida links, índices e READMEs) |
| Arquivos | Ler, buscar e editar arquivos do repositório; `git mv` dentro de `.agent/specs/` |

### 6.2. Permitidos só com confirmação explícita do usuário

- `git add`, `git commit`, `git push` (sem force), criar branch. **Só commitar quando o usuário pedir.** Mensagens em inglês, no padrão Conventional Commits.
- Instalar ou remover dependências (`uv add`, `npm install <pkg>`), exceto as já previstas na spec ativa.
- `uv run alembic downgrade -1` (só banco local ou de testes, para validar a migração). **Pergunte antes de rodar**, mesmo que a tarefa do usuário cite o `downgrade` ("confere se sobe e desce"): o pedido da tarefa não conta como confirmação. A pergunta diz que o `downgrade` apaga os dados das tabelas que desfaz.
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
- **Escopo:** implementar só o que a spec ativa pede (YAGNI). Melhorias fora do escopo → anotar e sugerir, não implementar. Precisar alterar **código de produção** fora de "Arquivos afetados" da spec (outro módulo, `core`/`shared`, contrato da API, model, migração, dependência, segurança) é **divergência**: pare e pergunte **antes** de editar. Arquivos de apoio (testes, fixtures, índices e re-exports, tipos e docs do próprio módulo) seguem sem parar e ficam registrados na spec (skill `doc` §5).
- **Testes:** nenhuma spec é concluída com teste falhando ou sem os casos de teste listados nela.
- **Verificação:** durante o trabalho, rode só os testes do que mudou. Suíte completa do lado afetado, `vue-tsc` e lint rodam **uma vez**, depois da última mudança de código (skill `tdd` §6), e a revisão reaproveita essa saída. Rodar de novo só se o código mudou. "Suíte completa do lado afetado" é a suíte **inteira** desse lado (`TEST_DB=local uv run pytest` no backend; `npm run test` no frontend), não só a pasta da feature. Se um comando composto for negado, rode as partes separadas **uma vez cada**, sem repetir as que já passaram.
- **CI:** todo PR para a `develop` ou a `main` roda `.github/workflows/ci.yml` (backend: pytest com Postgres local; frontend: lint, Vitest e build com `vue-tsc -b`). É a rede de segurança, não substitui a verificação local acima. O check único é o `CI result`. CI vermelho num PR acompanhado: skill `pr-loop`. O `frontend/package-lock.json` está no `.gitignore`, então o CI usa `npm install` (ver o aprendizado em `@/docs/_shared/learn/`).
- **Limite de tentativas:** o mesmo comando ou ferramenta falhou duas vezes com o mesmo sintoma → pare de tentar.
  - **Falha de ambiente** (painel do navegador sem desenhar, Docker ou sandbox sem resposta, porta ocupada, rede, Neon): registre como "não verificado", com o motivo, e siga com o resto. Se ela bloqueia um critério de aceite, pergunte ao usuário.
  - **Falha do código:** antes da terceira tentativa, investigue a causa uma vez (log, código, teste isolado). Não varie flags nem repita o comando às cegas.
  - Nunca espere em laço (`sleep`, polling) por algo fora do seu controle.
- **Arquivos provisórios:** arquivos como `features/auth/Component.vue`, `composable.ts`, `View.vue`, `schemas.ts` e `shared/api.ts` são **marcadores** da estrutura inicial. As specs dizem quando substituí-los. Não os use como exemplo de padrão.

---

## 8. Ao terminar qualquer sessão

- [ ] Trilha completa: spec ativa movida ou com status atualizado (skill `doc`)
- [ ] Revisão da skill `code-review` entregue **no formato da §3 da skill**, sobre o diff de cada spec concluída (antes do commit dela; numa série, a cada spec, não só no fim) e, na versão curta, ao fim da trilha leve. Revisão de cabeça não conta (aprendizado `@/docs/_shared/learn/2026-11-19-series-skips-code-review-format.md`)
- [ ] Aprendizados importantes registrados em `@/docs/{module}/learn/` (regra `@/rules/session-learnings.md`)
- [ ] `CHANGELOG.md` do módulo atualizado por spec concluída (ou por mudança de comportamento na trilha leve); `SUMMARY.md` na spec avulsa ou no fim da série
- [ ] Mexeu na estrutura de uma pasta com README (§5) ou do Harness: `python3 .agent/tools/check_harness.py` sem achados. O hook `pre-commit` (`.githooks/`, ative com `git config core.hooksPath .githooks`) roda o mesmo validador a cada commit
- [ ] Resumo final para o usuário: trilha usada, o que foi feito, o que foi verificado (e como), o que ficou "não verificado" (e por quê) e o que ficou pendente
