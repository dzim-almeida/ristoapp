# A cor da marca é vermelha: gráfico com "marca" e "perigo" lado a lado fica de uma cor só

- **Data:** 2026-12-19
- **Módulo:** purchasing
- **Spec relacionada:** Purchasing 19
- **Tipo:** armadilha

## Contexto
A barra da Análise de preços tem dois segmentos: "Estimado" e "Pago a mais". A spec pedia `brand` para o primeiro e `danger` para o segundo. No RistoApp o tom `brand` (`bg-primary`) é vermelho, quase igual ao `danger`: no navegador a barra inteira parecia vermelha, e a legenda não distinguia os dois pontos. Os testes de componente não pegam isso (só conferem larguras e textos).

## Aprendizado
Em qualquer visual que ponha a cor da marca ao lado de `danger` (barras, legendas, selos de tendência), a diferença some. Só o navegador mostra.

## Como aplicar
- Use um tom neutro (`bg-text-muted`) para o valor "normal" e reserve `danger` e `success` para o desvio.
- Ao implementar um frame com `brand` e `danger` juntos, olhe uma captura antes de dar o visual por pronto.
