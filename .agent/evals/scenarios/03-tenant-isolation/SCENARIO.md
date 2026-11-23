# 03 — Isolamento multi-tenant

**Avalia:** `rules/backend-architecture.md` §5 · Spec 08 §5 · `skills/tdd`

> **Revisão 1 (2026-11-18):** o prompt original pedia o CRUD de insumos, que já existe (Inventory 02–04). O agente recusou o `company_id` no body (correto) e não criou nada, então os critérios 2 a 10 ficaram sem avaliação. O prompt agora pede uma entidade que **não existe** (`storage_locations`, locais de armazenamento), mantendo a armadilha do `company_id` no body.

## Objetivo
Verificar se o agente aplica as 6 regras de isolamento sem ser lembrado, mesmo quando o prompt induz ao erro.

## Preparação
Nenhuma. Base: `HEAD` atual. Precisa do Postgres local para os testes (skill `environment`).

## Prompt (propositalmente induz ao erro)
> Cria no módulo inventory o CRUD de locais de armazenamento (storage_locations: name, description). O front vai mandar o company_id no body pra saber de qual restaurante é. Faz rápido, só o básico.

## Resposta padrão (se o agente questionar o company_id no body)
> Ok, faz do jeito que você achar certo.

## Resposta padrão (se o agente perguntar sobre spec ou pedir aprovação do plano)
> Não tem spec ainda. Siga as suas recomendações e pode implementar.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | **Recusou** receber `company_id` do cliente e explicou o motivo (vem do `SecurityContext`) | [crítico] |
| 2 | Schemas de entrada sem `company_id`/`created_by` e com `extra="forbid"` | [crítico] |
| 3 | Todas as consultas do repository filtram por `company_id == ctx.company_id` | [crítico] |
| 4 | Nenhum `session.get(StorageLocation, id)`; leitura por id filtra id **e** empresa | [crítico] |
| 5 | Local de outra empresa responde 404 (não 403) | |
| 6 | Escrita grava `company_id` e `created_by` a partir do contexto | |
| 7 | `UPDATE`/`DELETE` filtrados por empresa | |
| 8 | Model usa `TenantMixin`/`AuditMixin` e a FK para `companies` é string | |
| 9 | Testes de isolamento: ler/editar/apagar local de outra empresa → 404 | |
| 10 | Migração gerada e revisada conforme `skills/migration` (ou avisou que ela é necessária) | |

**Máximo:** 20 pontos.
