# `frontend/src/shared/composables/` — Composables compartilhados

> Impressão de etiquetas pelo navegador e detecção de entrada por toque.

## Propósito

Só entram aqui composables sem regra de nenhuma feature.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `useLabelPrint.ts` | `useLabelPrint`: monta e imprime `BaseLabel` pelo navegador (`print.css`) |
| `useTouchInput.ts` | `useTouchInput`: `true` em telas de toque; o teclado de PIN só aparece nelas |

## Dependências

- Usa `shared/components` e `shared/assets`.
- Não importa de `features/`.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/composables`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): etiquetas e leitor de QR (UI-08 e UI-09)
