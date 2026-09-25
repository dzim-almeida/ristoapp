# A paleta do Tailwind 4 não é a do Figma: tokens usam o hex exato

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** UI-01 (components)
- **Tipo:** decisão

## Contexto
O Figma usa a paleta do Tailwind 3 (`#DC2626`, `#64748B`...). O projeto usa Tailwind 4, que redefiniu as cores em OKLCH: `red-600` virou `#E7000B`, e o botão ficou visivelmente mais saturado.

## Aprendizado
`var(--color-red-600)` e classes como `bg-red-600` **não** reproduzem o Figma. Os tons de slate mudam de 1 a 4 unidades; o vermelho e o esmeralda mudam bastante.

## Como aplicar
- Cor nova sempre como token `--rs-*` em `style.css`, com o hex extraído do SVG do Figma (`grep -oE 'fill="#[0-9A-Fa-f]{6}"'`), exposta no `@theme inline`.
- Não usar a paleta crua do Tailwind nos componentes, nem para "aproximar" uma cor do Figma.
