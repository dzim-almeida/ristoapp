# Verificação das contagens: como montar atraso, vendas e o limite de 1.000 no banco local

- **Data:** 2026-11-26
- **Módulo:** stock-count
- **Spec relacionada:** roteiro §4 (V11, V13, V14)
- **Tipo:** padrão validado

## Contexto
Três fluxos da verificação final pedem dados que a tela não cria num dia só: uma rotina com dias perdidos (V14), vendas lançadas até uma data (V11) e mais de 1.000 insumos ativos (V13).

## Aprendizado
- **Atraso:** a rotina nasce com `starts_on` = hoje. Recuar `stock_count_routines.starts_on` no banco **local** cria as datas perdidas; use uma rotina semanal sem ocorrência hoje, porque na diária `startable_date` é hoje e "Cancelar o dia" age sobre hoje, não sobre a atrasada.
- **Vendas:** o `GET /sales/status` lê só `max(period_end)` das linhas `confirmed` de `sale_postings`. Uma linha `source = 'manual'` (sem arquivo, `total_units = covered_units = 0`) basta; o aviso aparece com `period_end` dois dias antes do início da contagem e some com a véspera.
- **1.000 insumos:** `POST /inventory/items` em 8 threads cria 1.000 em cerca de 20 s. A prévia do escopo `all` conta até 1.001 (`too_large`).

## Como aplicar
Só no `ristoapp_dev` local (nunca no Neon), registrando no relatório que os dados vieram por atalho. Conte as linhas de `stock_movements` com `psql` antes e depois da validação e do "Ajustar estoque" (V10).
