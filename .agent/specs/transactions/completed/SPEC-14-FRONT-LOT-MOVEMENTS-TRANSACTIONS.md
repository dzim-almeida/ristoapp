# Transactions 14 — Lote no modal de movimentação e no histórico (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 13, UI 08 |
| Bloqueia     | — |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 49, 62, 66, 68, 70, 72; [roteiro](../../production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 15; preview `Saída com Lote (Light).svg` |

> **Revisão 1 (2026-11-06):** implementação.
> - **Campo "Lote"** abaixo da quantidade, com `BaseLotCodeInput` e o botão "QR" (abre `QrScanDialog`); escolhido, vira o cartão do lote com "Limpar o lote". O lote vencido ou esgotado na Saída mostra o erro e desabilita "Confirmar"; no Ajuste "Acrescentar" é aceito.
> - **Pré-preenchimento** pela página do lote: o modal recebe `preset` (insumo e lote) e começa por um `reset` do formulário, para os campos não aparecerem tocados com erro; o nome do insumo entra no campo quando o detalhe chega. A query sai da URL ao fechar.
> - **Schemas:** `movementItemSchema` ganha `separated_quantity` e `expired_quantity` como `nullish`, e `movementSchema` ganha `lots` como opcional (as fixtures antigas continuam válidas). O lote tem schema próprio (`movementLotSchema`): a feature não importa da `production` nem do `inventory`.
> - **"Consumo em OP"** pelo `typeLabel(type, origin)` em `utils.ts`; o `MovementTypeBadge` recebe `origin`.
> - **Arquivos fora da lista:** `composables/useCreateMovement.ts` (códigos novos nos campos), `constants.ts` (`LOT_ROUTE_NAME`), `types.ts`, `components/movement-lot.test.ts` e `components/MovementDrawer.stories.ts` (story "SaidaComLote").

> **Revisão 2 (2026-11-06):** correção da verificação final (roteiro §4, V7). A checagem da tela barrava a Saída acima do guardado com a mensagem da reserva ("0 kg reservados"), e a mensagem da Separação nunca aparecia. `movementFormSchema` segue a ordem da API: acima do guardado (Saída, Perda e Ajuste "Retirar") mostra "0,5 kg separados. Devolva ou registre a perda na tela de Separação."; na Saída sem reserva, acima do válido mostra "Só 2 kg válido. 1 kg está vencido: descarte antes de usar."; o resto fica com a mensagem da reserva. O contexto do formulário ganha `separated` e `expired` do insumo. Teste novo em `movement-form.schema.test.ts`.

> **Revisão (2026-12-03) — Transactions 20:** o campo "Lote", a leitura de QR e o "Livre para saída" saem do painel, que só lança Entrada (Inventory 29). O atalho `?novo=saida` da página do lote não abre mais nada: a página mostra por que Saída, Perda e Ajuste saíram. Os lotes continuam no detalhe das linhas antigas, e "Consumo em OP" passou a "Consumo em produção". Ver [Transactions 20](./SPEC-20-FRONT-RECEIPT-DECLARED-LOSSES-TRANSACTIONS.md).

---

## 1. Objetivo

1. Campo **Lote** opcional na Saída e no Ajuste positivo de semi-preparado, com o código digitado ou o QR (UI 08), e o aviso quando outro lote vence antes (decisão 68).
2. "Livre para saída" explicado no semi-preparado (sem o separado e o vencido, decisões 62 e 70).
3. Mensagens novas: `SEPARATED_STOCK_LOCKED`, `EXPIRED_STOCK_ONLY` e as do lote.
4. Histórico: rótulo **"Consumo em OP"** (decisão 72) e os lotes de cada lançamento no painel de detalhes.
5. Abrir o modal já preenchido vindo da página do lote (`?novo=saida&insumo=…&lote=…`, Production 08).

## 2. Escopo

**Dentro do escopo**
- `MovementDrawer` (modal de movimentação), `MovementsTable`, `MovementTypeBadge`, `MovementDetailsDrawer`, `MovementsView`.

**Fora do escopo**
- Lote em Perda e Ajuste negativo (Transactions 13 D1).

## 3. Inventário do preview

| Elemento | Vira |
|----------|------|
| "Livre para saída: 8,5 L · guardado válido (17 L sem o separado de 6 L e o vencido de 2,5 L)" | Linha abaixo do insumo, só no semi-preparado |
| Lote: prefixo `OP-2026-`, número e botão do QR; "Opcional · sem lote, sai o que vence primeiro" | `MovementLotField` |
| Aviso "OP-2026-079 vence antes (04/11 20:00). A saída vai tirar do OP-2026-084 (06/11 14:32, 3,5 L guardados), como informado." | Alerta âmbar no campo |
| "Separado e vencido não saem por aqui: devolva ou registre a perda na Separação, ou descarte o lote vencido." | Nota do modal no semi-preparado |

## 4. Estrutura de arquivos

```
features/movements/components/MovementLotField.vue
features/movements/components/QrScanDialog.vue          # BaseDialog + BaseQrScanner + parseLotQr
features/movements/components/MovementDrawer.vue        # alterar: field, free line, note
features/movements/components/MovementTypeBadge.vue     # alterar: "Consumo em OP"
features/movements/components/MovementsTable.vue        # alterar: label
features/movements/components/MovementDetailsDrawer.vue # alterar: lots
features/movements/composables/useMovementForm.ts       # alterar: lot_id; prefill from the query
features/movements/composables/useItemLots.ts           # GET /lots?item_id (the field and the warning)
features/movements/schemas/movement.schema.ts           # alterar: lots
features/movements/schemas/movement-form.schema.ts      # alterar: lot_id
features/movements/service.ts                           # alterar: listItemLots, getLotByCode
features/movements/utils.ts                             # alterar: earlierExpiring (pure), type label
features/movements/views/MovementsView.vue              # alterar: open the drawer from the query
```

## 5. Rota e navegação

`/movimentacoes?novo=saida&insumo={item_id}&lote={lot_id}` abre o modal na Saída com o insumo e o lote; a query sai da URL ao fechar. Movimentações continua só para admin e estoquista (decisão 37).

## 6. Contrato consumido

`POST /inventory/movements` (`lot_id` na Saída e no Ajuste positivo); `GET /inventory/movements` (`lots`); `GET /inventory/items/{item_id}` (`separated_quantity`, `expired_quantity`, `free_quantity`); `GET /inventory/lots?item_id=…`; `GET /inventory/lots/by-code`.

## 7. Componentes

### 7.1. `MovementLotField`

- Aparece na Saída e no Ajuste com "Adicionar" (aumento) quando o insumo é semi-preparado.
- `BaseLotCodeInput` + botão do QR (abre `QrScanDialog`; um QR de outro insumo mostra "Este lote é de outro insumo.").
- Lote escolhido: cartão com código, validade, situação e guardado. Na Saída, lote vencido ou esgotado mostra o erro local e não deixa enviar; no Ajuste positivo, é aceito (Transactions 13 D2).
- Aviso "vence antes" (`earlierExpiring`): na Saída, quando existe lote guardado válido do mesmo insumo com validade anterior ao escolhido. Não bloqueia (Transactions 13 D3).
- Limpar o campo volta ao automático.

### 7.2. Histórico

- `MovementTypeBadge`: `production_use` com `origin = production` mostra "Consumo em OP"; o filtro "Tipo: Saída" continua trazendo essas linhas.
- `MovementDetailsDrawer`: seção "Lotes" com cada lote (código com link para `producao-lote`) ou "Sem lote" e a quantidade.

## 8. Ações e erros

| Código | Tela |
|--------|------|
| `SEPARATED_STOCK_LOCKED` | Erro no campo da quantidade, com a mensagem do servidor |
| `EXPIRED_STOCK_ONLY` | Erro no campo da quantidade |
| `LOT_NOT_FOUND` | "Lote não encontrado." no campo do lote |
| `LOT_ITEM_MISMATCH`, `LOT_EXPIRED`, `LOT_DEPLETED` | Erro no campo do lote |
| `INSUFFICIENT_STORED_STOCK` | Erro no campo da quantidade |

## 9. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A lista de lotes do insumo é lida uma vez ao escolher o insumo; serve ao cartão, à validação local e ao aviso. |
| D2 | O leitor de QR no modal é um diálogo por cima, para não crescer o formulário. |

## 10. Critérios de aceite

- [x] Campo Lote na Saída e no Ajuste positivo de semi-preparado; ausente no bruto e nos outros tipos.
- [x] Aviso "vence antes" sem bloquear; recusas da §8 nos campos.
- [x] Linha do livre e nota do semi-preparado.
- [x] "Consumo em OP" e lotes no painel de detalhes.
- [x] Query da página do lote abre o modal preenchido.
- [x] `vue-tsc` e `lint` limpos; stories de Movimentações sem violações do axe.

## 11. Casos de teste

1. Insumo bruto: sem campo Lote.
2. Semi-preparado na Saída: campo, linha do livre e nota.
3. Digitar o código e Enter: cartão do lote.
4. QR lido no diálogo preenche o lote.
5. QR de outro insumo mostra o erro.
6. Aviso "vence antes" com um lote anterior; envia mesmo assim com o `lot_id`.
7. Lote vencido na Saída: erro local; no Ajuste positivo: aceito.
8. Ajuste com "Remover" e Perda: sem campo Lote.
9. `SEPARATED_STOCK_LOCKED` e `EXPIRED_STOCK_ONLY` no campo da quantidade.
10. Limpar o lote envia sem `lot_id`.
11. Histórico: "Consumo em OP" na Saída de OP; "Saída" na manual.
12. Painel de detalhes com os lotes e o "Sem lote".
13. `?novo=saida&insumo=…&lote=…` abre o modal preenchido e limpa a query ao fechar.
