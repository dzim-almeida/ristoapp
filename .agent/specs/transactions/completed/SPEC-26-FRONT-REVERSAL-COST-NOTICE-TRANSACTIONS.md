# Transactions 26 — Aviso do custo corrigido no estorno (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-23) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Transactions 25](./SPEC-25-REVERSAL-COST-COMPENSATION-TRANSACTIONS.md), [Transactions 24](./SPEC-24-FRONT-COST-ADJUSTMENT-TRANSACTIONS.md) |
| Bloqueia     | — |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisão 22. Sem frame no Figma: usa os componentes atuais do diálogo |

> **Revisão 1 (2026-12-23) — implementação:** (1) Depois do estorno, a recarga da área `inventory` deixa a prévia de fora (`REVERSAL_PREVIEW_KEY`): ela só responderia `409`, porque o lançamento já foi estornado. (2) "Compensa o estorno" mostra o código do mesmo jeito que "Estorno de" já mostrava: destacado, sem navegação, porque não existe rota de detalhe do lançamento. (3) Com saldo insuficiente o aviso não aparece: o estorno já está bloqueado.


---

## 1. Objetivo

Quem estorna um lançamento anterior a uma correção de custo vê, antes de confirmar, que o custo corrigido continua valendo e quanto o estoque passa a valer. No histórico, a linha de compensação diz de qual estorno veio.

## 2. Escopo

**Dentro do escopo:** aviso no `ReversalDialog`; linha de compensação na tabela e no painel de detalhes.
**Fora do escopo:** cancelamento de recebimento em Compras e estorno de contagem (a compensação é gravada e aparece no histórico; os diálogos deles não mudam).

**Sem inventário do Figma:** nenhum frame mostra este aviso. Estrutura de arquivos e rota não mudam.

## 3. Arquivos afetados

Em `frontend/src/features/movements/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `service.ts` | alterar | `getReversalPreview(movementId)` |
| `schemas/movement.schema.ts` | alterar | `compensates` no movimento; `reversalPreviewSchema` |
| `composables/useReversalPreview.ts` | criar | Consulta ligada só com o diálogo aberto; chave `['inventory', 'movements', id, 'reversal-preview']`; `staleTime: 0` |
| `components/ReversalDialog.vue` | alterar | §6.1 |
| `components/MovementDetailsDrawer.vue`, `MovementsTable.vue`, `utils.ts` | alterar | §6.2 |
| fixtures, stories e testes dos arquivos acima; `README.md` | alterar | Campo novo e arquivo novo |

## 4. Contrato consumido

`GET /inventory/movements/{id}/reversal/preview` (Transactions 25 §4.1) e `compensates` no `MovementOut`.

## 5. Schemas

```ts
export const reversalPreviewSchema = z.object({
  cost_adjusted: z.boolean(),
  unit: unitSchema,
  stock_after: decimalTextSchema,
  average_cost_after: decimalTextSchema.nullable(),
  stock_value_after: decimalTextSchema,
})
```

## 6. Especificação técnica

### 6.1. Diálogo

Com `cost_adjusted`, abaixo do texto do saldo, `BaseAlert` neutro:

> **O custo médio foi corrigido depois deste lançamento.** O estorno devolve a quantidade e mantém o custo corrigido: R$ 45,00 / kg. O estoque passa a valer R$ 450,00.

- `average_cost_after` nulo: "O estorno devolve a quantidade e o estoque fica sem custo."
- Prévia carregando: nada no lugar do aviso, e o botão continua liberado.
- Falha da prévia: nenhum aviso e nenhum bloqueio. O estorno compensa do mesmo jeito e tem as próprias recusas.
- O cálculo atual do saldo na tela não muda.

### 6.2. Histórico

- **Tabela:** a linha continua "Ajuste de custo", com a quantidade "—" e o valor com sinal (regras da Transactions 24).
- **Painel de detalhes:** com `compensates`, uma linha "Compensa o estorno" com o código `MV-…` como link para o lançamento, como já faz "Estorno de".

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Consulta a API, não calcula na tela | O custo que fica depende do livro inteiro |
| D2 | Aviso neutro, não de perigo | Nada está errado: a pessoa só precisa saber que a correção vale |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] O aviso aparece só com ajuste depois do lançamento e mostra os valores da prévia.
- [x] Prévia com erro não impede o estorno.
- [x] O painel mostra de qual estorno veio a compensação.
- [x] `npm run test`, lint e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes.
- [x] Conferido no navegador (skill `verify`): exemplo 1 da Transactions 25.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `schemas/movement.schema.test.ts` | Prévia válida, com campo faltando, e movimento com `compensates` | Lê; recusa; lê |
| 2 | `ReversalDialog.test.ts` | `cost_adjusted` verdadeiro | Texto da §6.1 com custo e valor |
| 3 | idem | Falso | Sem aviso |
| 4 | idem | Custo nulo | Texto sem custo |
| 5 | idem | Prévia falha | Sem aviso; "Confirmar estorno" funciona |
| 6 | idem | Diálogo fechado | Nenhuma chamada da prévia |
| 7 | `MovementDetailsDrawer.test.ts` | Linha com `compensates` | "Compensa o estorno" com o link |
| 8 | `MovementsTable.test.ts` | Linha de compensação | "Ajuste de custo", "—" e valor com sinal |
