# Production — Histórico de alterações

## 2026-10-29 — Production 03 Lista, cards e detalhe das ordens
**Módulos afetados:** production (backend)
### Adicionado
- `GET /orders` (todos os papéis): busca sem acento pelo nome copiado da ficha ou pelo código (`OP-2026-084`, `2026-084`, `084`), filtro de status, pendentes primeiro e depois as mais recentes; previsto, rendido, Δ%, selo `low_yield` (abaixo de −20%), `cancel_kind` e autor.
- `GET /orders/summary`: pendentes agora, concluídas e canceladas no período (`day_from`/`day_to` com fuso).
- `GET /orders/{order_id}`: cópia da ficha, insumo de saída, insumos com saldo físico e status enquanto pendente, valores lançados por insumo, custo real e teórico por unidade de controle e custo da perda; R$ nulos para o cozinheiro.

## 2026-10-29 — Production 02 Concluir, cancelar e registrar perda
**Módulos afetados:** production (backend)
### Adicionado
- `POST /orders/{order_id}/completion` (todos os papéis): trava a OP, lança Saídas e a Entrada de produção pelo contrato do estoque, grava rendimento real, Δ% contra o planejado, custo real (Σ das baixas ÷ rendido), custo teórico dos insumos da ficha do momento (escalado ao planejado) e os valores lançados por insumo; `409 INSUFFICIENT_STOCK` com a lista quando falta saldo físico.
- `POST /orders/{order_id}/cancellation` com `kind` `unused` (só libera a reserva) ou `loss` (Perdas com "Perda culposa · <categoria>: <justificativa>", `loss_cost`); justificativa de 10 a 400 caracteres.
- `ORDER_NOT_FOUND` (outra empresa ou inexistente) e `ORDER_NOT_PENDING` (OP fechada, inclusive em corrida).
### Decisões
- Valores por insumo gravados antes das colunas de fechamento, por causa do `CHECK` por status (Revisão 1 da spec).

## 2026-10-29 — Production 01 Módulo `production` e abertura de ordens
**Módulos afetados:** production (backend), inventory (`format_quantity` no `public.py`)
### Adicionado
- Módulo `src/modules/production/` registrado no `main.py` (rotas em `/api/v1/production`, `Cache-Control: no-store`) e no `alembic/env.py`.
- Tabelas `production_orders` (colunas das três situações, com `CHECK` por status), `production_order_items` e `production_order_counters` (migração `219e3dc25ff4`).
- `POST /orders/preview`: quantidades por OP e consolidado por insumo, saldo livre, status (disponível ≥ 100%, parcial ≥ 50%, em falta) e `can_open`; nunca recusa por falta.
- `POST /orders` (todos os papéis): uma OP por sub-receita, códigos `OP-AAAA-NNN` seguidos na ordem enviada, cópia da ficha e das quantidades (arredondamento da decisão 38) e reserva dos insumos, tudo ou nada; `409 INSUFFICIENT_FREE_STOCK` com um detalhe por insumo em falta.
- Erros da seleção na linha (`lines.{i}.recipe_id`): `DUPLICATE_RECIPE`, `RECIPE_NOT_FOUND`, `RECIPE_NOT_SUB_RECIPE`, `RECIPE_INACTIVE`.
### Decisões
- Contador e reserva num savepoint: a abertura recusada devolve o número (Revisão 1 da spec).
