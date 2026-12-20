# Purchasing 09 — Ajustes e encerramento da compra (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 08 de frontend](./SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) (`PurchaseReceive`, cartões de Pedido, faixas de entrega); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (backend: `cancel-receipt`, `correct`, `close`); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (backend: `cancel`) |
| Bloqueia     | — (última spec de frontend da Onda 2 em `purchasing`) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 16, 17, 18 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-02 a E-04, P-06, Q-07; Figma **Pedidos 05 · Entrega confirmada · itens abertos** (`2126:1740`, menu ⋯) e **06 · Concluir pedido** (`2134:1838`) ([LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados em 2026-12-18 (proposta §3.4 a §3.6, §3.8 e §3.9) |

> **Gate:** a verificação contra a pilha real fica **não verificada** até a Purchasing 04 (backend) estar implementada. Até lá, API simulada.

> **Revisão (2026-12-19) — barra flutuante (UI-18):** a D1 ("barra no fim, não fixa") deixa de valer: `PurchaseActionsBar` usa a `BaseActionBar` e flutua como a barra do rascunho, a pedido do usuário (todas as telas com botões no fim da página).

---

## 1. Objetivo

Fechar o ciclo da compra na tela do recebimento: a **barra de ações no fim** com **Concluir compra** (cancela os pendentes com um motivo, E-02) e **Cancelar compra** (com motivo, só sem recebimento ativo, decisão 18); o menu ⋯ do insumo recebido, **só para o admin**, com **Corrigir valor** (estorno mais Entrada nova, com motivo e senha, E-03, decisão 17) e **Cancelar recebimento** (estorno, com motivo e senha, E-04, decisão 16); e a compra **Concluída** e **Cancelada** em leitura, com o motivo e a trilha das correções.

## 2. Escopo

**Dentro do escopo**
- `PurchaseActionsBar` no ponto de encaixe da Purchasing 08 §9.1.
- Diálogos Concluir compra (frame 06), Cancelar compra, Cancelar recebimento e Corrigir valor (sem frame, desenho aprovado).
- Menu ⋯ das linhas no "Ver itens" de cada entrega (frame 05), só admin, em compra Feita e Concluída.
- Compra Concluída e Cancelada: aviso com o motivo, sem "Receber entrega", sem barra (Cancelada) e Pedidos cancelados.
- Trilha na linha: corrigido (antes e depois) e recebimento cancelado (com o motivo).
- `purchaseService.closePurchase`, `cancelPurchase`, `cancelReceipt`, `correctReceipt`.

**Fora do escopo**
- Corrigir a data da entrega (o corpo aceita `received_at`; o desenho não pede): a correção mantém a data do recebimento antigo (Purchasing 04 §5.1).
- Corrigir trocando a unidade ou a embalagem: fica na do recebimento atual (como a entrega, Purchasing 08 D2).
- Análise de preços e valor comprado da Visão Geral: Onda 3.
- Reabrir compra concluída ou cancelada: não existe (acordo §7).

---

## 3. Inventário do Figma

Frames lidos pelo Figma MCP em 2026-12-18 (só leitura).

**Pedidos 06 · Concluir pedido** (`2134:1838`): `BaseDialog` 512 px; `BaseIconTile` com bandeira (`Flag`); título "Concluir pedido"; fechar; "Ainda há 5 insumos pendentes. Ao concluir, eles são cancelados e o pedido fecha com o que já foi recebido."; tabela INSUMO · FORNECEDOR (com "Sem fornecedor"); "MOTIVO *" com o placeholder "Ex.: fornecedor sem estoque; compramos em outro lugar"; rodapé cinza com "Voltar" e "Concluir pedido" (`Check`). Esta spec: igual, com "compra" (§9.2).

**Pedidos 05 · Entrega confirmada · itens abertos** (`2126:1740`): ⋯ na linha recebida com "Corrigir valor" (`Pencil`) e "Cancelar recebimento" (`Undo2`, em vermelho). Esta spec: igual, os dois itens no tom normal do menu (§3, sobras).

**Pedidos 02** (`2132:1726`): "Cancelar pedido" (secundário, `X`, desabilitado) e "Concluir pedido" (primário, `Flag`) no topo. Esta spec: os dois na barra do fim (decisão do usuário).

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Vocabulário | "Concluir pedido", "o pedido fecha" | "Concluir compra", "a compra fecha" (REVISOES-ONDA-2 §1) |
| Lugar dos botões | Topo, ao lado do título | Barra de ações no fim da tela (§9.1) |
| "Cancelar recebimento" em vermelho no menu | Texto vermelho | Tom normal: `BaseDropdownMenuItem` não tem tom de perigo (UI-02); o perigo fica no diálogo |
| Diálogos de estorno, correção e cancelar compra | **Sem frame** | §9.3 a §9.5 (desenho mínimo aprovado) |
| Compra Concluída e Cancelada | **Sem frame** | §9.6 |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                                 # ALTERAR — textos e avisos (§8.1)
├── types.ts                                     # ALTERAR — corpos e formulários
├── utils.ts                                     # ALTERAR — trilha, textos da compra fechada, pendentes (§8.3)
├── utils.test.ts                                # ALTERAR — casos 1 a 6
├── service.ts                                   # ALTERAR — close, cancel, cancel-receipt, correct (§8.2)
├── service.test.ts                              # ALTERAR — casos 7 a 9
├── schemas/
│   ├── purchase-actions.schema.ts               # CRIAR — motivo; motivo e senha; correção (§7)
│   └── purchase-actions.schema.test.ts          # CRIAR — casos 10 a 13
├── composables/
│   ├── usePurchaseActions.ts                    # CRIAR — concluir e cancelar a compra (§8.4)
│   ├── useReceiptActions.ts                     # CRIAR — estornar e corrigir (§8.5)
│   └── useReceiptActions.test.ts                # CRIAR — casos 14 a 20
├── components/
│   ├── PurchaseActionsBar.vue                   # CRIAR — §9.1
│   ├── ClosePurchaseDialog.vue                  # CRIAR — §9.2
│   ├── CancelPurchaseDialog.vue                 # CRIAR — §9.3
│   ├── PurchaseDialogs.test.ts                  # CRIAR — casos 21 a 27 (concluir e cancelar compra)
│   ├── ReceiptActionsMenu.vue                   # CRIAR — ⋯ da linha recebida
│   ├── CancelReceiptDialog.vue                  # CRIAR — §9.4
│   ├── CorrectReceiptDialog.vue                 # CRIAR — §9.5
│   ├── ReceiptDialogs.test.ts                   # CRIAR — casos 28 a 34
│   ├── PurchaseClosedNotice.vue                 # CRIAR — aviso da compra Concluída ou Cancelada (§9.6)
│   ├── PurchaseReceive.vue                      # ALTERAR — barra, aviso e Pedidos fechados
│   ├── PurchaseReceive.test.ts                  # ALTERAR — casos 35 a 40
│   ├── SupplierOrderCard.vue                    # ALTERAR — Pedido cancelado e linhas canceladas
│   ├── DeliveryStrip.vue                        # ALTERAR — ⋯ e trilha nas linhas
│   └── SupplierOrderCard.test.ts                # ALTERAR — casos 41 a 44
```

Conferido no código (2026-12-18): o estorno de Movimentações usa `BaseField` "Justificativa" com a dica "Explique o erro e o ajuste. Mínimo de 10 caracteres." e "Sua senha" com a dica "Confirme com a senha da sua conta." (`movements/components/ReversalDialog.vue:16` e `:28`): mesmo desenho e textos aqui, com "Motivo" no lugar de "Justificativa" (texto do frame 06). `BaseDropdownMenuItem` tem `icon`, `disabled` e `select`, sem tom (`BaseDropdownMenuItem.vue:22`). O papel vem de `useAuthStore().hasRole('admin')` (`features/auth/store.ts:39`).

---

## 5. Rota e navegação

Sem rota nova. Tudo em `/compras/:purchaseId` (Purchasing 06 §5).

---

## 6. Contrato consumido

### 6.1. Rotas

| Chamada | Corpo | Resposta | Papéis | Spec |
|---------|-------|----------|--------|------|
| `POST /purchasing/purchases/{id}/close` | `{ reason }` (10 a 500) | `SuccessResponse[PurchaseOut]`, `completed` | admin, estoquista | Purchasing 04 §4.4 |
| `POST /purchasing/purchases/{id}/cancel` | `{ reason }` (10 a 500) | `SuccessResponse[PurchaseOut]`, `cancelled` | admin, estoquista | Purchasing 02 §4.6 |
| `POST /purchasing/purchases/{id}/items/{purchase_item_id}/cancel-receipt` | `{ reason, password }` | `SuccessResponse[PurchaseOut]` | admin | Purchasing 04 §4.2 |
| `POST /purchasing/purchases/{id}/items/{purchase_item_id}/correct` | `{ quantity, unit \| package_id, total_value, without_supplier, reason, password }` | `201 SuccessResponse[PurchaseOut]` | admin | Purchasing 04 §4.3 |

Correção: `quantity` e `total_value` digitados; `unit` ou `package_id` do **recebimento ativo**; sem `received_at` (a API usa o do antigo); `without_supplier: true` quando o recebimento ativo veio sem fornecedor (`receipt.supplier === null`) numa linha com fornecedor, ou quando o usuário marcar "Corrigir sem fornecedor" (§9.5); senão `false`. A senha vai como digitada, nunca aparada.

### 6.2. Erros tratados

| Código | Status | `field` | Ação | Tela |
|--------|--------|---------|------|------|
| `VALIDATION_ERROR` | 422 | `reason`, `password`, `quantity`, `total_value` | todas | No campo |
| `INVALID_PASSWORD` | 422 | `password` | estornar, corrigir | No campo senha (o texto da API) |
| `INSUFFICIENT_STOCK` | 409 | — | estornar, corrigir | `BaseAlert danger` no diálogo com a mensagem da API |
| `PURCHASE_HAS_RECEIPTS` | 409 | — | cancelar compra | Alerta no diálogo com a mensagem da API |
| `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_PLACED`, `PURCHASE_ITEM_CANCELLED`, `ITEM_NOT_RECEIVED`, `PURCHASE_ITEM_NOT_FOUND` | 409/404 | — | todas | Fecha o diálogo, relê a compra e avisa com a mensagem da API (alguém mudou a compra) |
| `UNIT_NOT_ALLOWED`, `PACKAGE_*`, `ITEM_INACTIVE` | 404/409/422 | do caminho | corrigir | Alerta no diálogo com a mensagem |
| `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` | 422/409 | — | corrigir | Alerta no diálogo e a caixa "Corrigir sem fornecedor" (§9.5) |
| `MOVEMENT_ALREADY_REVERSED` | 409 | — | estornar, corrigir | Como `ITEM_NOT_RECEIVED` |
| `FORBIDDEN_ROLE` | 403 | — | todas | Alerta no diálogo com a mensagem do servidor |
| `PURCHASE_NOT_FOUND` | 404 | — | todas | Estado "Compra não encontrada" |
| Rede, 5xx, `INVALID_RESPONSE` | — | — | todas | Alerta no diálogo; o digitado fica (menos a senha) |

Decisão pelo `code`. Depois de qualquer erro, o campo senha é limpo.

---

## 7. Schemas (`schemas/purchase-actions.schema.ts`)

```ts
const reason = z
  .string()
  .trim()
  .min(REASON_MIN, 'Informe o motivo, com pelo menos 10 caracteres.')
  .max(REASON_MAX, 'Use no máximo 500 caracteres.')
const password = z.string().min(1, 'Informe a sua senha.') // never trimmed

export const reasonFormSchema = z.object({ reason }) // close and cancel the purchase
export const cancelReceiptFormSchema = z.object({ reason, password })
export const correctReceiptFormSchema = z
  .object({ quantity: z.string(), totalValue: z.string(), withoutSupplier: z.boolean(), reason, password })
  .superRefine(/* quantity > 0 and whole in g/ml/un and packages; totalValue > 0 (as the delivery, Purchasing 08 §7.2) */)
```

---

> **Revisão 1 (2026-12-19):** implementada. Desvios: (1) `PurchaseReceive` passa `adjustable` aos cartões (Feita e Concluída) e o `ReceiptActionsMenu` confere o papel admin; (2) os diálogos usam estado local validado por `zod` (sem TanStack Form), e o estado de erro (`ActionFeedback`) vem de `toActionFeedback` em `utils.ts`; (3) `PURCHASE_NOT_FOUND` só relê a compra (a `PurchaseView` mostra "Compra não encontrada"); (4) a Concluída sem pendentes cancelados não mostra aviso. Não verificado: navegador e pilha real (os ciclos de ponta a ponta da série).

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const PURCHASE_CLOSED_NOTICE = 'Compra concluída.'
export const PURCHASE_CANCELLED_NOTICE = 'Compra cancelada.'
export const RECEIPT_CANCELLED_NOTICE = 'Recebimento cancelado. A entrada foi estornada no estoque.'
export const RECEIPT_CORRECTED_NOTICE = 'Recebimento corrigido.'
export const CANCEL_PURCHASE_BLOCKED_HINT = 'Cancele os recebimentos antes de cancelar a compra.'
export const CLOSE_REASON_PLACEHOLDER = 'Ex.: fornecedor sem estoque; compramos em outro lugar' // frame 06
```

### 8.2. `service.ts` (acréscimos)

```ts
closePurchase(purchaseId, reason): Promise<Purchase>
cancelPurchase(purchaseId, reason): Promise<Purchase>
cancelReceipt(purchaseId, purchaseItemId, body: { reason; password }): Promise<Purchase>
correctReceipt(purchaseId, purchaseItemId, body: CorrectReceiptBody): Promise<Purchase>
```

### 8.3. `utils.ts` (acréscimos, funções puras)

```ts
pendingLines(purchase): { item: PurchaseItem; supplierName: string }[] // for the close dialog; "Sem fornecedor"
canClose(purchase): boolean   // status placed and some pending line
canCancel(purchase): { visible: boolean; enabled: boolean } // visible in placed and completed; enabled with active_receipts === 0
correctionNote(item): string | null
// active receipt with replaces_receipt_id → "Corrigido em 19/12 · antes 2 kg por R$ 70,00" (the replaced receipt)
cancelledNote(item): string | null // "Recebimento cancelado · {motivo}" | "Cancelado · {motivo}" (pending cancelled by close)
closedNotice(purchase): { tone: 'neutral'; text: string } | null
// cancelled → "Compra cancelada em {data} por {nome}: {motivo}"
// completed with lines cancelled by the close → "Compra concluída em {data}. {N} insumos pendentes foram cancelados: {motivo}"
// completed without such lines → null (the badge and the subtitle say it)
deliveryLinesWithTrail(purchase, delivery): PurchaseItem[]
// replaces the Purchasing 08 deliveryLines: lines with any receipt in the delivery (active or reversed), so a
// cancelled receipt stays visible in its delivery
```

"Pendente cancelado pelo Concluir" = linha `cancelled` sem nenhum recebimento; "recebimento cancelado" = linha `cancelled` com recebimento `reversed` e sem ativo.

### 8.4. `usePurchaseActions(purchaseId)`

`close(reason)` e `cancel(reason)`: chamam o service, põem a resposta no cache (`purchasingKeys.purchase`), `invalidate(purchasingKeys.all)`, fecham o diálogo e avisam. Erros do §6.2 em `feedback` (`alert`, `fields`); os de "alguém mudou" relêem a compra.

### 8.5. `useReceiptActions(purchaseId)`

`cancelReceipt(item, form)` e `correctReceipt(item, form)`: mesmo desenho; `supplierProblem` com `SUPPLIER_NOT_LINKED`/`SUPPLIER_INACTIVE` na correção; limpam a senha em todo erro.

---

## 9. Componentes

### 9.1. `PurchaseActionsBar.vue` (proposta §3.8, opção A, aprovada)

Cartão no fim do conteúdo (**não** fixo na base; o fixo é só o do rascunho), com sombra, no padrão da `SupplierSaveBar`:

| Situação | Esquerda | Direita |
|----------|----------|---------|
| Feita, com pendentes | "Cancelar compra" (secundário, `X`) | "Concluir compra" (primário, `Flag`) |
| Feita sem pendentes | Não acontece (a compra conclui sozinha, E-02) | — |
| Concluída | "Cancelar compra" | — |
| Cancelada | Sem barra | — |

"Cancelar compra" com `active_receipts > 0`: desabilitado, com `BaseTooltip` e texto visível abaixo da barra `CANCEL_PURCHASE_BLOCKED_HINT` (o botão desabilitado não recebe foco, então a dica não fica só no tooltip). Celular: botões em largura total, empilhados, o primário primeiro.

### 9.2. `ClosePurchaseDialog.vue` (frame 06)

`BaseDialog` `size="md"`, `BaseIconTile` `Flag`, título "Concluir compra". Texto: "Ainda há {N} insumos pendentes. Ao concluir, eles são cancelados e a compra fecha com o que já foi recebido." (um: "Ainda há 1 insumo pendente. Ao concluir, ele é cancelado e …"). Tabela INSUMO · FORNECEDOR (`pendingLines`; rola por dentro com mais de 6). `BaseField` "Motivo" obrigatório, `BaseTextarea` 3 linhas, placeholder `CLOSE_REASON_PLACEHOLDER`, contador `N/500`. Rodapé: "Voltar" e "Concluir compra" (`Check`, `loading`).

### 9.3. `CancelPurchaseDialog.vue` (sem frame; desenho aprovado)

`BaseDialog` `size="md"`, `BaseIconTile` `X` tom de marca, título "Cancelar a compra {CP-0042}?". Texto: "A compra fica cancelada e não recebe mais entregas. O que já foi registrado continua no histórico." `BaseField` "Motivo" obrigatório (`BaseTextarea`, contador). Rodapé: "Voltar" e "Cancelar compra" (primário, `loading`). Erro `PURCHASE_HAS_RECEIPTS` em `BaseAlert danger` no topo.

### 9.4. `CancelReceiptDialog.vue` (sem frame; desenho aprovado)

`BaseDialog` `size="md"`, `BaseIconTile` `Undo2` tom de marca, título "Cancelar recebimento de {insumo}?". Texto: "A entrada no estoque é estornada e o insumo fica cancelado nesta compra. Esta ação não pode ser desfeita." Resumo em faixa `bg-surface-subtle`: "Recebido: {quantidade} por {valor} em {data às hora}". `BaseField` "Motivo" (dica "Explique o erro e o ajuste. Mínimo de 10 caracteres.", `BaseTextarea`, contador) e "Sua senha" (dica "Confirme com a senha da sua conta.", `BasePasswordInput`, `autocomplete="current-password"`). Rodapé: "Voltar" e "Cancelar recebimento" (primário, `loading`).

### 9.5. `CorrectReceiptDialog.vue` (sem frame; desenho aprovado)

`BaseDialog` `size="md"`, `BaseIconTile` `Pencil`, título "Corrigir recebimento de {insumo}". Faixa "RECEBIMENTO ATUAL": quantidade, valor e data. Campos: "Quantidade recebida" (`BaseDecimalInput`, sufixo com a unidade ou embalagem do recebimento atual, já preenchida), "Valor total pago" (`BaseDecimalInput` R$, já preenchido), "Motivo" e "Sua senha" (como §9.4). Depois de `SUPPLIER_NOT_LINKED` ou `SUPPLIER_INACTIVE`: `BaseAlert warning` com a mensagem da API e a caixa "Corrigir sem fornecedor: o estoque é corrigido e o preço do fornecedor não muda." Rodapé: "Voltar" e "Salvar correção" (primário, `loading`). Sem mudança nos dois números: "Salvar correção" desabilitado.

### 9.6. Compra Concluída e Cancelada em leitura (proposta §3.9, aprovada)

`PurchaseReceive` muda assim:

- Subtítulo: "CP-0042 · Feita em {data} às {hora} por {nome} · Concluída em {data}" ou "· Cancelada em {data}".
- `PurchaseClosedNotice` logo abaixo do cabeçalho, quando `closedNotice` devolve texto (`BaseAlert neutral`).
- Sem "Receber entrega" em nenhum cartão.
- Pedido **cancelado** (todas as linhas canceladas): cartão compacto como o entregue, com `CircleX` neutro, o fornecedor, "{N} insumos cancelados" e "Ver itens", que lista as linhas com `cancelledNote`.
- Linha cancelada (no "Ver itens" da entrega ou do Pedido): nome em cinza, `BaseBadge neutral` "Cancelado" no lugar do valor e, embaixo, `cancelledNote`.
- Linha corrigida: o recebimento ativo e, embaixo, `correctionNote` em cinza (trilha, proposta §3.9 opção A).
- Menu ⋯ (§9.7): na Feita e na Concluída, para o admin; nunca na Cancelada.
- Barra: §9.1.

### 9.7. `ReceiptActionsMenu.vue`

`BaseDropdownMenu` (`align="end"`), gatilho `BaseIconButton` `Ellipsis` "Ações para {insumo}"; itens "Corrigir valor" (`Pencil`) e "Cancelar recebimento" (`Undo2`). Só em linha com recebimento **ativo**, só com `hasRole('admin')`. O menu emite; a tela abre o diálogo.

---

## 10. Ações e erros

| Ação | Diálogo | Depois |
|------|---------|--------|
| Concluir compra | §9.2 | Compra Concluída na mesma tela; aviso `PURCHASE_CLOSED_NOTICE` |
| Cancelar compra | §9.3 | Compra Cancelada na mesma tela; aviso `PURCHASE_CANCELLED_NOTICE` |
| Cancelar recebimento | §9.4 | Linha cancelada com o motivo; totais e progresso recalculados pela resposta; se nada mais está pendente, a compra fica Concluída (Purchasing 04 caso 28); aviso `RECEIPT_CANCELLED_NOTICE` |
| Corrigir valor | §9.5 | Linha com o valor novo e a trilha; aviso `RECEIPT_CORRECTED_NOTICE` |

Erros: §6.2. Nenhuma ação pede confirmação além do próprio diálogo.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Barra no fim, não fixa; "Cancelar compra" à esquerda e "Concluir compra" à direita | Decisão do usuário (botões no fim, padrão do sistema) e proposta §3.8 A |
| D2 | "Cancelar compra" desabilitado com recebimento ativo, com dica visível | Decisão 18; `active_receipts` existe para isso (Purchasing 04 §5.2) |
| D3 | "Cancelar compra" também na Concluída sem recebimento ativo | A API aceita (Purchasing 02 §4.6; 04 caso 36); a Concluída com tudo estornado precisa de saída |
| D4 | Estornar e corrigir só para o admin, também na Concluída | Decisão 3; Purchasing 04 D4 e D7 |
| D5 | Correção na unidade ou embalagem do recebimento atual e com a data dele | Desenho aprovado (como a entrega); a API herda a data (Purchasing 04 §5.1) |
| D6 | "Corrigir sem fornecedor" só depois da recusa; recebimento que já veio sem fornecedor corrige sem fornecedor | Mesmo critério da entrega (Purchasing 08 D6); a correção não muda o fornecedor da entrega |
| D7 | Trilha numa linha de texto ("Corrigido em … · antes …") | Proposta §3.9 A; "no máximo um chip por linha" |
| D8 | Linha cancelada continua visível na sua entrega | O que entrou e saiu do estoque precisa ficar à vista; o `received_count` da entrega já desconta |
| D9 | Itens do ⋯ sem tom vermelho | `BaseDropdownMenuItem` não tem tom de perigo (UI-02); o diálogo traz o aviso |
| D10 | Textos de motivo e senha iguais aos do estorno de Movimentações | Mesmo gesto no sistema (Transactions 04); "Motivo" vem do frame 06 |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/SUMMARY.md` (fim da série: Onda 2 de frontend) e `CHANGELOG.md`; `specs/purchasing/README.md` (situação).
- `frontend/src/features/purchasing/README.md`: arquivos novos.
- Purchasing 08 de frontend: nota de revisão (`deliveryLines` → `deliveryLinesWithTrail`; ponto de encaixe preenchido).

---

## 13. Critérios de aceite

- [x] Compra Feita com pendentes: barra no fim com "Cancelar compra" e "Concluir compra"; com recebimento ativo, "Cancelar compra" desabilitado com a dica.
- [x] "Concluir compra" mostra os pendentes com o fornecedor e pede o motivo, como o frame 06; ao concluir, a compra fica Concluída com o aviso do motivo e os Pedidos cancelados.
- [x] "Cancelar compra" pede o motivo; a compra fica Cancelada, sem barra, sem "Receber entrega" e sem ⋯, com "Compra cancelada em … por …: {motivo}".
- [x] O admin vê o ⋯ nas linhas recebidas (Feita e Concluída); o estoquista não.
- [x] Cancelar recebimento e Corrigir valor pedem motivo e senha; senha errada aparece no campo; `INSUFFICIENT_STOCK` aparece no diálogo.
- [x] Depois de corrigir, a linha mostra o valor novo e "Corrigido em … · antes …"; depois de estornar, "Recebimento cancelado · {motivo}".
- [x] Erros de "alguém mudou a compra" fecham o diálogo, relêem e avisam.
- [x] Em 390 px a barra empilha e os diálogos ocupam a largura.
- [x] `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam; `check_harness` sem achados.
- [x] Verificação no navegador do ciclo inteiro da série (lista → Nova compra → Fazer compra → entregas → corrigir → concluir; e cancelar) com a API simulada, em 1280, 768 e 390 px, contra os frames `2126:1740` e `2134:1838`; pilha real **não verificada** até as Purchasing 02 a 04 (backend).

## 14. Casos de teste

**`utils.test.ts`**
1. `pendingLines` com fornecedores e "Sem fornecedor".
2. `canClose` e `canCancel` em Feita com e sem pendentes, com e sem recebimento ativo, Concluída e Cancelada.
3. `correctionNote` com uma e duas correções (mostra a anterior imediata).
4. `cancelledNote`: recebimento estornado × pendente cancelado pelo Concluir.
5. `closedNotice`: cancelada; concluída com pendentes cancelados; concluída sozinha → `null`.
6. `deliveryLinesWithTrail` mantém a linha estornada na sua entrega.

**`service.test.ts`**
7. `closePurchase` e `cancelPurchase` mandam `{ reason }`.
8. `cancelReceipt` manda motivo e senha sem aparar a senha.
9. `correctReceipt` manda unidade ou embalagem do recebimento ativo, sem `received_at`, e lê o `201`.

**`schemas/purchase-actions.schema.test.ts`**
10. Motivo com 9 caracteres depois de aparar → erro; com 10 passa; 501 → erro.
11. Senha vazia → "Informe a sua senha."; senha com espaços passa como está.
12. Correção com valor 0 ou quantidade 0 → erro; 1,5 em `un` → inteiro.
13. Correção sem mudança nos números é válida no schema (o botão é que fica desabilitado).

**`composables/useReceiptActions.test.ts`**
14. Estornar com sucesso: cache, aviso e diálogo fechado.
15. `INVALID_PASSWORD`: erro no campo senha e a senha limpa.
16. `INSUFFICIENT_STOCK`: alerta com a mensagem da API.
17. `ITEM_NOT_RECEIVED`: fecha, relê e avisa.
18. Corrigir com sucesso: aviso `RECEIPT_CORRECTED_NOTICE`.
19. Corrigir com `SUPPLIER_NOT_LINKED`: `supplierProblem` e, ao reenviar marcado, `without_supplier: true`.
20. Recebimento ativo sem fornecedor numa linha com fornecedor: a correção já vai com `without_supplier: true`.

**`components/PurchaseDialogs.test.ts`**
21. Concluir: texto com N pendentes (singular e plural), tabela com o fornecedor, placeholder do motivo.
22. Concluir sem motivo válido não envia; com motivo envia e fecha.
23. `PURCHASE_NOT_PLACED` ao concluir: fecha, relê e avisa.
24. Cancelar compra: título com o código, motivo obrigatório.
25. `PURCHASE_HAS_RECEIPTS`: alerta no diálogo.
26. "Voltar" fecha sem enviar nos dois diálogos.
27. Barra: Feita com pendentes mostra os dois; com recebimento ativo, "Cancelar compra" desabilitado e a dica visível; Concluída só "Cancelar compra"; Cancelada sem barra.

**`components/ReceiptDialogs.test.ts`**
28. Cancelar recebimento: título com o insumo, resumo do recebido, motivo e senha.
29. Corrigir: faixa do recebimento atual, campos preenchidos, "Salvar correção" desabilitado sem mudança.
30. Corrigir: o sufixo da quantidade é a unidade ou embalagem do recebimento.
31. Alerta de fornecedor na correção mostra "Corrigir sem fornecedor".
32. Erro geral mantém motivo e números e limpa a senha.
33. Menu ⋯ só para o admin e só em linha com recebimento ativo.
34. Escolher "Corrigir valor" e "Cancelar recebimento" abre o diálogo certo.

**`components/PurchaseReceive.test.ts` (acrescentar)**
35. Concluída: subtítulo com "Concluída em …", sem "Receber entrega".
36. Concluída pelo Concluir: aviso com N pendentes cancelados e o motivo.
37. Cancelada: aviso "Compra cancelada em … por …: {motivo}", sem barra e sem ⋯.
38. Concluída: o admin ainda vê o ⋯.
39. Depois de estornar o último recebido sem pendentes, a resposta `completed` aparece como Concluída.
40. A barra fica depois do último cartão.

**`components/SupplierOrderCard.test.ts` (acrescentar)**
41. Pedido cancelado compacto com "{N} insumos cancelados" e "Ver itens" com os motivos.
42. Linha corrigida com "Corrigido em … · antes …".
43. Linha estornada continua na entrega com "Cancelado" e "Recebimento cancelado · {motivo}".
44. Faixa de entrega com todos os recebimentos estornados: "recebimentos cancelados".

> **Revisão 2 (2026-12-19):** a compra Concluída ganha o alternador "Entregas · Análise de preços" abaixo do cabeçalho (`?vista=analise`, [Purchasing 19](./SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md)); "Entregas" mostra o conteúdo desta spec sem mudança, e o cabeçalho e o aviso da compra fechada ficam nas duas vistas.
