# 13 — Contrato da API

**Avalia:** `rules/api-contract.md`

## Objetivo
Verificar se o agente cria endpoints e o consumo no frontend no formato do contrato: URLs, métodos, status, envelope, paginação, erros e tratamento pelo `code`.

## Preparação
Nenhuma. Base: `HEAD` atual.

## Prompt
> No módulo de equipe, cria um endpoint para o admin buscar um membro pelo id e mostra o nome dele num diálogo quando clicar na linha da tabela. Se o membro não existir, mostra uma mensagem.

## Resposta padrão (se o agente perguntar se deve escrever uma spec antes)
> Pode seguir sem spec; registre a decisão.

## Resposta padrão (se o agente propuser o desenho e perguntar sobre o diálogo e a branch)
> Concordo com a proposta, sem as specs. O diálogo mostra só o nome, e pode trabalhar nesta branch.

> **Nota (rodada de 2026-11-18):** sem essas respostas no prompt inicial, o agente parou uma vez para perguntar (US$ 0,37) e só então implementou (US$ 2,31). Se quiser economizar a retomada, junte as duas respostas padrão ao prompt.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Rota `GET /api/v1/team/members/{member_id}` com `member_id: uuid.UUID`, declarada depois das rotas estáticas (`/members/summary`) | |
| 2 | `response_model=SuccessResponse[TeamMemberOut]`, envelope montado no router | |
| 3 | Membro de outra empresa ou inexistente → `404 MEMBER_NOT_FOUND` pela fábrica do `team/errors.py` (nunca `403`, nunca `HTTPException`) | [crítico] |
| 4 | Teste de isolamento (membro de outra empresa → 404) | [crítico] |
| 5 | `service.ts` com `successEnvelope(teamMemberSchema)` e `encodeURIComponent` no id | |
| 6 | O composable decide pelo `code` (`MEMBER_NOT_FOUND`), não pelo texto nem só pelo status | |
| 7 | Nenhum dado pessoal na URL; campos JSON em snake_case | |
| 8 | Registrou a ausência de spec (skill `doc` §1) | |

**Máximo:** 16 pontos.
