# Purchasing 09 — Ajustes e encerramento da compra (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 08 de frontend](./SPEC-08-FRONT-RECEIVE-PURCHASE-PURCHASING.md) (`PurchaseReceive`, cartões de Pedido, faixas de entrega); [Purchasing 04](./SPEC-04-RECEIPTS-PURCHASING.md) (backend: `cancel-receipt`, `correct`, `close`); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (backend: `cancel`) |
| Bloqueia     | — (última spec de frontend da Onda 2 em `purchasing`) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 16, 17, 18 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) E-02 a E-04, P-06, Q-07; Figma **Pedidos 05 · Entrega confirmada · itens abertos** (`2126:1740`, menu ⋯) e **06 · Concluir pedido** (`2134:1838`) ([LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados em 2026-12-18 (proposta §3.4 a §3.6, §3.8, §3.9) |

> **Gate:** verificação contra a pilha real **não verificada** até a Purchasing 04 (backend); até lá, API simulada.
>
> **Revisão (2026-12-19) — barra flutuante (UI-18):** a D1 ("barra no fim, não fixa") deixa de valer: `PurchaseActionsBar` usa a `BaseActionBar` e flutua como a barra do rascunho, a pedido do usuário (todas as telas com botões no fim da página).
>
> **Revisão 1 (2026-12-19) — implementada.** Desvios: (1) `PurchaseReceive` passa `adjustable` aos cartões (Feita e Concluída) e o `ReceiptActionsMenu` confere o papel admin; (2) os diálogos usam estado local validado por `zod` (sem TanStack Form) e o estado de erro (`ActionFeedback`) vem de `toActionFeedback` em `utils.ts`; (3) `PURCHASE_NOT_FOUND` só relê a compra (a `PurchaseView` mostra "Compra não encontrada"); (4) a Concluída sem pendentes cancelados não mostra aviso. **Não verificado:** navegador e pilha real (ciclos de ponta a ponta da série).

## 1. Objetivo

Fechar o ciclo da compra na tela do recebimento: **barra de ações no fim** com **Concluir compra** (cancela os pendentes com motivo, E-02) e **Cancelar compra** (com motivo, só sem recebimento ativo, decisão 18); menu ⋯ do recebido, **só admin**, com **Corrigir valor** (estorno mais Entrada nova, motivo e senha, E-03, decisão 17) e **Cancelar recebimento** (estorno, motivo e senha, E-04, decisão 16); compra **Concluída** e **Cancelada** em leitura, com o motivo e a trilha das correções.

## 2. Escopo

**Dentro:** `PurchaseActionsBar` no ponto de encaixe da 08 §9.1; diálogos Concluir compra (frame 06), Cancelar compra, Cancelar recebimento e Corrigir valor (sem frame, aprovados); menu ⋯ das linhas no "Ver itens" de cada entrega (frame 05), só admin, em Feita e Concluída; Concluída e Cancelada: aviso com o motivo, sem "Receber entrega", sem barra (Cancelada) e Pedidos cancelados; trilha na linha (corrigido, recebimento cancelado); `purchaseService.closePurchase`, `cancelPurchase`, `cancelReceipt`, `correctReceipt`.

**Fora:** corrigir a data da entrega (a correção mantém a do recebimento antigo, 04 §5.1); corrigir trocando unidade ou fardo (fica na do recebimento atual, 08 D2); Análise de preços e valor comprado da Visão Geral (Onda 3); reabrir compra concluída ou cancelada (acordo §7).

## 3. Figma (resumo)

Frames lidos em 2026-12-18. **06 · Concluir pedido** (`2134:1838`): `BaseDialog` 512 px, `BaseIconTile` `Flag`, "Concluir pedido", "Ainda há 5 insumos pendentes. Ao concluir, eles são cancelados e o pedido fecha com o que já foi recebido.", tabela INSUMO · FORNECEDOR ("Sem fornecedor"), "MOTIVO *" com placeholder "Ex.: fornecedor sem estoque; compramos em outro lugar", "Voltar" e "Concluir pedido" (`Check`) → aqui com "compra" (§9.2). **05** (`2126:1740`): ⋯ na linha recebida com "Corrigir valor" (`Pencil`) e "Cancelar recebimento" (`Undo2`). **02** (`2132:1726`): "Cancelar pedido" (secundário, `X`) e "Concluir pedido" (primário, `Flag`) no topo → **barra do fim** (usuário). **Diferenças:** vocabulário "compra" (REVISOES-ONDA-2 §1); "Cancelar recebimento" em tom normal (`BaseDropdownMenuItem` sem tom de perigo, UI-02; o perigo fica no diálogo); diálogos de estorno, correção e cancelar compra e a compra Concluída/Cancelada **sem frame** (§9.3 a §9.6).

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `constants.ts` (§8.1), `types.ts` (corpos e formulários), `utils.ts` + `utils.test.ts` (casos 1 a 6), `service.ts` + `service.test.ts` (7 a 9), `components/PurchaseReceive.vue` (barra, aviso e Pedidos fechados) + `.test.ts` (35 a 40), `SupplierOrderCard.vue` (Pedido cancelado e linhas canceladas) + `.test.ts` (41 a 44), `DeliveryStrip.vue` (⋯ e trilha); **criar** `schemas/purchase-actions.schema.ts` + `.test.ts` (10 a 13), `composables/usePurchaseActions.ts`, `useReceiptActions.ts` + `.test.ts` (14 a 20), `components/PurchaseActionsBar.vue`, `ClosePurchaseDialog.vue`, `CancelPurchaseDialog.vue`, `PurchaseDialogs.test.ts` (21 a 27), `ReceiptActionsMenu.vue`, `CancelReceiptDialog.vue`, `CorrectReceiptDialog.vue`, `ReceiptDialogs.test.ts` (28 a 34), `PurchaseClosedNotice.vue`.

Base: o estorno de Movimentações usa `BaseField` "Justificativa" (dica "Explique o erro e o ajuste. Mínimo de 10 caracteres.") e "Sua senha" (dica "Confirme com a senha da sua conta.") (`movements/components/ReversalDialog.vue`): mesmo desenho e textos, com "Motivo" (frame 06); `BaseDropdownMenuItem` tem `icon`, `disabled`, `select`, sem tom; papel por `useAuthStore().hasRole('admin')`.

## 5. Rota e navegação

Sem rota nova; tudo em `/compras/:purchaseId` (06 §5).

## 6. Contrato consumido

**6.1 Rotas**

| Chamada | Corpo | Resposta | Papéis | Spec |
|---------|-------|----------|--------|------|
| `POST /purchasing/purchases/{id}/close` | `{ reason }` (10 a 500) | `PurchaseOut`, `completed` | admin, estoquista | Purchasing 04 §4.4 |
| `POST /purchasing/purchases/{id}/cancel` | `{ reason }` (10 a 500) | `PurchaseOut`, `cancelled` | admin, estoquista | Purchasing 02 §4.6 |
| `POST .../items/{purchase_item_id}/cancel-receipt` | `{ reason, password }` | `PurchaseOut` | admin | Purchasing 04 §4.2 |
| `POST .../items/{purchase_item_id}/correct` | `{ quantity, unit \| package_id, total_value, without_supplier, reason, password }` | `201 PurchaseOut` | admin | Purchasing 04 §4.3 |

Correção: `quantity` e `total_value` digitados; `unit`/`package_id` do **recebimento ativo**; sem `received_at` (a API usa o do antigo); `without_supplier: true` quando o recebimento ativo veio sem fornecedor (`receipt.supplier === null`) numa linha com fornecedor, ou quando o usuário marca "Corrigir sem fornecedor" (§9.5); senão `false`. Senha como digitada, nunca aparada.

**6.2 Erros** (pelo `code`; senha limpa após qualquer erro): `VALIDATION_ERROR` 422 (`reason`, `password`, `quantity`, `total_value`) no campo; `INVALID_PASSWORD` 422 (`password`) no campo senha com o texto da API (estornar, corrigir); `INSUFFICIENT_STOCK` 409 e `PURCHASE_HAS_RECEIPTS` 409 → `BaseAlert danger` no diálogo com a mensagem da API; `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_PLACED`, `PURCHASE_ITEM_CANCELLED`, `ITEM_NOT_RECEIVED`, `PURCHASE_ITEM_NOT_FOUND`, `MOVEMENT_ALREADY_REVERSED` → fecha o diálogo, relê a compra e avisa com a mensagem da API; `UNIT_NOT_ALLOWED`, `PACKAGE_*`, `ITEM_INACTIVE` (corrigir) → alerta no diálogo; `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` (corrigir) → alerta e a caixa "Corrigir sem fornecedor" (§9.5); `FORBIDDEN_ROLE` 403 → alerta com a mensagem do servidor; `PURCHASE_NOT_FOUND` 404 → "Compra não encontrada"; rede, 5xx, `INVALID_RESPONSE` → alerta, o digitado fica (menos a senha).

## 7. Schemas (`schemas/purchase-actions.schema.ts`)

`reason` = trim, mín. `REASON_MIN` ("Informe o motivo, com pelo menos 10 caracteres."), máx. `REASON_MAX` ("Use no máximo 500 caracteres."); `password` = `min(1, 'Informe a sua senha.')`, nunca aparada. `reasonFormSchema` = `{ reason }` (concluir, cancelar compra); `cancelReceiptFormSchema` = `{ reason, password }`; `correctReceiptFormSchema` = `{ quantity, totalValue, withoutSupplier, reason, password }` com `superRefine`: quantidade > 0 e inteira em g/ml/un e fardo; valor > 0 (como a entrega, 08 §7.2).

## 8. Dados

- **8.1 `constants.ts`:** `PURCHASE_CLOSED_NOTICE = 'Compra concluída.'`; `PURCHASE_CANCELLED_NOTICE = 'Compra cancelada.'`; `RECEIPT_CANCELLED_NOTICE = 'Recebimento cancelado. A entrada foi estornada no estoque.'`; `RECEIPT_CORRECTED_NOTICE = 'Recebimento corrigido.'`; `CANCEL_PURCHASE_BLOCKED_HINT = 'Cancele os recebimentos antes de cancelar a compra.'`; `CLOSE_REASON_PLACEHOLDER = 'Ex.: fornecedor sem estoque; compramos em outro lugar'`.
- **8.2 `service.ts`:** `closePurchase(id, reason)`, `cancelPurchase(id, reason)`, `cancelReceipt(id, purchaseItemId, { reason, password })`, `correctReceipt(id, purchaseItemId, body)`.
- **8.3 `utils.ts` (puras):** `pendingLines(purchase)` (`{ item, supplierName }[]`, "Sem fornecedor"); `canClose(purchase)` (placed com pendente); `canCancel(purchase)` → `{ visible: placed ou completed, enabled: active_receipts === 0 }`; `correctionNote(item)` ("Corrigido em 19/12 · antes 2 kg por R$ 70,00", o recebimento substituído); `cancelledNote(item)` ("Recebimento cancelado · {motivo}" | "Cancelado · {motivo}" para pendente cancelado pelo Concluir); `closedNotice(purchase)` (cancelada: "Compra cancelada em {data} por {nome}: {motivo}"; concluída com linhas canceladas pelo Concluir: "Compra concluída em {data}. {N} insumos pendentes foram cancelados: {motivo}"; concluída sem elas: `null`); `deliveryLinesWithTrail(purchase, delivery)` (substitui `deliveryLines` da 08: linhas com qualquer recebimento da entrega, ativo ou estornado, para o cancelado continuar visível); `toActionFeedback`. "Pendente cancelado pelo Concluir" = linha `cancelled` sem recebimento; "recebimento cancelado" = `cancelled` com recebimento `reversed` e sem ativo.
- **8.4 `usePurchaseActions(purchaseId)`:** `close(reason)` e `cancel(reason)`: service → cache `purchasingKeys.purchase` → `invalidate(purchasingKeys.all)` → fecha o diálogo e avisa; erros do §6 em `feedback` (`alert`, `fields`); os de "alguém mudou" relêem. **8.5 `useReceiptActions(purchaseId)`:** `cancelReceipt(item, form)` e `correctReceipt(item, form)`, mesmo desenho; `supplierProblem` com `SUPPLIER_NOT_LINKED`/`SUPPLIER_INACTIVE` na correção; senha limpa em todo erro.

## 9. Componentes

- **9.1 `PurchaseActionsBar.vue`** (proposta §3.8 A): cartão no fim do conteúdo com sombra (padrão `SupplierSaveBar`; **flutua** pela Revisão UI-18). Feita com pendentes: "Cancelar compra" (secundário, `X`) à esquerda e "Concluir compra" (primário, `Flag`) à direita; Feita sem pendentes: não acontece (conclui sozinha, E-02); Concluída: só "Cancelar compra"; Cancelada: sem barra. "Cancelar compra" com `active_receipts > 0`: desabilitado, `BaseTooltip` e `CANCEL_PURCHASE_BLOCKED_HINT` visível abaixo (desabilitado não recebe foco). Celular: largura total, empilhados, primário primeiro.
- **9.2 `ClosePurchaseDialog.vue`** (frame 06): `BaseDialog size="md"`, `Flag`, "Concluir compra"; "Ainda há {N} insumos pendentes. Ao concluir, eles são cancelados e a compra fecha com o que já foi recebido." (um: "Ainda há 1 insumo pendente. Ao concluir, ele é cancelado e …"); tabela INSUMO · FORNECEDOR (`pendingLines`; rola com mais de 6); "Motivo" obrigatório (`BaseTextarea` 3 linhas, `CLOSE_REASON_PLACEHOLDER`, contador `N/500`); "Voltar" e "Concluir compra" (`Check`, `loading`).
- **9.3 `CancelPurchaseDialog.vue`** (sem frame, aprovado): `BaseIconTile` `X` tom de marca, "Cancelar a compra {CP-0042}?"; "A compra fica cancelada e não recebe mais entregas. O que já foi registrado continua no histórico."; "Motivo" (`BaseTextarea`, contador); "Voltar" e "Cancelar compra" (primário, `loading`); `PURCHASE_HAS_RECEIPTS` em `BaseAlert danger` no topo.
- **9.4 `CancelReceiptDialog.vue`** (sem frame, aprovado): `Undo2` tom de marca, "Cancelar recebimento de {insumo}?"; "A entrada no estoque é estornada e o insumo fica cancelado nesta compra. Esta ação não pode ser desfeita."; faixa `bg-surface-subtle` "Recebido: {quantidade} por {valor} em {data às hora}"; "Motivo" (dica "Explique o erro e o ajuste. Mínimo de 10 caracteres.") e "Sua senha" (dica "Confirme com a senha da sua conta.", `BasePasswordInput`, `autocomplete="current-password"`); "Voltar" e "Cancelar recebimento" (primário, `loading`).
- **9.5 `CorrectReceiptDialog.vue`** (sem frame, aprovado): `Pencil`, "Corrigir recebimento de {insumo}"; faixa "RECEBIMENTO ATUAL" (quantidade, valor, data); "Quantidade recebida" (`BaseDecimalInput`, sufixo da unidade ou fardo do recebimento atual, preenchida), "Valor total pago" (R$, preenchido), "Motivo" e "Sua senha" (como acima); após `SUPPLIER_NOT_LINKED`/`SUPPLIER_INACTIVE`: `BaseAlert warning` com a mensagem da API e a caixa "Corrigir sem fornecedor: o estoque é corrigido e o preço do fornecedor não muda."; "Voltar" e "Salvar correção" (primário, `loading`; desabilitado sem mudança nos dois números).
- **9.6 Compra Concluída e Cancelada em leitura** (proposta §3.9): subtítulo "CP-0042 · Feita em {data} às {hora} por {nome} · Concluída em {data}" (ou "· Cancelada em {data}"); `PurchaseClosedNotice` (`BaseAlert neutral`) quando `closedNotice` devolve texto; sem "Receber entrega"; Pedido **cancelado** (todas as linhas canceladas): cartão compacto como o entregue, `CircleX` neutro, fornecedor, "{N} insumos cancelados" e "Ver itens" com `cancelledNote`; linha cancelada: nome em cinza, `BaseBadge neutral` "Cancelado" no lugar do valor e `cancelledNote` embaixo; linha corrigida: recebimento ativo e `correctionNote` em cinza (trilha, proposta §3.9 A); ⋯ na Feita e na Concluída, só admin, nunca na Cancelada.
- **9.7 `ReceiptActionsMenu.vue`:** `BaseDropdownMenu align="end"`, gatilho `BaseIconButton` `Ellipsis` "Ações para {insumo}"; itens "Corrigir valor" (`Pencil`) e "Cancelar recebimento" (`Undo2`); só em linha com recebimento **ativo** e `hasRole('admin')`; emite, a tela abre o diálogo.

## 10. Ações e erros

| Ação | Diálogo | Depois |
|------|---------|--------|
| Concluir compra | §9 | Concluída na mesma tela; aviso `PURCHASE_CLOSED_NOTICE` |
| Cancelar compra | §9 | Cancelada na mesma tela; aviso `PURCHASE_CANCELLED_NOTICE` |
| Cancelar recebimento | §9 | Linha cancelada com o motivo; totais e progresso pela resposta; sem pendente, a compra fica Concluída (Purchasing 04 caso 28); `RECEIPT_CANCELLED_NOTICE` |
| Corrigir valor | §9 | Linha com o valor novo e a trilha; `RECEIPT_CORRECTED_NOTICE` |

Erros: §6. Nenhuma ação pede confirmação além do próprio diálogo.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Barra no fim, "Cancelar compra" à esquerda e "Concluir compra" à direita (usuário, proposta §3.8 A); "não fixa" superada pela Revisão UI-18 |
| D2 | "Cancelar compra" desabilitado com recebimento ativo, com dica visível (decisão 18; `active_receipts`, Purchasing 04 §5.2) |
| D3 | "Cancelar compra" também na Concluída sem recebimento ativo (a API aceita; 04 caso 36) |
| D4 | Estornar e corrigir só admin, também na Concluída (decisão 3; Purchasing 04 D4 e D7) |
| D5 | Correção na unidade ou fardo do recebimento atual e com a data dele (como a entrega; 04 §5.1) |
| D6 | "Corrigir sem fornecedor" só depois da recusa; recebimento que já veio sem fornecedor corrige sem fornecedor (08 D6) |
| D7 | Trilha numa linha de texto ("Corrigido em … · antes …"; proposta §3.9 A; um chip por linha) |
| D8 | Linha cancelada continua visível na sua entrega (o `received_count` já desconta) |
| D9 | Itens do ⋯ sem tom vermelho (UI-02); o diálogo traz o aviso |
| D10 | Textos de motivo e senha iguais aos do estorno de Movimentações (Transactions 04); "Motivo" do frame 06 |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` (fim da série: Onda 2 de frontend) e `CHANGELOG.md`; `specs/purchasing/README.md`; `features/purchasing/README.md`; Purchasing 08 de frontend (nota: `deliveryLines` → `deliveryLinesWithTrail`; ponto de encaixe preenchido).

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
9. `correctReceipt` manda unidade ou fardo do recebimento ativo, sem `received_at`, e lê o `201`.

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
30. Corrigir: o sufixo da quantidade é a unidade ou fardo do recebimento.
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
