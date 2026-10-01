# Reka RadioGroup: setas não andam no jsdom e o keyup sintético cancela a seleção

- **Data:** 2026-10-01
- **Módulo:** components
- **Spec relacionada:** UI-04 (`BaseOptionCardGroup`, casos 18 e 22)
- **Tipo:** armadilha

## Contexto
Os testes de setas do grupo de cartões não mudavam o foco nem a seleção, nem com a Reka pura.

## Aprendizado
- No jsdom, o `RovingFocusItem` não move o foco com as setas (no navegador, move).
- O rádio só é marcado num `setTimeout(0)` depois do foco, e só se a seta ainda estiver pressionada (`keydown` sem `keyup`). A tecla do navegador do app (CDP) solta rápido demais: o foco anda e a seleção não. Com uma pessoa, a seleção acompanha o foco.

## Como aplicar
- Nos testes: dispare `keydown` de seta no `document`, foque o próximo item, espere um `setTimeout(0)` e só então o `keyup`.
- No navegador do app: confira por `dispatchEvent` de `keydown`, espere 100 ms e depois dispare o `keyup`. Não conclua que está quebrado pela tecla da automação.
