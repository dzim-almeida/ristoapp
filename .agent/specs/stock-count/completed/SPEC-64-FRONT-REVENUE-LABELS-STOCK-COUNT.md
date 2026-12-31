# Stock-Count 64 — Texto do faturamento a confirmar e nome da cobertura (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31); larguras pendentes |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 63](./SPEC-63-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 62](../SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **239** e **258**. Sem frame no Figma |

> **Revisão 1 (2026-12-31), implementação.** Como a spec pede. O `test-support/fixtures/cmv.ts` ganhou o campo novo (arquivo de apoio). As larguras da §8 não foram vistas no navegador: ficam para a sessão corretiva de UX. A suíte completa fica para o fim do grupo C ([roteiro da remodelagem](../../sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).

---

## 1. Objetivo

O ciclo sem CMV % por faturamento incompleto diz qual lançamento confirmar, e a cobertura tem o mesmo nome em Vendas e na Contagem.

## 2. Escopo

Só textos e um campo do schema. Com a leitura desligada, nada aparece na tela até a Stock-Count 62.

## 3. Inventário do Figma

Não há frame.

## 4. Estrutura de arquivos

Em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/cmv.schema.ts` | alterar | `postings_incomplete_value: z.array(salesPostingSchema).default([])` |
| `utils/sales.ts` + teste | alterar | Motivo `incomplete_value`, longo e curto |
| `components/CycleSalesPanel.vue`, `CmvSummaryCards.vue` + testes | alterar | Nome da cobertura |

## 5. Contrato consumido

`sales.postings_incomplete_value` e o motivo `incomplete_value` (Stock-Count 63). Com a API antiga, a lista é vazia.

## 6. Textos

| Onde | Texto |
|------|-------|
| Motivo, um por lançamento (até 5 e "e mais {n}") | "{código} tem produtos sem valor de venda. Confirme o faturamento no lançamento." O código liga ao lançamento |
| Motivo curto, na tabela de ciclos | "Faturamento a confirmar" |
| `CycleSalesPanel`, rótulo "Com ficha" | "Faturamento com ficha ou revenda" (valor "92%", sem o "do faturamento") |
| `CmvSummaryCards`, "· 92% com ficha" | "· 92% com ficha ou revenda" |

O apoio "O restante vem de produtos sem ficha ou em Ignorar…" não muda.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O link é só o código, sem botão próprio | O botão de confirmar está no detalhe, com a lista de produtos à vista |

## 8. Larguras e acessibilidade

390, 768 e 1280 px: o rótulo maior quebra em duas linhas dentro do cartão, sem cortar (`text-2xs`, sem `truncate`). O link do código é o de hoje, com foco visível.

## 9. Critérios de aceite

- [x] `grep -rn "com ficha" frontend/src/features/stock-count` só acha o nome novo e a frase do restante.
- [x] `test`, `lint` e `vue-tsc` verdes. Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils/sales.test.ts` | Um e sete lançamentos; link com o código; texto curto |
| 02 | `utils/sales.test.ts` | Motivo sem a lista (API antiga): frase geral |
| 03 | `CycleSalesPanel.test.ts`, `CmvSummaryCards.test.ts` | Rótulo novo |
| 04 | `cmv.schema` (no teste que já o cobre) | Resposta sem o campo passa |
