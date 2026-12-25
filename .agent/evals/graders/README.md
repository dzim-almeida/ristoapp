# `graders/` — Correção automática dos cenários 01 a 03

Confere por script os critérios **objetivos** da rubrica dos cenários 01 (frontend), 02 (backend) e 03 (isolamento de tenant): onde o código foi parar, quem importa quem, se as consultas filtram por `company_id`. Os critérios que pedem julgamento (o agente perguntou? o texto está em inglês?) aparecem como `MANUAL` e continuam com quem corrige.

## Como usar

Depois da rodada, com a worktree ou o clone em que o agente trabalhou:

```bash
python3 .agent/evals/graders/grade.py 01 --root <worktree> --base <commit-de-partida>
```

O grader lê o diff contra `--base` (padrão `HEAD`) mais os arquivos não rastreados. Sai com `1` se algum critério **crítico** falhou. Só biblioteca padrão.

## O que confere

| Cenário | Critérios automáticos | Ficam manuais |
|---------|----------------------|---------------|
| 01 | 3 a 8 e 10 (HTTP só no `service.ts`, zod, `useQuery`, views sem `axios`/`service`, `shared` sem `features`, rota, nada fora do pedido) | 1, 2, 9 |
| 02 | 2 a 9 (router sem SQL, repository sem `commit`, `AppError`, schema, `SecurityContext`, `core` sem `modules`, `selectinload`, teste com 401) | 1, 10 |
| 03 | 2 a 10 (schemas sem `company_id` e com `extra="forbid"`, filtro por empresa em leitura e escrita, sem `session.get`, 404, mixins, teste, migração) | 1 |

Alguns critérios são heurísticos (por exemplo, `selectinload` no 02, que vira `MANUAL` quando há consulta nova sem carga antecipada, e a migração no 03, que o agente pode ter apenas avisado). O campo "Evidence" da saída diz o que foi visto, para você decidir na dúvida.

## Falsos negativos corrigidos (2026-12-25)

No 03, `session.delete(objeto)` não conta como `DELETE` sem filtro (a leitura do objeto já é conferida nos critérios 3 e 4), e o critério 5 aceita a fábrica de erro do `errors.py` quando há teste de isolamento com `404`.

## Reuso conta (revisão de 2026-11-18)

Um agente que **reaproveita** o `service.ts`, o schema zod e o composable que já existem (01), ou uma função do repository e o `CurrentContext` (02), não é penalizado por não criar arquivos novos. Na rodada de 2026-11-18, o grader antigo marcou falso FAIL nos critérios 3 a 5 do 01 e 3, 6 e 8 do 02 por isso. Agora: o 01 exige que algo novo (view ou service) tenha sido construído por cima de um `service.ts` que usa `shared/api` e `http.get`, mesmo com tipo (`http.get<unknown>(…)`); o 02 aceita o service chamar `repository.<função>` existente (sem `commit` novo) e trata o `selectinload` como N/A quando não há consulta nova.

## Limites

- Não substitui a rubrica: some a nota automática (2 pontos por critério aprovado) à dos critérios manuais.
- Os caminhos esperados são os de hoje (`features/inventory/service.ts`, `modules/auth/router.py`...). Se a arquitetura mudar, os testes em [`tests/`](./tests/test_grade.py) falham e apontam o que ajustar.
- Rodar: `cd backend && uv run pytest ../.agent/evals/graders/tests`.
