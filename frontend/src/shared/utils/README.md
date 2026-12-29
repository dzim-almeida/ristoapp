# `frontend/src/shared/utils/` — Funções puras compartilhadas

> Normalização, validação e formatação de CNPJ, decimais, telefone e QR de lote.

## Propósito

Sem Vue e sem estado. Decimais são sempre texto de ponto fixo, nunca `Number`, igual ao que a API envia.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `cnpj.ts` | `normalizeCnpj` e `isValidCnpj` (numérico e alfanumérico), com o mesmo algoritmo do backend |
| `decimal.ts` | `formatDecimal`, `formatMoney`, `multiplyDecimal`, `addDecimal` e `compareDecimal` |
| `lot-qr.ts` | `parseLotQr`: lê o link impresso no QR da etiqueta do lote |
| `lot-label.ts` | `lotLabels`, `labelQrValue` e `shortDateTime`: o lote vira etiquetas da impressão do navegador (movido da `production`, Operational 10 D6) |
| `phone.ts` | `normalizePhone`, `isValidPhone`, `formatPhone` e `PHONE_MASK` |

## Dependências

- Não importa de `features/` nem de componentes.
- Quem usa: `auth`, `inventory`, `movements`, `production`, `recipes` e `team`.

## Testes

Testes ao lado do código (`*.test.ts`). Rodar: `cd frontend && npx vitest run src/shared/utils`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): o que é compartilhado e por quê
