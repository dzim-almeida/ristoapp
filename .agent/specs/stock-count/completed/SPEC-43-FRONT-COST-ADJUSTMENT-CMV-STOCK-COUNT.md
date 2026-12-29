# Stock-Count 43 — "Ajuste de custo" no cartão e na tabela do CMV (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-22) |
| Camada       | Frontend (Vue) |
| Dependências | [Stock-Count 42](./SPEC-42-COST-ADJUSTMENT-CMV-STOCK-COUNT.md) |
| Bloqueia     | — |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisão 3; sem frame no Figma: segue o cartão "CMV do ciclo" (Stock-Count 34) e a tabela do ciclo (Stock-Count 32) |

> **Revisão 1 (2026-12-22) — implementação:** (1) O arco tracejado das compras no anel do estoque passa a começar em `(stock_value − entries_value) / stock_value`: é a mesma posição de antes sem ajuste e continua sendo a última parte do estoque do ciclo com ajuste. (2) Os blocos da conta passam a receber o texto já formatado, para o ajuste usar `signedMoney`; a legenda ganha `signed` em `RingLegendLine`. (3) No celular, com ajuste, a grade do cartão fica com 2 colunas (4 a partir de `sm`), para os quatro valores caberem em 390 px. (4) Fixtures novos: `ADJUSTED_CYCLE` e `ADJUSTED_CYCLE_DETAIL` (`test-support/fixtures/cmv.ts`); os fixtures existentes ganharam `cost_adjustments_value: '0.00'`. (5) Navegador: verificado ao fim da série.

> **Revisão 2 (2026-12-22) — decisão do usuário:** o valor do ajuste aparece **sem sinal** ("R$ 510,00") na conta, na legenda do anel e na tabela do ciclo. Na conta, o operador antes do bloco diz se ele soma ou subtrai: "−" quando o ajuste baixou o valor do estoque, "+" quando subiu. `signedMoney` deu lugar a `absoluteMoney` e `lowersStock` (`utils/cmv.ts`). Substitui o valor com sinal da §6. Testes do cartão, da tabela e dos utilitários verdes, `vue-tsc` e lint limpos; o Vitest inteiro não rodou antes do commit, por pedido do usuário.

---

## 1. Objetivo

Mostrar a parcela "Ajuste de custo" que a Stock-Count 42 devolve, para a conta do cartão fechar na tela: **saldo inicial + compras + ajuste de custo − saldo final = CMV total**. Sem ajuste no ciclo, as telas ficam como hoje.

## 2. Escopo

**Dentro do escopo**
- `cost_adjustments_value` nos schemas do ciclo e do insumo do ciclo.
- Bloco "Ajuste de custo" na conta do cartão "CMV do ciclo" (relatório da contagem e detalhe do ciclo) e linha na legenda do anel do estoque.
- Coluna "Ajuste de custo" na tabela de insumos do ciclo (e no cartão do celular).

**Fora do escopo**
- Backend (Stock-Count 42).

## 3. Arquivos afetados

Em `frontend/src/features/stock-count/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/cmv.schema.ts` | alterar | `cost_adjustments_value` em `cycleSchema` e `cycleItemSchema` |
| `utils/cmv.ts` | alterar | `hasCostAdjustment`; linha na legenda do `stockRing`; `signedMoney` |
| `components/CycleCmvCard.vue` | alterar | Bloco da conta e título do anel |
| `components/CycleItemsTable.vue` | alterar | Coluna e campo do cartão do celular |
| fixtures e `*.test.ts` dos três | alterar | Casos da §10 |

## 4. Contrato da API

`CycleOut.cost_adjustments_value` e `CycleItemOut.cost_adjustments_value` (texto, com sinal), e `stock_value` já com o ajuste (Stock-Count 42 §4).

## 5. Schemas

```ts
/** cost_adjustment lines of the cycle (Inventory 60), signed: out of the CMV (Stock-Count 42). */
cost_adjustments_value: decimalTextSchema,
```

## 6. Especificação técnica

- **Com ajuste** = `cost_adjustments_value` diferente de zero (no ciclo; na tabela, no ciclo ou em algum insumo).
- **Conta do cartão:** com ajuste, entre "Compras" e "Saldo final" entra "Ajuste de custo", com o valor com sinal (`−R$ 510,00`). Operadores: inicial `+` compras `+` ajuste `−` final `=` CMV. Sem ajuste, a conta de hoje.
- **Anel do estoque:** título "Estoque do ciclo · inicial + compras + ajuste" com ajuste; a legenda ganha "Ajuste de custo" (tom `muted`) depois de "Estoque inicial". O total do anel é o `stock_value` da API.
- **Tabela:** coluna "Ajuste de custo" entre "Entradas" e "Saldo final", só com ajuste; no celular, o mesmo campo no cartão (grade de 4).
- Valor com sinal: `−R$ 510,00` / `+R$ 55,00`; zero, `R$ 0,00`.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Bloco e coluna só com ajuste | A maioria dos ciclos não terá ajuste: a tela de hoje não muda |
| D2 | Fora da composição do CMV | O ajuste não é CMV (acordo, decisão 3) |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Com ajuste, a conta do cartão fecha na tela com os valores da API.
- [x] Sem ajuste, cartão e tabela iguais aos de hoje.
- [x] Vitest, `vue-tsc -p tsconfig.app.json` e lint verdes.
- [ ] Verificado no navegador com a pilha local.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `cmv.schema.test.ts` | Ciclo com e sem `cost_adjustments_value` | Exige o campo |
| 2 | `cmv.test.ts` (utils) | `stockRing` com ajuste; sem ajuste | Linha "Ajuste de custo" / ausente |
| 3 | `CycleCmvCard.test.ts` | Ciclo com ajuste | Bloco "Ajuste de custo" com `−R$ 510,00` e o título do anel |
| 4 | idem | Ciclo sem ajuste | Quatro blocos, como hoje |
| 5 | `CycleItemsTable.test.ts` | Com ajuste num insumo | Coluna e valores; sem ajuste, sem coluna |
