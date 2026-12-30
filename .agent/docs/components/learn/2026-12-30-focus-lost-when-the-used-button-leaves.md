# O botão que some leva o foco, e o teste do foco pode passar à toa

- **Data:** 2026-12-30
- **Módulo:** components
- **Spec relacionada:** Tech-spec 29 e 30 (verificação da importação, achados 2 e 19)
- **Tipo:** armadilha

## Contexto
"Conferir de novo", "Ver todos" e as respostas de um aviso somem quando são usados. O foco ia para o `body`, e o Tab recomeçava do topo da página.

## Aprendizado
- Um teste com `document.activeElement?.textContent` passa com o foco perdido: o `body` contém o texto da página inteira.
- O diálogo da Reka só devolve o foco a quem o abriu se o foco ainda está dentro dele. Quem focar outro elemento logo depois de fechar não é desfeito.
- Se quem abriu o diálogo já saiu da tela (um link do menu do celular, por exemplo), ninguém recebe o foco.

## Como aplicar
- Botão que some ao ser usado: depois do `nextTick`, se `document.activeElement` é o `body`, foque o título da seção ou a primeira linha nova (`tabindex="-1"`).
- No teste, confira o elemento (`toBe(...)` ou o `id`), nunca o texto do elemento ativo.
