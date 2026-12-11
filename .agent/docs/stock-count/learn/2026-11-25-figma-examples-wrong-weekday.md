# Exemplos de data das specs e do Figma de contagens: 24/11/2026 é terça, não segunda

- **Data:** 2026-11-25
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 07 (vale para as 08 a 12)
- **Tipo:** armadilha

## Contexto
Os frames e as tabelas das specs de frontend mostram "Seg 24/11", "Ter 25/11", "Ter 18/11" e "Seg 17/11". Os testes escritos a partir desses textos falhariam com o `formatDay`, que lê o calendário real.

## Aprendizado
No calendário de 2026, 24/11 é terça (17/11 terça, 18/11 quarta, 25/11 quarta). Os exemplos do desenho usam outro calendário; o dia da semana da tela vem sempre de `formatDay` (fuso de São Paulo).

## Como aplicar
Nos testes das telas de contagem, use as fixtures (`TODAY = 2026-11-24`, terça, e `NOW`) e espere o dia da semana real; registre a diferença na revisão da spec em vez de "corrigir" o texto do teste para o do frame.
