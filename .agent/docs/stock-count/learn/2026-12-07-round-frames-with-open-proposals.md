# Rodada de design com propostas abertas: implementar só o que foi escolhido

- **Data:** 2026-12-07
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 32
- **Tipo:** armadilha

## Contexto

A Stock-Count 32 pedia a rodada 5 inteira. Os frames do CMV por ciclo (G03a e G03b) são duas propostas sem escolha registrada, e o relatório (G01i-1) veio em outro bloco. Os textos da spec citavam também três telas (pote irregular, sem medição no fechamento e "Contar os que faltaram") que não têm frame na rodada.

## Aprendizado

- Bloco sem escolha registrada: parar e registrar como pendência, sem implementar uma das propostas.
- Texto da spec sem frame: não inventar tela. Se o backend já tem o contrato, a gaveta mostra um aviso explícito e a validação continua bloqueada até a tela existir.
- Frame que contradiz a decisão do acordo (por exemplo "perda por validade" depois da D4): seguir a decisão e registrar a divergência na spec.
- Campo que o backend exige e o frame não mostra (motivo da "Entrada na sobra"): não inventar texto; pedir o campo ao usuário e registrar.

## Como aplicar

Antes de editar, liste numa tabela cada bloco do pedido, o frame de cada um e a situação ("escolhido", "proposta", "sem frame"). Só implemente o que está como escolhido.
