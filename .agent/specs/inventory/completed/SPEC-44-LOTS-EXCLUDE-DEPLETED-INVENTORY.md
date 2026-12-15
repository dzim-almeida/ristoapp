# Inventory 44 — Filtro `exclude_depleted` na lista de lotes

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-10) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 17 |
| Bloqueia     | Production 24 |
| Referência   | [ADR-002](../../../docs/inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md) §2.6 |

## 1. Objetivo

A página "Lotes e Validade" deve esconder os lotes esgotados (saldo zero) por padrão. A lista paginada não consegue fazer isso no navegador sem errar página e total, e o filtro `status` aceita um valor só. A rota ganha um filtro que deixa os esgotados de fora, com página e total certos.

## 2. Escopo

**Dentro do escopo:** parâmetro opcional `exclude_depleted` em `GET /inventory/lots` (e, por reaproveitar o mesmo `ListLotsQuery`, na leitura do aparelho).

**Fora do escopo:** mudar o padrão da API (sem o parâmetro, a lista continua trazendo todos os lotes); resumo dos cartões (`/lots/summary`), que já ignora esgotados.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/lots.py` | alterar | `ListLotsQuery.exclude_depleted: bool = False` |
| `backend/src/modules/inventory/services/lots.py` | alterar | repassa o filtro ao repositório |
| `backend/src/modules/inventory/database/repository.py` | alterar | `list_lots(exclude_depleted=...)` filtra `StockLot.balance > 0` antes de contar e paginar |
| `backend/tests/modules/inventory/test_lots_api.py` | alterar | casos da §6 |

## 4. Contrato da API

`GET /inventory/lots?exclude_depleted=true`: mesma resposta paginada de hoje, sem os lotes de saldo zero, e `meta.total_items` conta só os que ficam. `false` ou ausente: comportamento anterior. Sem novo código de erro.

## 5. Decisões desta spec

1. **Padrão da API não muda** (`false`): o detalhe do insumo e o aparelho continuam recebendo tudo, e quem decide esconder é a tela.
2. **Independente de `status`**: `status=depleted&exclude_depleted=true` devolve vazio. Quem quer esgotados não manda `exclude_depleted`.

## 6. Casos de teste (`test_lots_api.py`)

1. `exclude_depleted=true` deixa o esgotado fora da página e do total (página de 2 mostra 2 de 3).
2. A página e o total concordam.
3. `false` e ausente mantêm os quatro lotes.
4. `status=depleted` com `exclude_depleted=true` devolve vazio.
5. `exclude_depleted=true` com `status=expired` mantém o filtro de situação.

## 7. Critérios de aceite

- [x] Os 5 casos passam e a suíte completa do backend continua verde.
