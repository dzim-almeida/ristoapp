# Production 26 — Ordens pendentes na troca de unidade do insumo (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Inventory 62](../../inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) |
| Bloqueia     | [Inventory 63](../../inventory/completed/SPEC-63-UNIT-CHANGE-ROUTES-INVENTORY.md) |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 33 e 38 |

> **Revisão 1 (2026-12-23) — implementação:** sem desvio. O handler é registrado direto de `services/item_replacement.py`, como a §3 previa, e não pelo `public.py`.

---

## 1. Objetivo

Ordem de produção pendente passa a pedir o insumo novo, na quantidade convertida, e conclui ou cancela normalmente depois da troca.

## 2. Escopo

**Dentro do escopo:** linhas das ordens `pending`; trava de vínculos ao abrir, concluir e cancelar.
**Fora do escopo:** ordens concluídas e canceladas (ficam com o antigo, na unidade em que foram feitas).

## 3. Arquivos afetados

Em `backend/src/modules/production/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `services/item_replacement.py` | criar | O `ReplacementHandler` do módulo |
| `services/opening.py`, `services/closing.py` | alterar | `hold_item_references` como primeira instrução de `open_orders`, `complete_order` e `cancel_order` |
| `database/repository.py` | alterar | `pending_items_of` |
| `README.md`; `backend/src/main.py` | alterar | Índice; registro (o `production` já é importado direto no `main.py`) |
| `backend/tests/modules/production/test_item_replacement_production.py` | criar | §10 |

## 4. Contrato da API

Nenhuma rota e nenhum código novo.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

- **`plan`:** `moved["production_orders"]` = ordens pendentes com o insumo; `fingerprint` com id da ordem e `required_base`, em ordem.
- **`apply`:** trava as ordens (`FOR UPDATE`, em ordem de id), troca `item_id` e grava `required_base = conversion.quantity(required_base)`; se der zero, o menor passo da unidade (`CHECK required_positive`). `position` não muda.
- A correção feita pela pessoa na ficha **não** vai para as ordens já abertas: a ordem copia a ficha ao abrir (decisão 12 da produção) e continua proporcional a essa cópia.
- As rotas do dispositivo da cozinha chamam os mesmos casos de uso: a trava vale para elas sem mudança.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Converter a quantidade copiada, não reler a ficha | A cópia é o que a cozinha separou |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Ordem aberta antes da troca é concluída depois dela com o mesmo custo estimado, salvo o arredondamento.
- [x] Cancelar com perda depois da troca baixa do insumo novo.
- [x] `TEST_DB=local uv run pytest tests/modules/production` verde.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | Ordem pendente com 2 kg em 10 kg = 50 un | 10 un |
| 2 | Concluir depois da troca | Custo estimado pelo custo do novo, igual ao de antes |
| 3 | Cancelar com perda depois da troca | Perda no livro do novo; nenhum lançamento no antigo |
| 4 | Ordens concluída e cancelada | Iguais, em kg |
| 5 | Quantidade que arredonda a zero | Menor passo |
| 6 | Ordem de outra empresa | Não muda |
| 7 | Abrir, concluir e cancelar | Trava compartilhada antes de tudo, também pela rota do dispositivo |
