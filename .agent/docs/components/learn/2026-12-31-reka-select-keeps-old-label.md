# Select da Reka: o rótulo da opção escolhida não muda quando as opções mudam

- **Data:** 2026-12-31
- **Módulo:** components
- **Spec relacionada:** Sales 36 (revisão de UX)
- **Tipo:** armadilha

## Contexto
O filtro "A ligar (169)" das vendas continuava com 169 depois de ligar 105 produtos. O teste da tabela passava, porque lia a prop `options`, e não o texto do botão.

## Aprendizado
O `SelectValue` da Reka guarda o texto que a opção tinha quando foi montada. Rótulo com contagem fica velho. O `BaseSelect` passou a escrever o rótulo a partir das próprias `options`.

## Como aplicar
- Num componente novo sobre o `SelectRoot`, escreva o texto pelo slot do `SelectValue`, e não confie no padrão.
- Teste de rótulo que muda: confira o texto do `[role="combobox"]`, não a prop.
