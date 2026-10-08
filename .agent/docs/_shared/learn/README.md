# Índice — aprendizados compartilhados (`_shared`)

Leia este índice no início de toda tarefa (skill `doc` §2) e abra só os aprendizados cuja área bate com a tarefa. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Imagem do backend: código dentro da imagem, sem root e `UV_NO_SYNC`](./2026-09-25-backend-image-prod-and-uv-run.md) | deploy · Docker | Ao mexer no `backend/Dockerfile`, no `.dockerignore` ou no deploy do Render |
| [Ferramenta Bash do agente: heredoc longo com aspas simples quebra](./2026-10-01-agent-bash-heredoc-with-quotes.md) | ambiente do agente | Antes de rodar um script de edição com mais de algumas linhas |
| [Sandbox do terminal do agente esconde o Docker e o Postgres local](./2026-10-07-agent-sandbox-hides-docker.md) | ambiente do agente · Docker | Quando `docker` ou uma conexão em `localhost:5432` falha com o Docker Desktop aberto |
| [Arquivos de teste do backend precisam de nome único em toda a pasta `tests/`](./2026-10-07-pytest-unique-test-basenames.md) | testes · backend | Ao criar um arquivo de teste no backend, ou quando a suíte completa falha na coleta com "import file mismatch" |
| [Pydantic: `StringConstraints` numa união com `None` quebra com `null` explícito](./2026-10-08-pydantic-optional-string-constraints.md) | backend · schemas | Ao declarar um campo de texto opcional com limite de tamanho ou padrão num schema Pydantic |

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
