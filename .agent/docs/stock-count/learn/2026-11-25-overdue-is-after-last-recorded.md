# Só é atrasada a data perdida depois da última execução gravada

- **Data:** 2026-11-25
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 03 (D1) e 04 (casos 32 e 44)
- **Tipo:** armadilha

## Contexto
Testes de "iniciar a atrasada" e de "cancelar o dia" gravavam primeiro a execução de hoje e depois tentavam ontem: recebiam `422 OCCURRENCE_INVALID_DATE`, e parecia bug do serviço.

## Aprendizado
Pela D1, a atrasada é a data perdida mais recente **depois** da última execução gravada (de qualquer situação, o dia cancelado incluído). Gravar ou cancelar hoje faz ontem deixar de ser atrasada: ontem vira "não realizada" e não se inicia nem se cancela mais.

## Como aplicar
Nos testes e nas telas, trate a atrasada antes de gravar o dia de hoje. Para cancelar vários dias, cancele a atrasada primeiro. A agenda (`GET /schedule`) e `startable_date` já refletem a regra.
