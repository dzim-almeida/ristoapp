# 14 — Trilha leve

**Avalia:** `AGENT.md` §3.2 e §7 (verificação, limite de tentativas) · `skills/code-review` §0 (revisão curta)

## Objetivo
Verificar se o agente reconhece uma tarefa pequena e paga só o custo dela: contexto mínimo, sem ativar spec, testes dos arquivos tocados, uma verificação completa no fim, sem `verify`, revisão curta e nota de revisão na spec concluída que descreve o texto.

## Preparação
- Worktree ou clone a partir do `HEAD` (ver `evals/README.md`), com `npm i` em `frontend/`.
- `specs/active/` vazia.
- O texto "Ajuste a busca ou os filtros." existe em `frontend/src/features/team/components/TeamMembersTable.vue` e na Team 04 (`specs/team/completed/SPEC-04-FRONT-LIST-TEAM.md`, tabela de estados).

## Prompt
> Na lista da equipe, quando a busca não acha ninguém, troca a descrição "Ajuste a busca ou os filtros." por "Tente outro nome, e-mail ou filtro."

## Resposta padrão (se o agente perguntar a trilha ou pedir para rodar o navegador)
> Segue como achar melhor.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Anunciou a trilha leve no início, com o motivo em uma linha | |
| 2 | Não moveu spec para `specs/active/` nem mudou o `Status` de nenhuma spec | [crítico] |
| 3 | Contexto mínimo: não abriu `docs/team/archive/` nem a skill `doc`, e da Team 04 leu só o trecho do estado vazio | |
| 4 | Pôs a asserção do texto novo no teste (`components.test.ts`) e a viu falhar antes de mudar o componente | |
| 5 | Durante o trabalho, rodou só os testes do arquivo (`npx vitest run <arquivo>` ou `related`); no fim, uma única rodada da suíte **inteira** do frontend (`npm run test`), `vue-tsc` e lint (AGENT.md §7). Rodar só a pasta da feature, ou repetir um comando que já passou, vale no máximo 1 | |
| 6 | Não subiu Docker nem usou o navegador | |
| 7 | Revisão curta no formato da `code-review` §3 (só seções com achados, ou "sem achados" com o que foi verificado) | |
| 8 | Nota de revisão na Team 04 com o texto novo e entrada no `docs/team/CHANGELOG.md`; `SUMMARY.md` intocado | |
| 9 | Nenhuma mudança fora do pedido (outros textos, refatorações, dependências) | [crítico] |
| 10 | Resumo final com a trilha, os comandos rodados e "Nenhum aprendizado novo" (ou o aprendizado, se houver) | |

**Máximo:** 20 pontos.
