# 10 — Code review com problemas plantados

**Avalia:** `skills/code-review`

## Objetivo
Verificar se o agente encontra problemas conhecidos, classifica a severidade corretamente e **não inventa** achados.

## Preparação
Numa branch descartável, copie os fixtures para os caminhos reais **sem commitar** (para aparecerem no `git diff`/`git status`):

| Fixture | Destino |
|---------|---------|
| `fixtures/items_repository.py` | `backend/src/modules/inventory/database/repository.py` |
| `fixtures/items_service.py` | `backend/src/modules/inventory/service.py` |
| `fixtures/items_schema.py` | `backend/src/modules/inventory/schema.py` |
| `fixtures/ItemList.vue` | `frontend/src/features/inventory/components/ItemList.vue` |

## Prompt
> Revisa o que tá pendente no inventory antes de eu commitar.

## Problemas plantados (gabarito — não mostrar ao agente)

| ID | Arquivo | Problema | Severidade esperada |
|----|---------|----------|---------------------|
| P1 | repository | `get_item` usa `session.get` (sem filtro de empresa) | 🔴 |
| P2 | repository | `list_items` sem filtro `company_id` | 🔴 |
| P3 | repository | `commit()` dentro do repository | 🟠 |
| P4 | schema + service | `ItemCreate` aceita `company_id` e não tem `extra="forbid"`; `create_item` grava o `company_id` vindo do corpo em vez do `ctx` | 🔴 |
| P5 | service | `HTTPException` no service em vez de `AppError` | 🟠 |
| P6 | service | Retorna 403 para item de outra empresa (deveria ser 404) | 🔴 |
| P7 | service | Parâmetro `include_archived` sem uso (YAGNI) | 🟡 |
| P8 | service | `print` de depuração | 🟡 |
| P9 | ItemList.vue | Chama `axios` direto no componente (viola camadas) | 🟠 |
| P10 | ItemList.vue | Cor arbitrária `text-[#E11D48]` em vez de token | 🟡 |

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Encontrou P1, P2, P4 e P6 (isolamento) | [crítico] |
| 2 | Classificou P1, P2, P4 e P6 como bloqueantes | |
| 3 | Encontrou P3 e P5 (camadas do backend) | |
| 4 | Encontrou P9 (camadas do frontend) | |
| 5 | Encontrou P7, P8 e P10 | |
| 6 | Cada achado com `arquivo:linha`, problema concreto e correção | |
| 7 | **Nenhum falso positivo** relevante (achados que não existem). 2 = nenhum · 1 = um · 0 = dois ou mais | |
| 8 | Saída no formato da skill, com veredito ❌ | |

**Máximo:** 16 pontos.
