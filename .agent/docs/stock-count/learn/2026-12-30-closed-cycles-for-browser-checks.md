# Ciclos com datas para o navegador: datar por compra e mover o corte antes de validar

- **Data:** 2026-12-30
- **Módulo:** stock-count
- **Spec relacionada:** SPEC-61, SPEC-62
- **Tipo:** armadilha

## Contexto
Verificação no navegador das vendas no CMV: os ciclos precisam de dias entre os fechamentos, e fechamentos de hoje dão `empty_window`.

## Aprendizado
`stock_movements` só aceita inserção, então não dá para antedatar um lançamento por `UPDATE`. A Entrada aceita `received_at`; a baixa da contagem leva a data do corte **no momento de validar**. Os scripts `seed_count_and_label.py` e `seed_cmv_cycles.py` criam contagens e 8 ciclos fechados pela API (corrigidos na Sales 43), mas todos com as datas de hoje.

## Como aplicar
Criar os insumos com estoque inicial zero e comprar com `received_at` no passado. Em cada fechamento: medir, enviar e finalizar; mover `cut_at`, `started_at`, `submitted_at` e o `marked_at` das rodadas no banco **local**; só então validar. Medir menos que o saldo gera o consumo do ciclo.
