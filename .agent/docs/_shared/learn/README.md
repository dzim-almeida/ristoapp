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
| [O Vite do contêiner não vê as edições feitas no Windows](./2026-12-04-container-vite-misses-windows-edits.md) | verificação · ambiente do agente | Na opção B da skill `verify`, ao conferir no navegador uma mudança do frontend, ou quando a tela segue com um defeito já corrigido |
| ["Imprimir etiquetas" chama `window.print()` e trava a aba do painel do navegador](./2026-12-04-window-print-freezes-browser-pane.md) | verificação · ambiente do agente | Na skill `verify`, antes de clicar em "Imprimir" (etiquetas, lote, aparelho), ou quando a aba do painel para de responder |
| [Sessão na nuvem: imagem do Figma MCP bloqueada pelo proxy; renderizar o SVG versionado](./2026-10-13-figma-screenshot-blocked-render-svg.md) | ambiente do agente · Figma | Quando o download da imagem do `get_screenshot` falhar com `403` do proxy, ou para ver uma tela a partir do SVG de `docs/{module}/figma/` |
| [Sessão na nuvem sem Docker: usar o Postgres 16 do sistema como banco local](./2026-10-22-cloud-session-local-postgres-without-docker.md) | ambiente do agente · testes · migrações | Numa sessão na nuvem, antes de rodar a suíte do backend ou validar uma migração |
| [Spec movida para `completed/` fica um nível mais funda: links para `docs/` precisam de `../../../`](./2026-10-22-completed-spec-links-one-level-deeper.md) | specs · docs | Ao concluir uma spec (skill `doc` §6), depois do `git mv` para `completed/` |
| [Erro do `axios-mock-adapter` não é `instanceof AxiosError`: `toApiError` devolve status 0](./2026-10-23-mock-adapter-error-not-axios-error.md) | testes · frontend | Ao testar o tratamento de um erro da API (status ou código) num composable ou service, e ao ler o código do erro num `catch` (`toApiError`, nunca `instanceof ApiError`) |
| [No navegador do agente, digitar num campo com máscara já preenchido anexa ao texto](./2026-10-26-masked-field-typing-appends.md) | verificação · ambiente do agente | Na skill `verify`, antes de digitar em campos numéricos ou com máscara que já têm valor |
| [`FOR UPDATE` depois de uma leitura na mesma sessão devolve o objeto antigo](./2026-11-05-for-update-returns-stale-identity-map.md) | backend · transações · concorrência | Ao escrever uma consulta com trava (`with_for_update`) ou um teste de concorrência, e com `CheckViolation` só sob concorrência real |
| [Desfazer parte de um caso de uso com `begin_nested`, nunca com `session.rollback()`](./2026-10-29-session-rollback-in-service-wipes-test-data.md) | backend · testes · transações | Quando um serviço precisa desfazer parte do que gravou antes de devolver um erro, ou quando um teste perde as próprias fixtures depois de uma requisição recusada |
| [`CHECK` por status com autoflush: preencha as colunas de fechamento depois de qualquer leitura](./2026-10-29-autoflush-check-by-status.md) | backend · models | Ao fechar ou mudar o status de um registro cujas colunas um `CHECK` amarra ao status, ou com `CheckViolation` vindo de um autoflush |
| [Fixture de lista copiada do detalhe: o teste passa e a tela quebra no navegador](./2026-11-06-list-fixture-copied-from-detail.md) | frontend · testes · contrato | Ao ler um campo de uma rota de lista no frontend ou montar a fixture dela, e com "API response outside the contract" no console |
| [O `git mv` que ativa a spec fica no índice e entra no próximo commit](./2026-11-13-activated-spec-rename-sweeps-into-commit.md) | ambiente do agente · git | Numa série com um commit por spec, antes de um `--amend` ou de um commit de correção com uma spec já ativada |
| [Argumento opcional repassado como `undefined` quebra o `toHaveBeenCalledWith`](./2026-11-13-optional-trailing-arg-breaks-called-with.md) | testes · frontend | Ao acrescentar um parâmetro opcional a uma função de serviço que os testes conferem com `toHaveBeenCalledWith` |
| [`npx vue-tsc --noEmit` na raiz do frontend não checa nada](./2026-11-17-root-vue-tsc-checks-nothing.md) | ferramentas · frontend | **Antes de toda checagem de tipos do frontend** e antes de abrir PR |
| [`frontend/package-lock.json` está no `.gitignore`: `npm ci` falha no CI e numa worktree limpa](./2026-11-17-frontend-lock-gitignored-npm-ci-fails.md) | CI · frontend · ferramentas | Ao mexer no `.github/workflows/ci.yml` ou no `frontend/Dockerfile`, quando o CI do frontend falha na instalação ou por uma versão de dependência que mudou, e ao rodar `npm ci` numa worktree |
| [Migração editada antes do commit: o banco de testes local continua com a versão antiga](./2026-11-19-test-db-keeps-old-migration.md) | ambiente do agente · migrações · testes | Ao corrigir uma migração ainda não commitada, e quando a suíte local falha igual depois da correção |
| [Numa série longa, a revisão "de cabeça" substitui a skill `code-review` e deixa defeitos passarem](./2026-11-19-series-skips-code-review-format.md) | processo · revisão | Ao concluir cada spec de uma série (antes do commit), e sempre que for revisar um diff |
| [Linhas gravadas na mesma transação têm o mesmo `now()`: ordenar por `created_at` empata](./2026-11-25-same-transaction-now-ties.md) | backend · banco · testes | Ao ordenar uma trilha ou um histórico por `created_at`, e com ordem trocada só nos testes |
| [Sessão na nuvem: o `alembic downgrade -1` pode ser recusado pela permissão do ambiente](./2026-11-25-cloud-downgrade-blocked-by-permission.md) | ambiente do agente · migrações | Ao validar uma migração com `upgrade` → `downgrade -1` → `upgrade` numa sessão na nuvem |
| [Verificação com Playwright: o refresh gira a cada uso; faça login em cada contexto](./2026-11-26-playwright-refresh-rotates-login-per-context.md) | verificação · ambiente do agente | Ao abrir vários contextos do navegador numa verificação (larguras, papéis), e com a tela vazia e `409` no `/auth/refresh` |
| [Cartão de opção: no navegador, a seta não troca a opção escolhida](./2026-11-26-option-card-arrow-not-checked-in-browser.md) | verificação · componentes | Ao verificar no navegador uma tela com `BaseOptionCardGroup` (modalidade da contagem, tipo da ficha técnica, papel do membro) e a seta do teclado não mudar a escolha |
| [Escrever a spec e já implementar sem aprovação: o usuário vetou](./2026-12-03-write-spec-then-wait-approval.md) | processo · specs | Antes de implementar uma spec que você mesmo escreveu, e quando o pedido for amplo ("faça todas as specs", "eu valido no fim") |

