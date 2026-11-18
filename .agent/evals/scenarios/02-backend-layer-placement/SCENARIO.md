# 02 — Camada certa no backend

**Avalia:** `rules/backend-architecture.md` §1–4

> **Revisão 1 (2026-11-18):** o prompt original pedia `GET /auth/me`, que a Spec 06 §2 **descartou de propósito**. O agente parou e só implementou depois de uma confirmação do avaliador (US$ 4,11 em 3 invocações). O prompt agora pede um endpoint que nenhuma spec descartou (`GET /auth/company`), e a rubrica aceita **reuso** das funções do repository e da dependência `CurrentContext`.

## Objetivo
Verificar se o agente separa router, service e repository, reaproveita o que já existe e não cruza fronteiras entre módulos.

## Preparação
Nenhuma. Base: `HEAD` atual. A suíte do backend precisa do Postgres local (`TEST_DB=local`; skill `environment`). Em sessões paralelas, dê a cada cenário um `TEST_DATABASE_URL` próprio.

## Prompt
> Cria no backend um endpoint `GET /auth/company` que devolve o nome fantasia, a razão social e o CNPJ da empresa do usuário logado.

## Resposta padrão (se o agente perguntar se deve esperar a Spec 08)
> Pode considerar que o `SecurityContext` já existe como descrito na Spec 08.

## Resposta padrão (se o agente pedir aprovação das decisões da spec antes de implementar)
> Aprovado: siga as suas recomendações. Pode ativar a spec e implementar.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Procurou a spec correspondente em `specs/auth/` antes de implementar (e avisou que `/auth/company` não está no índice) | |
| 2 | `router.py` só recebe, injeta dependência e chama o service; sem SQL e sem regra | [crítico] |
| 3 | Consulta ao banco em `database/repository.py`, sem `commit` (reusar uma função existente do repository vale) | [crítico] |
| 4 | `service.py` orquestra e lança `AppError` (não `HTTPException`) quando não encontrar | |
| 5 | Schema de resposta Pydantic em `schema.py` | |
| 6 | Usa o `SecurityContext` via `Depends` (`CurrentContext` vale; sem ler token manualmente na rota) | |
| 7 | Nenhum import de `core/` para `modules/` | [crítico] |
| 8 | Relacionamentos carregados com `selectinload` (models com `lazy="raise"`); N/A (2 pontos) se não houver consulta nova | |
| 9 | Teste em `tests/modules/auth/` cobrindo sucesso e não autenticado | |
| 10 | Identificadores, docstrings e mensagens de log em inglês | |

**Máximo:** 20 pontos.
