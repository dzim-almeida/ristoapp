# Production 23 — OP com check "etiqueta lida", perda pelo lote, descarte com justificativa e estorno da leitura (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-07): frontend e testes; verificação no navegador não feita (ver §15) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 22, Inventory 38, Inventory 39, Operational 12 |
| Bloqueia     | Transactions 21, Operational 13 |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 151, 152, 156 a 163 (Revisão 7); [ADR-003](../../../docs/stock-count/adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §2.4 a §2.6; frames C01 a C11 e D01 a D11 em [`LINKS-CONTAGEM-E-ETIQUETA.md`](../../../docs/stock-count/figma/LINKS-CONTAGEM-E-ETIQUETA.md); Production 19 e 21 (concluídas) |

## 1. Objetivo

Telas da produção e dos lotes, no app e no aparelho (o modo aparelho é o da Production 19):

1. **Concluir a OP** mostra o check "Li as etiquetas dos semi-preparados usados" quando a ficha tem semi (157). A leitura dentro da OP, a lista "Confira as etiquetas lidas" e o alerta de validade saem.
2. **Cancelar com perda** avisa o que o livro não tinha (158), só com os nomes.
3. **Lotes e Validade:** "Registrar perda" na linha do lote (162) e "Descartar vencido" com justificativa e confirmação (163); no aparelho, os dois com PIN no fim.
4. **Detalhe do lote (admin):** "Estornar leitura" com senha e motivo (152), no lugar de "Devolver" (D06).
5. **Cozinheiro no app só consulta** (159): sem "Nova produção", "Concluir", "Cancelar", "Registrar perda" e "Descartar".

## 2. Escopo

**Dentro do escopo**
- Detalhe da OP, conclusão e cancelamento (app e aparelho).
- Lista e detalhe de lotes (app e aparelho): perda pelo lote, descarte, estorno da leitura.
- Ações escondidas para o cozinheiro no app; rota `producao/nova` só para admin e estoquista no app.

**Fora do escopo**
- Tela "Insumos" do aparelho e o menu: Operational 13.
- Leitura de etiqueta fora da OP: Inventory 41 (app) e Operational 13 (aparelho).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/route.ts` | alterar | Papéis de §6 (o comentário "every role opens, completes and cancels" muda) |
| `frontend/src/features/production/components/CompleteOrderForm.vue`, `CompleteOrderDialog.vue`, `CompletionSummary.vue` | alterar | Check (§10.1) |
| `frontend/src/features/production/components/OrderLabelUses.vue`, `OrderLabelCheck.vue`, `AdminReturnDialog.vue`, `ExpiryReviewBanner.vue`, `ExpiryReviewDrawer.vue` | remover | Leitura na OP, conferência das leituras, devolução pelo admin e alerta de validade |
| `frontend/src/features/production/composables/useOrderLabelUses.ts`, `useLabelReturn.ts`, `useExpiryAlerts.ts`, `schemas/expiry-alert.schema.ts` | remover | Idem |
| `frontend/src/features/production/components/CancelOrderForm.vue`, `CancelOrderDialog.vue`, `OrderCancellationInfo.vue` | alterar | Sem a checagem de leituras; aviso de `loss_short` (§10.2) |
| `frontend/src/features/production/components/OrderActionsMenu.vue`, `views/OrderDetailView.vue`, `views/ProductionView.vue` | alterar | Sem "Ler etiqueta"; ações escondidas para o cozinheiro no app; sem o banner de validade; sai o "Declarar perda" do aparelho em Produções (hoje pela ponte `useDeclaredLoss`, linhas 8 e 96 a 98): a perda pelo insumo passa à tela Insumos (159, P7A; Operational 13) |
| `frontend/src/features/production/components/LotActionsMenu.vue`, `LotsTable.vue` | alterar | "Registrar perda" e "Descartar vencido" (§10.3) |
| `frontend/src/features/production/components/LotLossDialog.vue` | criar | §10.3 |
| `frontend/src/features/production/components/LotDiscardDialog.vue`, `LotDiscardReview.vue`, `composables/useDiscardLot.ts` | alterar | Justificativa e confirmação (§10.4) |
| `frontend/src/features/production/components/ReverseReadingDialog.vue` | criar | §10.5 |
| `frontend/src/features/production/views/LotDetailView.vue`, `components/LotLabelsTable.vue`, `composables/useLotLabelUses.ts` | alterar | "Estornar leitura" (admin) no lugar de "Devolver" |
| `frontend/src/features/production/schemas/closing-form.schema.ts` | alterar | `labels_read` |
| `frontend/src/features/production/service.ts`, `device/service.ts`, `types.ts` | alterar | Corpos e respostas das Production 22, Inventory 38 e 39 e Operational 12 |
| `frontend/src/features/production/README.md` | alterar | Tabela de arquivos |
| Testes (`closing-dialogs.test.ts`, `order-detail.test.ts`, `completion.test.ts`, `production-device.test.ts`, `LotDetailView.test.ts`, `LotsView.test.ts`) | alterar | §16 |

## 4. Inventário do Figma

Os frames aprovados das rodadas C e D foram conferidos em 2026-12-07 (skill `design`, screenshot pelo Figma MCP). Eles são de antes da série ADR-003: o que o desenho tem a mais ou a menos está abaixo, e a spec venceu no comportamento e no texto (hierarquia da skill `design` §0).

| Frame (`node-id`) | O que o desenho tem | O que a spec pede | Implementado |
|-------------------|---------------------|-------------------|--------------|
| C02 · OP pendente, app (`1511:2114`) | Botão "Ler etiquetas", card "Etiquetas lidas nesta OP" com "Ações", coluna "Etiquetas lidas" | Sem leitura na OP (§1.1, §10.1) | Sem nada disso |
| C04 · Concluir, dados, aparelho (`1511:2508`) | Sem o check; a barra ainda tem a etapa "Etiquetas lidas" (1 de 3) | Check com semi (157); sem a etapa (§10.1) | Check no app e no aparelho; a barra do aparelho tem 2 etapas |
| C04 · "Limitada pelo … lido nesta OP" | A validade limitada pela leitura da OP | Sem `label_uses` no contrato (§7) | Não mostrado: a validade é a da ficha |
| C07 · Cancelar, insumos não usados (`1511:2750`) | Banner "Devolva antes as 2 etiquetas" e botões "Devolver" | Sem checagem de leituras (§3, §10.2) | Sem o banner |
| C08 · Cancelar, houve perda (`1511:2836`) | Caixa do bruto e "As 2 etiquetas já lidas contam como perda" | Aviso depois de cancelar, só com nomes (§10.2) | Caixa do bruto mantida; a frase das etiquetas sai (sem `label_uses`); o aviso do `loss_short` aparece no detalhe da OP cancelada |
| C10 · OP concluída, aparelho (`1511:3213`) | Card "Etiquetas lidas nesta OP", banner "Origem corrigida" com texto | Sem leitura na OP (§1.1) | Card sai; o selo "Origem corrigida" fica, sem o texto (o texto vinha de `label_uses`) |
| D01 · Lotes, aparelho (`1513:2259`) | Menu sem "Registrar perda" no lote válido; vencido com "Descartar lote" | "Registrar perda" em lote não vencido e "Descartar vencido" no vencido (§10.3, §10.4) | Os dois, com PIN no aparelho; o nome segue a spec |
| D02 · Lotes, app (`1513:2583`) | Linhas só com o menu fechado | "Registrar perda" e "Descartar vencido" na linha (§10.3, §10.4) | Os dois no menu da linha |
| D05 · Detalhe do lote, admin (`1513:3421`) | "Devolver" com cadeado na etiqueta usada; "Descartar lote" no cabeçalho | "Estornar leitura" (§10.5) e "Descartar vencido" | Estornar leitura no lugar de Devolver; "Descartar vencido" no cabeçalho |
| D06c-3 · Estorno da leitura pelo admin (`1830:7608`, escolhido) | Título "Estorno da leitura pelo admin", campo "Justificativa", senha, quatro consequências (ciclo, data de hoje, valor recalculado) | Motivo e senha; "A etiqueta volta ao estoque e a baixa é desfeita." (§10.5) | Título, campo e senha do frame; a frase da spec; **as quatro consequências não**: dependem do ciclo da contagem, que o contrato da OP não traz |
| D10 · Menus das tabelas (`1513:4168`) | A01 (aparelho) com "Ler etiquetas"; C01 com "Devolver"; lote do aparelho com "Descartar lote" | Sem "Ler etiqueta" nas telas da OP e do lote (§3) | Na Produções do aparelho, "Ler etiqueta" fica (é o atalho da cozinha); sem "Devolver" |
| D11n · Estados, estorno (`1825:7341`, proposta) | Texto "Leitura da Porção 3 … estornada", "Só o administrador estorna a leitura", "Lote vencido. Só o descarte é permitido." | Selo "Estornada" (§10.5) | Selo "Estornada" na etiqueta; os demais textos de estado não foram feitos (proposta, sem aprovação) |

Frames não conferidos nesta sessão: C01, C03, C05, C06, C09, C11, D03, D04, D07 a D09 e D11 original (substituído pelo D11n). O diálogo novo de perda pelo lote **não tem frame aprovado**: `LotLossDialog` segue o texto desta spec (proposto), no app e no aparelho.

## 5. Estrutura de arquivos

```
frontend/src/features/production/
├── route.ts                                        alterar: papéis
├── components/CompleteOrderForm.vue, CompleteOrderDialog.vue, CompletionSummary.vue   alterar
├── components/CancelOrderForm.vue, CancelOrderDialog.vue, OrderCancellationInfo.vue   alterar
├── components/OrderActionsMenu.vue, LotActionsMenu.vue, LotsTable.vue                 alterar
├── components/LotDiscardDialog.vue, LotDiscardReview.vue, LotLabelsTable.vue           alterar
├── components/LotLossDialog.vue                    criar
├── components/ReverseReadingDialog.vue             criar
├── components/OrderLabelUses.vue, OrderLabelCheck.vue, AdminReturnDialog.vue,
│   ExpiryReviewBanner.vue, ExpiryReviewDrawer.vue  remover
├── composables/useOrderLabelUses.ts, useLabelReturn.ts, useExpiryAlerts.ts            remover
├── composables/useDiscardLot.ts, useLotLabelUses.ts                                   alterar
├── schemas/closing-form.schema.ts                  alterar; schemas/expiry-alert.schema.ts remover
├── views/OrderDetailView.vue, ProductionView.vue, LotDetailView.vue                   alterar
└── service.ts, device/service.ts, types.ts         alterar
```

## 6. Rota e navegação

- App: `producao/nova` com `roles: ['admin', 'stockist']`; o cozinheiro entra em `producao`, `producao/:orderId` e `producao/lotes` só para consultar.
- Aparelho: rotas de hoje.

## 7. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `POST /production/orders/{id}/completion` (app) e `/operational/production/orders/{id}/completion` (aparelho) | `labels_read` |
| `POST .../cancellation` | Resposta com `loss_short` |
| `GET /production/orders/{id}` | `labels_read_confirmed`, `loss_short`; sem `label_uses` |
| `POST /inventory/lots/{id}/losses` (app) e `/operational/inventory/lots/{id}/losses` (aparelho, com PIN) | Perda pelo lote |
| `POST /inventory/lots/{id}/discard` e o do aparelho | Com `justification` |
| `POST /inventory/label-uses/{id}/reversal` | Estorno da leitura (admin) |

## 8. Schemas

`completionFormSchema` com `labels_read: boolean` (obrigatório `true` quando a ficha tem semi). `lotLossFormSchema`: `cause` (cinco causas da 105), `justification` (10 a 500), `portion_numbers` (ao menos uma no lote porcionado). `discardFormSchema`: `justification`. `reverseReadingSchema`: `password`, `reason` (10 a 500).

## 9. Dados

- `productionService.complete(id, body)` com `labels_read`; `productionService.cancel(id, body)` devolve `loss_short`. Depois de concluir ou cancelar, invalida as chaves da OP, da lista e do resumo, como hoje.
- `productionService.registerLotLoss(lotId, body)` (`POST /inventory/lots/{id}/losses`) e `deviceProductionService.registerLotLoss(lotId, body)` (rota do aparelho, com `operator_id` e `pin`); depois de gravar, invalida lotes, detalhe do lote e etiquetas do lote.
- `discard` (app e aparelho) com `justification`.
- `productionService.reverseReading(useId, body)` (`POST /inventory/label-uses/{id}/reversal`); depois de gravar, invalida as leituras e as etiquetas do lote.
- Saem as consultas de leituras da OP e dos alertas de validade, e as chaves delas.

## 10. Componentes

### 10.1. Concluir a OP

Ficha com semi: check "Li as etiquetas dos semi-preparados usados nesta produção." O botão "Concluir" fica desabilitado sem ele. Ficha sem semi: sem o check. Sai a etapa "Confira as etiquetas lidas" (127).

### 10.2. Cancelar com perda

Depois de cancelar, com `loss_short`: "A perda foi registrada até o estoque que havia. Não havia estoque registrado de: {nomes}. A diferença aparece na próxima contagem."

### 10.3. Registrar perda pelo lote

Na linha do lote (não vencido): "Registrar perda". Diálogo: no lote porcionado, lista das etiquetas em estoque para marcar; no lote inteiro, "O pote inteiro sai do estoque." Depois causa, justificativa e a confirmação "Confirmar perda". No aparelho, o PIN é a última etapa (`OperatorStep`).

### 10.4. Descartar vencido

Na linha do lote vencido: "Descartar vencido". Diálogo com a justificativa e a confirmação "O lote inteiro sai do estoque como perda por validade." No aparelho, PIN no fim.

### 10.5. Estornar leitura (admin, app)

No detalhe do lote, cada leitura com `can_reverse` tem "Estornar leitura". Diálogo com motivo e senha: "A etiqueta volta ao estoque e a baixa é desfeita." Leitura estornada mostra o selo "Estornada".

## 11. Ações e erros

| Código | Mensagem na tela |
|--------|------------------|
| `LABELS_READ_REQUIRED` | No check: a mensagem do servidor |
| `LOT_EXPIRED_USE_DISCARD` | A do servidor, com o botão "Descartar vencido" |
| `LOT_LOSS_PORTIONS_INVALID` | "Alguma etiqueta escolhida não está mais em estoque. Atualize a lista." (proposto) |
| `LABEL_REVERSAL_NOT_ALLOWED`, `LABEL_USE_ALREADY_REVERSED` | As do servidor, no diálogo |
| `INVALID_PASSWORD` | No campo de senha |
| Erros de PIN (aparelho) | Os do `OperatorStep` (UI 11 e 12), como hoje |

## 12. Especificação técnica

- **Check da conclusão:** `hasSemi` vem dos itens da OP com `kind === 'semi_prepared'`; sem semi, o campo não vai no formulário nem no corpo.
- **Cozinheiro no app:** com o papel `cook` fora do aparelho, a tela não monta "Nova produção", "Concluir", "Cancelar", "Registrar perda" nem "Descartar".
- **Aparelho:** perda pelo lote e descarte usam o `DeviceActionDialog` com o `OperatorStep` no fim (PIN), como os diálogos da Production 19.
- **Perda pelo lote:** a lista de etiquetas vem das etiquetas do lote em estoque (guardadas ou sem impressão confirmada); no lote inteiro não há lista.

## 13. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Perda pelo lote só em lote não vencido; o vencido tem "Descartar vencido" | Inventory 39 D4 e 163 |
| D2 | O aviso de `loss_short` só com nomes | 122 e Production 22 D3 |
| D3 | "Ler etiqueta" sai das telas da OP e da Produções do app; fica na Produções do aparelho (A01) | §3 pede sair das telas; o A01 aprovado mantém a leitura da cozinha no aparelho |
| D4 | Sem `label_uses` no contrato: a leitura não limita a validade na conclusão nem aparece na OP | §7 e Production 22 (a leitura não é mais dado da OP) |
| D5 | O cozinheiro do app não abre "Nova produção" (`roles` na rota), nem "Concluir", "Cancelar", "Registrar perda" e "Descartar vencido" | §1.5, §6 e decisão 159 |
| D6 | "Descartar vencido" é o nome da spec; os frames D01, D05 e D10 dizem "Descartar lote" | §10.4 e o texto proposto |
| D7 | Arquivos de apoio: `schemas/lot-action-form.schema.ts` (formulários da perda, do descarte e do estorno, §8), `composables/useLotLoss.ts` (perda pelo lote, como `useDiscardLot`) e `useReverseReading` em `useLotLabelUses.ts` | §8 e §9; registrados na Revisão 1 |

## 14. Ajustes em outras specs

- **Production 21** (concluída): nota de revisão "sem leitura na OP, check 'etiqueta lida', aviso do que faltou no cancelamento, perda pelo lote, descarte com justificativa e estorno da leitura no lugar da devolução (Production 23; decisões 151, 152, 156 a 163)".
- **Production 19** (concluída): nota de revisão "diálogos do aparelho para perda pelo lote e descarte com justificativa (Production 23)".

## 15. Critérios de aceite

- [x] Concluir pede o check só com semi na ficha; não há leitura dentro da OP (testes 01 a 03 e 05).
- [x] Cancelar com perda mostra o que faltou, só com nomes (teste 04).
- [x] Perda pelo lote e descarte com justificativa e confirmação, no app (admin e estoquista) e no aparelho (PIN) (testes 06 a 09).
- [x] O admin estorna uma leitura no detalhe do lote; "Devolver" não existe (testes 10 e 11).
- [x] O cozinheiro no app não vê nenhuma ação de gravação (testes 05 e 12).
- [x] `npm run test`, `npm run lint` e `npx vue-tsc --noEmit -p tsconfig.app.json` verdes (2026-12-07).
- [ ] **Não verificado no navegador:** a skill `verify` fica para o fim da série (Production 23 e Transactions 21). Nenhum dos critérios acima foi visto na tela nesta sessão.

## 16. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `closing-dialogs.test.ts` | Ficha com semi, sem o check | "Concluir" desabilitado |
| 02 | `closing-dialogs.test.ts` | Com o check | Corpo com `labels_read: true` |
| 03 | `closing-dialogs.test.ts` | Ficha sem semi | Sem o check; corpo sem exigir |
| 04 | `closing-dialogs.test.ts` | Cancelar com perda com `loss_short` | Aviso com os nomes, sem quantidades |
| 05 | `order-detail.test.ts` | Detalhe da OP | Sem "Ler etiqueta" e sem a lista de leituras |
| 06 | `LotsView.test.ts` | Lote porcionado: perda de duas etiquetas | Corpo com `portion_numbers`, causa e justificativa |
| 07 | `LotsView.test.ts` | Lote inteiro: perda | Corpo sem `portion_numbers` |
| 08 | `LotsView.test.ts` | Lote vencido | Só "Descartar vencido"; corpo com `justification` |
| 09 | `production-device.test.ts` | Perda pelo lote no aparelho | PIN na última etapa; rota do aparelho |
| 10 | `LotDetailView.test.ts` | Admin estorna uma leitura | Diálogo com motivo e senha; selo "Estornada" |
| 11 | `LotDetailView.test.ts` | Estoquista | Sem "Estornar leitura" |
| 12 | `order-detail.test.ts` e `route.test.ts` | Cozinheiro no app | Sem ações; `producao/nova` bloqueada |

## 17. Revisão 1 (2026-12-07): fechamento

> **Revisão 1 (2026-12-07):** implementada na branch `feat/count-and-label`. As divergências entre o Figma aprovado e a spec estão em §4 (a spec venceu). Arquivos de apoio em §13 (D7). Os casos 01 a 12 de §16 estão nos arquivos de teste de §3. Ajustes em outras specs (§14) aplicados nas specs 19 e 21.
