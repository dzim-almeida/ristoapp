# Quem age no cartão não é quem age na contagem: faixas, botões e etiquetas liam o responsável errado

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 56
- **Tipo:** armadilha

## Contexto

Antes da remodelagem, "pode medir", "pode ler etiquetas" e "pode enviar" eram todos `execution.responsible.id === usuário`. Com os cartões, medir, enviar e ler etiquetas passam ao responsável do **cartão**; a contagem guarda só quem a inicia. A regra antiga estava espalhada: a faixa de status, a tela de progresso, a tela de medição, o menu da linha, os botões `ExecutionActions` e a leitura de etiquetas.

## Aprendizado

- Trocar a regra num lugar deixa os outros dizendo o contrário (a faixa "Você não é o responsável…" aparecia para quem tinha cartão).
- O `vue-tsc` não acusa: o valor continua sendo um booleano `isResponsible`. Só a busca por `isResponsible` e `responsible.id` mostra todos os pontos.
- A fixture `executionInProgress` agora dá aos cartões o responsável da contagem (decisão D2 da Stock-Count 52); teste que precisa de cartão alheio sobrescreve `responsible` por cartão.

## Como aplicar

Ao mudar quem pode agir, rode `grep -rn "isResponsible\|responsible\.id" frontend/src/features/stock-count` antes e depois, e revise cada ocorrência (faixas, rodapés, menus, leitura de etiquetas). Concentre a regra em `utils/cards.ts` (`isCardResponsible`, `canSubmitCard`, `canAssignCard`) em vez de repeti-la nas telas.
