# Índice — aprendizados compartilhados (`_shared`)

Leia este índice no início de toda tarefa (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Imagem do backend: código dentro da imagem, sem root e `UV_NO_SYNC`](./2026-09-25-backend-image-prod-and-uv-run.md) | deploy · Docker | Ao mexer no `backend/Dockerfile`, no `.dockerignore` ou no deploy do Render |
| [Ferramenta Bash do agente: heredoc longo com aspas simples quebra](./2026-10-01-agent-bash-heredoc-with-quotes.md) | ambiente do agente | Antes de rodar um script de edição com mais de algumas linhas |
| [Sandbox do terminal do agente esconde o Docker e o Postgres local](./2026-10-07-agent-sandbox-hides-docker.md) | ambiente do agente · Docker | Quando `docker` ou uma conexão em `localhost:5432` falha com o Docker Desktop aberto |
| [Arquivos de teste do backend precisam de nome único em toda a pasta `tests/`](./2026-10-07-pytest-unique-test-basenames.md) | testes · backend | Ao criar um arquivo de teste no backend, ou quando a suíte completa falha na coleta com "import file mismatch" |
| [Pydantic: `StringConstraints` numa união com `None` quebra com `null` explícito](./2026-10-08-pydantic-optional-string-constraints.md) | backend · schemas | Ao declarar um campo de texto opcional com limite de tamanho ou padrão num schema Pydantic |
| [O `alembic` rodado do host usa o `backend/.env`, que aponta para o Neon de desenvolvimento](./2026-10-08-host-alembic-uses-neon.md) | migrações · ambiente | **Antes de qualquer comando do Alembic** fora da suíte de testes (validar migração, `check`, `autogenerate`) |
| [Story com "Cannot read properties of undefined" no render: o erro real é do setup](./2026-10-08-storybook-setup-error-hidden-by-render.md) | Storybook · frontend | Quando uma story quebra no render com "reading X of undefined", ou ao criar uma story que monta views reais (rotas ou composição) |
| [Frontend no host: sem `VITE_API_BASE_URL`, a API vai para a porta do Vite e volta 404](./2026-10-08-host-vite-without-api-url.md) | verificação · ambiente | Na skill `verify`, opção A, quando o login falha com 404 em `localhost:5173/api` |
| [Alembic em cadeia com pipe para o `tail`: um `upgrade` que falha deixa o `downgrade -1` desfazer a migração anterior](./2026-10-13-alembic-chain-hides-failed-upgrade.md) | migrações · ambiente do agente | **Antes de validar uma migração** com `upgrade` → `downgrade -1` → `upgrade`, e ao apagar uma constraint nomeada numa migração |
| [Painel do navegador oculto: a aba fica com largura 0, cai no layout de celular e congela as animações](./2026-10-13-hidden-browser-pane-zero-viewport.md) | verificação · ambiente do agente | Na skill `verify`, quando o `read_page` volta vazio ("Viewport: 0x0"), o menu some ou um painel fica fora da tela |
| [Sessão na nuvem: imagem do Figma MCP bloqueada pelo proxy; renderizar o SVG versionado](./2026-10-13-figma-screenshot-blocked-render-svg.md) | ambiente do agente · Figma | Quando o download da imagem do `get_screenshot` falhar com `403` do proxy, ou para ver uma tela a partir do SVG de `docs/{module}/figma/` |
| [Sessão na nuvem sem Docker: usar o Postgres 16 do sistema como banco local](./2026-10-22-cloud-session-local-postgres-without-docker.md) | ambiente do agente · testes · migrações | Numa sessão na nuvem, antes de rodar a suíte do backend ou validar uma migração |
| [Spec movida para `completed/` fica um nível mais funda: links para `docs/` precisam de `../../../`](./2026-10-22-completed-spec-links-one-level-deeper.md) | specs · docs | Ao concluir uma spec (skill `doc` §6), depois do `git mv` para `completed/` |
| [Erro do `axios-mock-adapter` não é `instanceof AxiosError`: `toApiError` devolve status 0](./2026-10-23-mock-adapter-error-not-axios-error.md) | testes · frontend | Ao testar o tratamento de um erro da API (status ou código) num composable ou service com o `axios-mock-adapter` |
| [No navegador do agente, digitar num campo com máscara já preenchido anexa ao texto](./2026-10-26-masked-field-typing-appends.md) | verificação · ambiente do agente | Na skill `verify`, antes de digitar em campos numéricos ou com máscara que já têm valor |
| [`FOR UPDATE` depois de uma leitura na mesma sessão devolve o objeto antigo](./2026-11-05-for-update-returns-stale-identity-map.md) | backend · transações · concorrência | Ao escrever uma consulta com trava (`with_for_update`) ou um teste de concorrência, e com `CheckViolation` só sob concorrência real |
| [Desfazer parte de um caso de uso com `begin_nested`, nunca com `session.rollback()`](./2026-10-29-session-rollback-in-service-wipes-test-data.md) | backend · testes · transações | Quando um serviço precisa desfazer parte do que gravou antes de devolver um erro, ou quando um teste perde as próprias fixtures depois de uma requisição recusada |
| [`CHECK` por status com autoflush: preencha as colunas de fechamento depois de qualquer leitura](./2026-10-29-autoflush-check-by-status.md) | backend · models | Ao fechar ou mudar o status de um registro cujas colunas um `CHECK` amarra ao status, ou com `CheckViolation` vindo de um autoflush |
| [Fixture de lista copiada do detalhe: o teste passa e a tela quebra no navegador](./2026-11-06-list-fixture-copied-from-detail.md) | frontend · testes · contrato | Ao ler um campo de uma rota de lista no frontend ou montar a fixture dela, e com "API response outside the contract" no console |
| [O `git mv` que ativa a spec fica no índice e entra no próximo commit](./2026-11-13-activated-spec-rename-sweeps-into-commit.md) | ambiente do agente · git | Numa série com um commit por spec, antes de um `--amend` ou de um commit de correção com uma spec já ativada |
| [Argumento opcional repassado como `undefined` quebra o `toHaveBeenCalledWith`](./2026-11-13-optional-trailing-arg-breaks-called-with.md) | testes · frontend | Ao acrescentar um parâmetro opcional a uma função de serviço que os testes conferem com `toHaveBeenCalledWith` |
| [`npx vue-tsc --noEmit` na raiz do frontend não checa nada](./2026-11-17-root-vue-tsc-checks-nothing.md) | ferramentas · frontend | **Antes de toda checagem de tipos do frontend** e antes de abrir PR |

