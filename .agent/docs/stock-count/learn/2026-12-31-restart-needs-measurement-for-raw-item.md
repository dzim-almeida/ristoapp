# `restart` com lista vazia só vale para o semi-preparado

- **Data:** 2026-12-31
- **Módulo:** stock-count
- **Spec relacionada:** SPEC-19, SPEC-70
- **Tipo:** armadilha

## Contexto
"Medir de novo" (depois de `ITEM_MOVED_WHILE_MEASURING`) mandava `{measurements: [], restart: true}` para qualquer insumo. Os testes simulavam a API aceitando, e o defeito só apareceu com a API real.

## Aprendizado
A API responde `422 MEASUREMENT_INVALID` à lista vazia do insumo bruto ou de revenda; só o semi-preparado pode ficar sem medição. Para os demais, `restart: true` vai junto com a medição nova.

## Como aplicar
Reinício de insumo que não é semi-preparado é estado da tela até a próxima medição (`restarting` no `useMeasurementAutosave`). Ao simular um `PATCH` de medição, confira a regra do backend para lista vazia.
