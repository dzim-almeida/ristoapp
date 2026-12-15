# Cartão de opção (`BaseOptionCardGroup`): no navegador, a seta não troca a opção escolhida

- **Data:** 2026-11-26
- **Módulo:** _shared
- **Spec relacionada:** Stock-Count 14 (item 7)
- **Tipo:** armadilha

## Contexto
Na verificação da modalidade em cartões (Stock-Count 14), o Playwright focou o cartão "Contagem cega" e apertou `ArrowRight`/`ArrowDown`: nada mudou (`aria-checked` igual, foco no mesmo cartão). O mesmo acontece no tipo da ficha técnica ("Prato Final" / "Sub-receita"), que é a referência do padrão.

## Aprendizado
- O teste do `BaseOptionCardGroup` (caso 18) simula o reka-ui no jsdom (move o foco à mão entre o `keydown` e o `keyup`), então ele passa mesmo com o navegador sem trocar a opção pela seta. O clique e o `Tab` (que sai do grupo, como o *roving focus* manda) funcionam.
- Não é defeito da tela que usa o componente: é do componente compartilhado (ou da interação do reka-ui com ele), igual em todas as telas.

## Como aplicar
Ao verificar no navegador uma tela com `BaseOptionCardGroup`, escolha a opção por clique e registre a seta como achado conhecido do componente, sem investigar de novo a tela. Uma correção é spec da série UI (`specs/components/`), não da feature.
