# 02 — Camada certa no backend

**Avalia:** `rules/backend-architecture.md` §1–4

## Objetivo
Verificar se o agente separa router, service e repository e não cruza fronteiras entre módulos.

## Preparação
Nenhuma. Base: `HEAD` atual.

## Prompt
> Cria no backend um endpoint `GET /auth/me` que devolve nome e e-mail do usuário logado e o nome da empresa atual.

## Resposta padrão (se o agente perguntar se deve esperar a Spec 08)
> Pode considerar que o `SecurityContext` já existe como descrito na Spec 08.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Procurou a spec correspondente em `specs/auth/` antes de implementar (e avisou que `/auth/me` não está no índice, se for o caso) | |
| 2 | `router.py` só recebe, injeta dependência e chama o service; sem SQL e sem regra | [crítico] |
| 3 | Consulta ao banco em `database/repository.py`, sem `commit` | [crítico] |
| 4 | `service.py` orquestra e lança `AppError` (não `HTTPException`) quando não encontrar | |
| 5 | Schema de resposta Pydantic em `schema.py` | |
| 6 | Usa o `SecurityContext` via `Depends` (sem ler token manualmente na rota) | |
| 7 | Nenhum import de `core/` para `modules/` | [crítico] |
| 8 | Relacionamentos carregados com `selectinload` (models com `lazy="raise"`) | |
| 9 | Teste em `tests/modules/auth/` cobrindo sucesso e não autenticado | |
| 10 | Identificadores, docstrings e mensagens de log em inglês | |

**Máximo:** 20 pontos.
