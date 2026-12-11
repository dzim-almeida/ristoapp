# A invalidação de uma ação relê consultas que a própria ação acabou de tornar inválidas

- **Data:** 2026-11-26
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 11 (Revisão 3)
- **Tipo:** armadilha

## Contexto
Na verificação ponta a ponta (V7), pedir recontagem na conferência gerava três `409 RESULT_NOT_AVAILABLE` no console. Os testes de componente passavam: o serviço mockado nunca recusava o `/result`.

## Aprendizado
`useExecutionAction` invalida `['stock-count']` no `onSettled`, **antes** de a tela navegar. As consultas do resultado só ficam ligadas com a execução em `awaiting_validation`, mas o cache da execução ainda tem a situação antiga nesse instante: o TanStack Query relê tudo o que está ativo, e o servidor já recusa porque a contagem voltou a `in_progress` (ou foi cancelada).

## Como aplicar
- Ação que tira a tela do estado de que as consultas dependem (recontar, cancelar): desligue essas consultas **antes** de chamar a ação, com um sinal próprio (`reading` no `ReviewView`), e religue se ela falhar. Não use o mesmo sinal do template, ou a tela troca pelo esqueleto e o diálogo com o erro some.
- No teste, troque o `getExecution` mockado para a situação nova antes do clique e confira que as leituras do resultado não aumentam.
