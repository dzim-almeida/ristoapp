# Painel do navegador oculto: a aba fica com largura 0, cai no layout de celular e congela as animações

- **Data:** 2026-10-13
- **Módulo:** _shared
- **Spec relacionada:** verificação final da série `transactions`
- **Tipo:** ambiente

## Contexto
Na skill `verify`, com o painel do navegador do app oculto (`tabs_context` diz "hidden"), o `read_page` voltou vazio ("Viewport: 0x0"), o menu lateral sumiu (layout de celular, menu dentro da gaveta fechada) e o `BaseDrawer` ficou fora da tela (animação de entrada congelada).

## Aprendizado
- Oculto, o painel deixa `innerWidth` = 0: o app renderiza como celular e os cliques por coordenada não acham os elementos.
- As animações da Reka congelam no primeiro quadro (já registrado em `components/learn`), então painéis e diálogos ficam fora do lugar.

## Como aplicar
- `resize_window` com 1280×800 na aba e recarregar a página: o layout volta ao de desktop. Volte com `preset: "desktop"` no fim.
- Injetar na aba um `<style>` com `animation:none!important;transition:none!important` (só no navegador, nunca no código).
- Sem refs do `read_page`, dirija a tela por eventos do DOM (`javascript_tool`): valor pelo setter nativo + `input`, `click()` nos botões, `router.push` para navegar. Leia os resultados por `innerText`/`data-part`.
