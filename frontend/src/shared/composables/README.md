# `frontend/src/shared/composables/` — Composables compartilhados

> Impressão de etiquetas pelo navegador, detecção de entrada por toque e as pontes do painel de ajuste de estoque e do diálogo de perda declarada.

## Propósito

Só entram aqui composables sem regra de nenhuma feature.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `useLabelPrint.ts` | `useLabelPrint`: monta e imprime `BaseLabel` pelo navegador (`print.css`) |
| `useTouchInput.ts` | `useTouchInput`: `true` em telas de toque; o teclado de PIN só aparece nelas |
| `useScreen.ts` | `usePhone` (até 639 px), `useTablet` (640 a 1023 px), `useCompact` (até 767 px) e `useHandheld` (celular na mão, pelo toque, Stock-Count 70): a largura da tela, lida na criação (movido do `stock-count`, UI 22) |
| `useOperators.ts` | `useOperators(open)`: os cozinheiros de um diálogo do aparelho, lidos a cada abertura e congelados enquanto ele fica aberto (Operational 10 D2) |
| `usePinErrors.ts` | `usePinErrors`, `isPinError` e `formatCountdown`: as recusas do PIN do aparelho como estados de tela (movido da `production`, Operational 10 D2) |
| `useDeviceSound.ts` | `useDeviceSound().play('ok' \| 'refused')`: os dois sons da leitura no aparelho, pelo Web Audio, sem arquivo (Operational 10 D7) |
| `useIdleCountdown.ts` | `useIdleCountdown(seconds, onExpire, { active, paused })`: "Fecha sozinho em {s} s"; a atividade reinicia e a gravação pausa (Operational 10 §12.6) |
| `useLeaveGuard.ts` | `useLeaveGuard(isDirty)`: confirmação ao sair da rota e aviso do navegador ao fechar a aba; a saída para o login passa (Stock-Count 66) |
| `useLabelReading.ts` | Ponte do diálogo "Ler etiqueta" (Inventory 32 §12.1): uma tela pede para abrir a leitura, por ids, pelo código do lote e o rótulo da porção ou numa OP (`useLabelReading`, `requestLabelReading`) e espera `closed` (com `changed`) ou `unavailable`; a feature `inventory` registra o host (`registerLabelReadingHost`) |

## Dependências

- Usa `shared/components` e `shared/assets`.
- Não importa de `features/`. O host da perda declarada é `features/movements/components/DeclaredLossHost.vue`, montados pelo `App.vue` (camada de composição).

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/composables`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): etiquetas e leitor de QR (UI-08 e UI-09)
