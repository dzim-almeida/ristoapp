# Diálogo montado no `App.vue` fica fora do `TooltipProvider`: abre só o fundo escuro

- **Data:** 2026-12-04
- **Módulo:** _shared
- **Spec relacionada:** Inventory 32, Production 21 (verificação no navegador)
- **Tipo:** armadilha

## Contexto
As pontes de `shared/composables` (`useLabelReading`, `useDeclaredLoss`, `useStockAdjustment`) abrem um diálogo cujo host fica no `App.vue`, ao lado do `RouterView`. O `TooltipProvider` do reka-ui está no `MainLayout`, dentro do `RouterView`.

## Aprendizado
O botão de fechar do `BaseDialog` é um `BaseIconButton`, que tem dica (`TooltipRoot`). Fora do provider, o setup quebra com "Injection `TooltipProviderContext` not found": o fundo escuro aparece e o conteúdo do diálogo não. Os testes não pegavam: os de cada tela montam o diálogo dentro de um `BaseTooltipProvider`, e o `App.test.ts` só conferia que o host registrava a ponte, sem abrir o diálogo. Os três diálogos ("Ler etiqueta", "Declarar perda" e o painel de movimentação) ficaram quebrados no app até a verificação no navegador.

## Como aplicar
Todo host montado fora do `MainLayout` vai dentro de um `BaseTooltipProvider` próprio (hoje, o bloco dos hosts no `App.vue`). Ao criar uma ponte nova, o teste do `App` abre o diálogo de verdade e confere o conteúdo, não só `is...Available()`.
