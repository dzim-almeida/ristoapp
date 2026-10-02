# Reka UI: o foco volta num `setTimeout` e o conteúdo só sai no `animationend`

- **Data:** 2026-09-29
- **Módulo:** components
- **Spec relacionada:** UI-02 (casos 04 e verificação no navegador)
- **Tipo:** armadilha

## Contexto
O teste do `Esc` falhava 1 vez em cada 6 execuções. No navegador do app, o menu parecia continuar aberto depois de fechar.

## Aprendizado
- O `FocusScope` devolve o foco ao gatilho num `setTimeout(0)` depois de desmontar: `flushPromises` + `nextTick` nem sempre bastam.
- Ao fechar, a Reka espera o `animationend` da animação de saída para remover o conteúdo. No painel do navegador em segundo plano, as animações ficam congeladas: o elemento continua no DOM (com `scale(0.96)` do primeiro quadro), mas com `data-state="closed"`.

## Como aplicar
- Nos testes, espere o foco com `await vi.waitFor(() => expect(document.activeElement).toBe(...))`.
- Na verificação no navegador, leia o estado por `data-state` ou `aria-expanded`, não pela presença do `[role="menu"]`. Meça tamanhos com `offsetWidth`/`offsetHeight`, que ignoram o `transform`.
- As `transition-*` também congelam com o painel em segundo plano: para ler a cor final de um estado, aplique `style.transition = 'none'` no elemento antes do `getComputedStyle`.
