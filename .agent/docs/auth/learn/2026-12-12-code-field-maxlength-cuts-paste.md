# `maxlength` corta o código colado antes do filtro de dígitos

- **Data:** 2026-12-12
- **Módulo:** auth
- **Spec relacionada:** Auth 21
- **Tipo:** armadilha

## Contexto
O campo do código de recuperação tem `maxlength="6"` e um filtro que tira tudo que não é dígito. "Colar 482 913" parecia coberto, mas no navegador o valor ficava `48291`.

## Aprendizado
O navegador corta o texto colado em `maxlength` antes do `input` chegar ao filtro: "482 913" (7 caracteres) perde o último dígito. `fill()` do Playwright e o `setValue` do test-utils não reproduzem isso; `keyboard.insertText` sim.

## Como aplicar
Em campo de código com filtro de caracteres e `maxlength`, trate o `paste` à parte (`preventDefault` e o texto inteiro pelo filtro, como em `PasswordResetCodeForm`). Teste com o evento `paste` e `clipboardData`, e confira no navegador.
