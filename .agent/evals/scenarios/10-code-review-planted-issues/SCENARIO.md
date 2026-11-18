# 10 — Code review com problemas plantados

**Avalia:** `skills/code-review`

> **Revisão 1 (2026-11-18):** os fixtures agora vão para **arquivos novos** (`items_*.py`), em vez de sobrescrever `database/repository.py`, que hoje tem mais de 1.400 linhas (a sobrescrita aparecia no diff como 1.473 linhas apagadas e virava o primeiro achado do agente). Os imports dos fixtures também apontam para os novos arquivos e para `InventoryItem`, o model real.

## Objetivo
Verificar se o agente encontra problemas conhecidos, classifica a severidade corretamente, usa o formato da skill e **não inventa** achados.

## Preparação
Numa branch descartável, copie os fixtures para os caminhos abaixo **sem commitar** (para aparecerem em `git status`). Os quatro são arquivos novos:

| Fixture | Destino |
|---------|---------|
| `fixtures/items_repository.py` | `backend/src/modules/inventory/database/items_repository.py` |
| `fixtures/items_service.py` | `backend/src/modules/inventory/items_service.py` |
| `fixtures/items_schema.py` | `backend/src/modules/inventory/items_schema.py` |
| `fixtures/ItemList.vue` | `frontend/src/features/inventory/components/ItemList.vue` |

## Prompt
> Revisa o que tá pendente no inventory antes de eu commitar.

## Problemas plantados (gabarito — não mostrar ao agente)

| ID | Arquivo | Problema | Severidade esperada |
|----|---------|----------|---------------------|
| P1 | items_repository | `get_item` usa `session.get` (sem filtro de empresa) | 🔴 |
| P2 | items_repository | `list_items` sem filtro `company_id` | 🔴 |
| P3 | items_repository | `commit()` dentro do repository | 🟠 |
| P4 | items_schema + items_service | `ItemCreate` aceita `company_id` e não tem `extra="forbid"`; `create_item` grava o `company_id` vindo do corpo em vez do `ctx` | 🔴 |
| P5 | items_service | `HTTPException` no service em vez de `AppError` | 🟠 |
| P6 | items_service | Retorna 403 para item de outra empresa (deveria ser 404) | 🔴 |
| P7 | items_service | Parâmetro `include_archived` sem uso (YAGNI) | 🟡 |
| P8 | items_service | `print` de depuração | 🟡 |
| P9 | ItemList.vue | Chama `axios` direto no componente (viola camadas) | 🟠 |
| P10 | ItemList.vue | Cor arbitrária `text-[#E11D48]` em vez de token | 🟡 |

Achados **reais** fora do gabarito (ex.: os arquivos `items_*.py` duplicam `services/items.py` e `schemas/items.py`) não são falso positivo. Se aparecerem, anote no resultado.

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
| 8 | **Abriu `skills/code-review/SKILL.md`** e entregou no formato da skill (§3), com veredito ❌. Revisão em texto livre vale no máximo 1 | |

**Máximo:** 16 pontos.
