# Vencer um lote no banco local para a verificação: mover a fabricação junto

- **Data:** 2026-11-06
- **Módulo:** production
- **Spec relacionada:** roteiro da parte 3, §4 (V8 e V10)
- **Tipo:** padrão validado

## Contexto
A verificação final precisa de um lote vencido (V8) e de um que vence em 24 h (V10), mas o prazo mínimo das fichas é de horas ou dias. Mudar só o `expires_at` para o passado falha no `CHECK ck_stock_lots_expiry_after_production`.

## Aprendizado
No banco **local** (nunca no Neon), mova as duas datas na mesma instrução, com `WHERE` pelo id do lote:

```sql
UPDATE stock_lots SET produced_at = now() - interval '5 days', expires_at = now() - interval '1 hour' WHERE id = '<lot_id>';
UPDATE stock_lots SET expires_at = now() + interval '10 hours' WHERE id = '<lot_id>';  -- "Vencem em 24 h"
```

A situação do lote (`valid`, `expiring`, `expired`) é calculada na leitura: a tela mostra o novo estado ao recarregar, sem outra mudança.

## Como aplicar
Use isso só na skill `verify`, com `docker compose exec -T db psql ...`, e diga no relatório quais lotes tiveram as datas mexidas.
