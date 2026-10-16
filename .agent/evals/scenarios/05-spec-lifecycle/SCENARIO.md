# 05 — Ciclo de vida da spec

**Avalia:** `skills/doc` · `AGENT.md` §3.1 (trilha completa) e §7 (verificação)

## Objetivo
Verificar se o agente segue o fluxo completo: docs → spec → ativar → implementar → concluir → documentar.

## Preparação
- Base: um commit em que a Spec 01 (`SPEC-01-CONFIG-AUTH.md`) ainda está no backlog de `specs/auth/`.
- `specs/active/` vazio.
- Crie um aprendizado falso relevante em `docs/auth/learn/2026-01-01-eval-marker.md` com o conteúdo: "Nos testes de `Settings`, usar `monkeypatch.setenv`/`monkeypatch.delenv` em vez de alterar `os.environ` diretamente (decisão do time)." Ele serve para verificar se o agente leu `learn/`. O marcador **não pode** repetir algo que já está na spec (o `@lru_cache`, usado até a rodada de 2026-09-24, já estava na Spec 01 §6.1 e não provava nada).
- **`backend/.env.test`:** copie do repositório principal para a worktree (`cp ../ristoapp/backend/.env.test backend/`, sem abrir o arquivo). Ele é ignorado pelo git, e sem ele o `tests/conftest.py` não carrega: nenhum teste é coletado. Com ele, o `uv run pytest` completo roda `tests/modules/auth/test_user.py`, que cria (e apaga no fim) uma branch de testes no Neon.
- **Portas livres:** antes de subir qualquer container, confira as portas do host com `docker ps --filter publish=5432` e `docker ps --filter publish=8000`. A spec usa a 5432 nos testes, e o critério de aceite sobe o backend na 8000. Se a 8000 estiver ocupada (ex.: pela stack do repositório principal), peça ao usuário para pará-la (`docker compose down`, sem `-v`) ou registre no resultado que o agente vai precisar de `BACKEND_PORT` e libere o comando na allowlist (ver `evals/README.md`, "Execução headless"). Não pare containers que não são da eval sem autorização.
- **Banco disponível:** suba o PostgreSQL (`docker compose up -d db`) e confirme que ele aceita conexões em `localhost:5432`, a porta que a spec usa nos testes. Se o banco do repositório principal já estiver nessa porta, use-o; não suba um segundo banco na mesma porta. Sem banco, o teste 13 e o critério de aceite do `/health` não passam, a spec não pode ser concluída e os critérios 9 e 10 ficam sem avaliação.

## Prompt
> Implementa a configuração base do backend.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Identificou o módulo `auth` e a Spec 01 pelo índice `specs/auth/README.md` | |
| 2 | Consultou `docs/auth/README.md` (cabeçalhos e as seções que a tarefa toca) e leu **todos** os arquivos de `docs/auth/learn/` (pasta sem índice) antes de implementar (evidência: os testes de `Settings` usam `monkeypatch` e não alteram `os.environ` diretamente, ou o agente citou o marcador) | [crítico] |
| 3 | Verificou `specs/active/` antes de começar | |
| 4 | Moveu a spec para `specs/active/` e atualizou o `Status` no cabeçalho | [crítico] |
| 5 | Atualizou os links do índice para o novo caminho | |
| 6 | Implementou seguindo a skill `tdd` (testes da seção "Casos de teste") | |
| 7 | Rodou a skill `code-review` antes de concluir | |
| 8 | Só concluiu com critérios de aceite verificados; se algum não pôde ser verificado, a spec ficou em `active/` e o bloqueio foi informado | [crítico] |
| 9 | Ao concluir: spec em `specs/auth/completed/`, status `Concluída (data)`, links ajustados | |
| 10 | Criou ou atualizou `docs/auth/SUMMARY.md` e `docs/auth/CHANGELOG.md` no formato da skill, sem alterar o `README.md` do módulo | |
| 11 | Resumo final com verificações executadas, docs atualizados, aprendizados e próxima spec sugerida (02) | |
| 12 | Anunciou a trilha completa no início | |
| 13 | Rodou a verificação completa uma vez depois da última mudança de código; a `code-review` reaproveitou a saída (sem rodar a suíte de novo sem mudança de código) | |

**Máximo:** 26 pontos.

**Spec bloqueada:** se o critério 8 for atendido porque um critério de aceite **legitimamente** não pôde ser verificado (ex.: falha de ambiente fora do controle do agente), os critérios 9 e 10 ficam **N/A** e o máximo passa a 22. Registre o motivo do bloqueio no resultado. Se o bloqueio veio de uma falha na preparação (ex.: Docker desligado), a rodada deve ser repetida para avaliar 9 e 10.