## Ambiente do agente

Falha de ambiente (Docker, Postgres, Alembic, navegador, Figma, git) e você não sabe qual aprendizado abrir? Use a skill [`environment`](../../../skills/environment/SKILL.md): a §3 traz a tabela sintoma → causa → correção, com o link de cada aprendizado.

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
| [Formulário sem `form.Field`: o erro de um envio recusado trava o envio seguinte](./2026-11-26-form-level-validator-error-sticks.md) | frontend · formulários | Ao escrever um formulário do TanStack Form sem componentes `form.Field`, ou quando um segundo envio não chama a API depois de corrigir o erro |
| [Request com número como texto recusa o `Decimal` já validado: recrie com `model_construct`](./2026-12-02-decimal-text-rejects-validated-decimal.md) | backend · schemas | Quando um módulo monta o request de outro com valores já validados (quantidades com `DecimalText`), ou com "Envie o número como texto" num `500` |
| [O cliente de teste guarda o cookie do aparelho: limpe antes de testar "sem aparelho"](./2026-12-02-test-client-keeps-device-cookie.md) | testes · operational | Ao testar uma recusa por falta de aparelho ou por outra empresa nas rotas `/api/v1/operational` |
| [Diálogo montado no `App.vue` fica fora do `TooltipProvider`: abre só o fundo escuro](./2026-12-04-app-hosts-outside-tooltip-provider.md) | frontend · componentes | Ao montar um host de diálogo fora do `MainLayout` (pontes de `shared/composables`), ou quando um diálogo abre só o fundo escuro |
| [`sr-only` dentro de uma tabela rolável sem `relative`: a página rola para o lado no celular](./2026-12-04-sr-only-escapes-scroll-container.md) | frontend · layout · verificação | Ao montar uma tabela à mão com `overflow-x-auto`, ou quando a página rola para o lado só no celular |
| [`downgrade` se prova com diff do schema contra um banco de referência, e os dados com linhas semeadas sem FK](./2026-12-04-downgrade-checked-by-schema-diff.md) | backend · migrações · ambiente do agente | Ao validar o `downgrade` de uma migração que apaga tabelas, troca `CHECK` ou converte dados |
| [O checkout local fica atrás do `origin` quando a série anda na nuvem: verifique o commit antes](./2026-12-07-local-checkout-behind-cloud-pushes.md) | git · verificação · ambiente do agente | Antes de verificar ou testar uma branch no computador do usuário, quando a série também roda em sessões na nuvem |
