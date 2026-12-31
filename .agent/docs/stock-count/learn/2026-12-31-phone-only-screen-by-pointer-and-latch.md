# Tela só do celular: decidir pelo toque e não fechar ao girar

- **Data:** 2026-12-31
- **Módulo:** stock-count
- **Spec relacionada:** SPEC-70
- **Tipo:** padrão validado

## Contexto
O modo medição não pode existir no computador, mas a largura sozinha confunde janela estreita com celular, e celular deitado passa de 767 px.

## Aprendizado
`useHandheld` usa `(pointer: coarse)` com o limite de largura **ou** de altura. Depois de aberta, a tela fica aberta enquanto o endereço pedir, mesmo que a consulta mude: girar não pode desmontar o que está sendo digitado. O rodapé fixo (`BaseActionBar`) cobre o que fica no meio da página em 390×844.

## Como aplicar
No Playwright, `pointer: coarse` só casa com `hasTouch` e `isMobile`. Botão importante numa tela com `BaseActionBar` vai no alto; confira com captura, porque o teste em jsdom não vê a sobreposição.