## Ambiente do agente: por sintoma

Quando algo do ambiente falha e você ainda não sabe qual aprendizado abrir, comece por aqui. Cada linha aponta para o aprendizado que já existe acima.

| Sintoma | Abra |
|---------|------|
| `docker` falha, ou `localhost:5432` recusa, com o Docker Desktop aberto | [Sandbox do terminal esconde o Docker](./2026-10-07-agent-sandbox-hides-docker.md) |
| Sessão na nuvem, sem Docker, e preciso do banco para a suíte ou uma migração | [Postgres 16 do sistema como banco local](./2026-10-22-cloud-session-local-postgres-without-docker.md) |
| `alembic` rodado do host mexe no banco errado | [`alembic` do host usa o `backend/.env` (Neon)](./2026-10-08-host-alembic-uses-neon.md) |
| `upgrade` → `downgrade -1` em cadeia desfaz a migração errada | [Cadeia do Alembic esconde um `upgrade` que falhou](./2026-10-13-alembic-chain-hides-failed-upgrade.md) |
| Script de edição longo no Bash quebra por causa das aspas | [Heredoc longo com aspas simples](./2026-10-01-agent-bash-heredoc-with-quotes.md) |
| Login com `404` em `localhost:5173/api/v1` na verificação | [Frontend no host sem `VITE_API_BASE_URL`](./2026-10-08-host-vite-without-api-url.md) |
| `read_page` volta vazio ("Viewport: 0x0") ou o menu some | [Painel do navegador oculto, aba com largura 0](./2026-10-13-hidden-browser-pane-zero-viewport.md) |
| Campo com máscara fica com o texto anexado ao digitar | [Digitar em campo com máscara já preenchido](./2026-10-26-masked-field-typing-appends.md) |
| `get_screenshot` do Figma devolve `403` do proxy | [Imagem do Figma MCP bloqueada, renderizar o SVG](./2026-10-13-figma-screenshot-blocked-render-svg.md) |
| O `git mv` que ativou a spec foi parar num commit errado | [`git mv` da spec ativada entra no próximo commit](./2026-11-13-activated-spec-rename-sweeps-into-commit.md) |

## Promovidos em 2026-10-05

Estes aprendizados viraram padrão e saíram da pasta. O conteúdo está agora em:

| Tema | Onde está |
|------|-----------|
| Banco dos testes (Neon × `TEST_DB=local`), `SelectorEventLoop` no Windows, concorrência, timer do Windows, domínios de e-mail | Skill `tdd` §5.1 |
| `vue-tsc` e `erasableSyntaxOnly` nos testes, formulário com `blur`, `window.location`, rotas preguiçosas, `gcTime: 0`, assets pequenos | Skill `tdd` §5.2 |
| `erasableSyntaxOnly`, comentário antes da raiz, `withDefaults` em união, TanStack Form `onBlur`, `z.input` | `@/rules/frontend-architecture.md` §4 |
| Paleta e cursor do Tailwind 4 | Skill `design` §2.1 |
| `NAMING_CONVENTION` em migrações antigas | Skill `migration` §2, regra 6 |
| `src/__init__.py` e imports `from src...` | `@/rules/backend-architecture.md` §3 |
| Um só query model por rota no FastAPI | `@/rules/api-contract.md` §4 |
| Vite no Docker (Windows) sem ver edições do host | Skill `verify` §1.2 |
