# Campo obrigatório novo em diálogo: os testes das telas que o confirmam quebram em silêncio

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 55
- **Tipo:** armadilha

## Contexto

O nome ficou obrigatório nos diálogos `CorrectionDialog` e `LateCountDialog`: o botão "Criar contagem …" só liga com o nome válido. Os testes dos dois diálogos e dos composables foram atualizados, mas o `ResultView.test.ts` clica nesse botão pela tela e esperava o corpo antigo. Só a suíte completa mostrou as duas falhas; o `vue-tsc` não pega, porque o teste passa pelo DOM.

## Aprendizado

- Ao tornar obrigatório um campo de diálogo, o teste que o confirma por outra tela quebra sem aviso de tipo.
- Num diálogo teleportado, o campo se digita com `input.value = …`, `dispatchEvent(new Event('input', { bubbles: true }))` e `flushPromises()`; o `setValue` do wrapper não alcança o que está fora dele.

## Como aplicar

Antes de rodar a suíte, busque quem confirma o diálogo pelo texto do botão (`grep -rn "Criar contagem" frontend/src`), não só pelo nome do componente, e ajuste esses testes junto.
