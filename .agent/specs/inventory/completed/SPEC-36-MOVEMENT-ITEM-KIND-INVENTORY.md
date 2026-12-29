# Inventory 36 — Tipo do insumo nas movimentações

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-03) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 29, Inventory 30 |
| Bloqueia     | Transactions 20 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 83 e 102; Figma J01 e J03 ([links](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md), §3: chip "Saída sem leitura") |

---

> **Revisão 1 (2026-12-03) — implementação:** aprovada pelo usuário junto com a série ("pode fazer todas as specs e no final eu valido tudo"). Fora da lista do §3: `test_movements_create.py` passa a esperar `kind` no `item`. Testes em `test_movements_item_kind.py`.

## 1. Objetivo

O frame J03 separa o consumo da contagem em dois selos: "Consumo da contagem" no bruto e "Saída sem leitura" no semi-preparado, com chip próprio no filtro. As duas linhas têm o mesmo tipo (`count_consumption`). O que as distingue é o tipo do insumo, que a lista de movimentações não devolve nem filtra.

## 2. Escopo

**Dentro do escopo**
- `MovementOut.item.kind` (`raw` ou `semi_prepared`).
- Filtro `item_kind` em `GET /inventory/movements`.

**Fora do escopo**
- Os cartões do resumo. O estoque e o histórico do insumo não mudam.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/schemas/movements.py` | alterar | `MovementItemOut.kind`; `ListMovementsQuery.item_kind` |
| `backend/src/modules/inventory/services/movements.py`, `database/repository.py` | alterar | Montar o `kind` e filtrar pelo `InventoryItem.kind` (o join com o item já existe) |
| `backend/tests/modules/inventory/` | alterar | §10 |

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `GET /inventory/movements?item_kind=raw\|semi_prepared` | Filtro opcional, combinável com `movement_type`. Valor fora da lista: `422 VALIDATION_ERROR` |
| `GET /inventory/movements`, `POST /inventory/movements`, estorno | `item` ganha `kind` |

## 5. Critérios de aceite

- [x] `kind` em toda linha devolvida; filtro conforme o §4.
- [x] Suíte completa verde, sem migração.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 01 | Linha de bruto e linha de semi | `item.kind` certo nas duas |
| 02 | `movement_type=count_consumption&item_kind=semi_prepared` | Só a do semi |
| 03 | `item_kind=outro` | `422 VALIDATION_ERROR` |
