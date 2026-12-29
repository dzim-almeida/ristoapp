# Purchasing 06 — Nova compra e rascunho (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (rotas, schemas, `purchaseService`, chaves, selo); [Purchasing 02](./SPEC-02-PURCHASES-DRAFTS-PURCHASING.md) (backend, **com a Revisão 2**); [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`GET /inventory/items/{item_id}/suppliers`) |
| Bloqueia     | Purchasing 07 (Sugestão de Compras entra nesta tela); Purchasing 08 (a rota `:purchaseId` mostra a compra Feita) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 2, 3, 10, 11, 13 e 22; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) P-01, P-03 a P-05, T-01 a T-03, §12; Figma **Pedidos 01 · Novo pedido** (`2112:1725`, [LINKS](../../../docs/purchasing/figma/LINKS.md)); [revisões da Onda 2](../../../docs/purchasing/figma/REVISOES-ONDA-2.md); desenhos sem frame aprovados em 2026-12-18 |

> **Revisão 1 (2026-12-18) — Revisão 2 da Purchasing 02 aprovada:** o `PurchaseItemOut` do rascunho traz `category`, `stock`, `last_purchase`, `packages` como no §7.1 (Purchasing 02 §5, casos 67 a 75). Saem o aviso de "pendente" e o plano B dos fardos por `GET /inventory/items/{item_id}`; essa leitura continua só para a linha incluída pela sugestão e ainda não salva ([Purchasing 07](./SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) §8.4).
>
> **Gate:** verificação contra a pilha real **não verificada** até a Purchasing 02 (com a Revisão 2) estar implementada; até lá, API simulada.
>
> **Revisão 1 (2026-12-19) — implementada.** Desvios: (1) `DraftLine` ganhou `supplierName` (resumo sem esperar a lista de fornecedores); (2) `PurchaseLineRow` usa lista em grade (`li`) em vez de `BaseTable` com linha expandida; (3) o ramo de compra já feita do `PurchaseView` é provisório até a 08; (4) o aviso de descarte é lido pela `PurchasesView` (`history.state.notice`). **Não verificado:** navegador e pilha real. Testes de integração com `fixtures` em `purchase.fixtures.ts`.
>
> **Revisão 2 (2026-12-19):** `DraftLine.packages` aceita `null` (linha vinda da Sugestão, Purchasing 07): fardos lidos ao abrir a linha (`useItemPackages`). **Revisão 3 (2026-12-19):** o ramo "compra já foi feita" do `PurchaseView` monta `PurchaseReceive` (Purchasing 08); o texto provisório saiu. **Revisão 4 (2026-12-19, Purchasing 17):** linha com quantidade em branco mostra "0 {unidade}" em cinza (antes "Informe" em âmbar) e o campo aberto fica vazio com placeholder "0"; o rodapé de "Insumos da compra" diz "N com quantidade zerada" (âmbar, antes de "N sem preço, fora do total"), em todo rascunho; `PurchaseDraftEditor` aceita `seed` e `sourceList`; `usePurchaseDraftForm` e `useSavePurchaseDraft` ganharam a semente e `sourceListId` (primeiro `POST`).

## 1. Objetivo

Montar uma compra: **Nova compra** em `/compras/nova` e **rascunho** em `/compras/:purchaseId` (P-01, P-03, P-04). "Dados da compra" (nome, descrição) e "Insumos da compra": busca, uma linha por insumo (estoque, quantidade, fornecedor, estimativa), linha aberta para editar quantidade, unidade ou fardo e fornecedor (com preço de referência e subtotal) e total estimado. A barra no fim tem **Descartar rascunho**, **Salvar rascunho** e **Fazer compra** (P-05, Feita). Rascunho sem prazo (decisão 13).

## 2. Escopo

**Dentro:** rotas `compras-nova` e `compras-compra` (a `PurchaseView` escolhe pela situação: rascunho → editor; outras → tela da 08); nova compra local até o primeiro `POST`; rascunho gravado com `PATCH` (lista completa e `expected_updated_at`); busca de insumo (`item-options`), inclusão com fornecedor sugerido, linha resumida e aberta, troca de fornecedor (`GET /inventory/items/{item_id}/suppliers`), unidade ou fardo, remover, total e "N sem preço, fora do total"; Fazer compra (`confirm`), Descartar (`DELETE`), sair sem salvar, `PURCHASE_CHANGED`, erros por campo e linha; ponto de encaixe do cartão "Sugestão de Compras" (07) entre os dois cartões.

**Fora:** Sugestão (07); compra Feita, recebimento, encerramento (08, 09); reordenar linhas (a ordem é a de inclusão); telefone do vendedor no rascunho (só o nome, P3; `ItemSupplierOut` não traz); fornecedor de outro insumo, vínculo ou preço novo (é em Fornecedores).

## 3. Figma (resumo)

Frame **Pedidos 01 · Novo pedido** (`2112:1725`, 1280 px, lido em 2026-12-18). Spec: "Voltar para Compras"; título "Nova compra" + `PurchaseStatusBadge` "Rascunho"; subtítulo "CP-0043 · Criada por {nome} em {data} · Salva às {hora}" (antes de gravar: "Ainda não salva"); cartão "Dados da compra" (`BaseIconTile` `ClipboardList`; "Nome da compra" obrigatório; "Descrição" opcional com contador `N/500`); cartão "Sugestão de Compras" (só o lugar, 07); cartão "Insumos da compra" (`ShoppingCart`, chip "N insumos", busca "Buscar insumo por nome para adicionar à compra"); tabela INSUMO · ESTOQUE · QUANTIDADE · FORNECEDOR · ESTIMATIVA · ações; linha: nome, "SKU · categoria", estoque, quantidade ("8 kg"; "1 cx 6 L" com "= 6 L" embaixo), fornecedor ("Sem fornecedor" cinza), estimativa ("—" com selo "Sem preço"), abrir (`ChevronDown`) e lixeira; **linha aberta**: borda esquerda `primary-soft-border`, faixa "ESTOQUE · USO POR DIA · PREVISÃO DE ACABAR · ÚLTIMA COMPRA" (previsão urgente em vermelho; "R$ 5,20/kg · 09/12"), campos "QUANTIDADE *" (unidade dentro), "UNIDADE OU FARDO *", "FORNECEDOR" ("Hortifrúti São José — R$ 5,20/kg"), "Vendedor principal: {nome}" (**sem telefone**, P3), rodapé "PREÇO DE REFERÊNCIA R$ 5,20/kg · do fornecedor" e "SUBTOTAL"; rodapé da tabela "N insumos · (i) N sem preço, fora do total" e "Total estimado"; barra "Descartar rascunho" · "Alterações não salvas" · "Salvar rascunho" (secundário) · "Fazer compra" (primário, `CircleCheck`). **Diferenças (spec vence):** "compra" no lugar de "pedido"; hex soltos → tokens do `style.css`; "Descartar rascunho" como `BaseButton ghost` com `Trash2` (sem tom de perigo; o perigo fica no diálogo); sem o grupo "No pedido" (sobra de alternativas) nem o rodapé "RISTOAPP MANAGEMENT SYSTEM"; dados de exemplo só em testes.

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `route.ts` (`nova`, `:purchaseId`), `constants.ts`, `types.ts` (`Purchase`, `PurchaseItem`, `PurchaseItemOption`, `ItemSupplier`, `LineStock`, `DraftLine`, `PurchaseDraftValues` (`z.input`), `DraftSubmission`, `PurchaseFeedback {alert, stale, fields}`), `utils.ts` + `utils.test.ts` (casos 1 a 9), `service.ts` + `service.test.ts` (casos 10 a 14), `schemas/purchase.schema.ts` (detalhe, linha, opção); **criar** `schemas/item-supplier.schema.ts`, `schemas/purchase-draft-form.schema.ts` + `.test.ts` (casos 15 a 19), `composables/usePurchase.ts`, `usePurchaseDraftForm.ts` + `.test.ts` (20 a 24), `useSavePurchaseDraft.ts` + `.test.ts` (25 a 31), `usePurchaseItemOptions.ts`, `useItemSuppliers.ts`, `components/PurchaseDraftEditor.vue` + `.test.ts` (32 a 40), `PurchaseDataCard.vue`, `PurchaseItemsCard.vue`, `PurchaseItemSearchField.vue` + `.test.ts` (41 a 43), `PurchaseLineRow.vue` + `.test.ts` (44 a 49), `PurchaseDraftBar.vue`, `views/PurchaseView.vue` + `.test.ts` (50 a 54). `useLeaveGuard` e `useNotice` (Onda 1) são reaproveitados; README da feature ganha as linhas.

Base: `useLeaveGuard` libera a saída por marca interna (a troca de URL após o primeiro `POST` usa a mesma); `BaseDecimalInput` tem `places`, `suffix`, `alignEnd`; `UNITS_BY_BASE` de `movements/constants.ts` não pode ser importado (copiado, D10); `GET /inventory/items/{item_id}/suppliers` devolve `ItemSupplierOut` (`supplier` `id`/`name`/`is_active`, `primary_vendor_name`, `price` por unidade de exibição, `unit`; ativos primeiro).

## 5. Rota e navegação

Filhas de `compras`, `nova` antes de `:purchaseId`: `{ path: 'nova', name: PURCHASE_NEW_ROUTE_NAME, component: PurchaseView, meta.title: 'Nova compra' }` e `{ path: ':purchaseId', name: PURCHASE_ROUTE_NAME, component: PurchaseView, props: true, meta.title: 'Compra' }` (estático, Inventory 48 D5). Breadcrumb "Início › Compras › Nova compra" / "… › Compra". Após o primeiro `POST`: `router.replace({ name: PURCHASE_ROUTE_NAME, params: { purchaseId } })` sem perguntar (guarda liberado) e sem recarregar (o `PurchaseOut` vai ao cache). `<h1>` "Nova compra" no rascunho (gravado ou não); o nome fica no campo. Títulos da aba "Nova compra · RistoApp" e "Compra · RistoApp".

## 6. Contrato consumido

**6.1 Rotas**

| Chamada | Corpo / query | Resposta | Spec |
|---------|---------------|----------|------|
| `GET /purchasing/purchases/{purchase_id}` | — | `PurchaseOut` | Purchasing 02 §4.3 (+ Rev. 2) |
| `POST /purchasing/purchases` | `{ name, description?, items }` | `201 PurchaseOut`, `draft` | 02 §4.1 |
| `PATCH /purchasing/purchases/{purchase_id}` | `{ expected_updated_at, name?, description?, items? }` (lista completa) | `PurchaseOut` | 02 §4.4 |
| `POST .../{purchase_id}/confirm` | `{ expected_updated_at }` | `PurchaseOut`, `placed` | 02 §4.5 |
| `DELETE .../{purchase_id}` | — | `204` | 02 §4.9 |
| `GET /purchasing/purchases/item-options` | `search` (1 a 120; a tela manda de 2 em diante) | `list[PurchaseItemOptionOut]`, até 20 | 02 §4.7 |
| `GET /inventory/items/{item_id}/suppliers` | — | `list[ItemSupplierOut]`, até 20 | Inventory 53 §4 |

Linha do corpo (`PurchaseItemRequest`): `{ item_id, quantity (texto: "9", "2.500"), unit | package_id (exatamente um), supplier_id | null }`.

**6.2 Erros tratados (pelo `code`, `api-contract.md` §5.4; ler com `toApiError`, `_shared/2026-10-23`):** `VALIDATION_ERROR` 422 (`name`, `description`, `items`, `items.{i}.{campo}`) no campo ou linha; `ITEM_NOT_FOUND`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `ITEM_INACTIVE` (`items.{i}.item_id`) na linha aberta sob o nome do insumo; `UNIT_NOT_ALLOWED` (`items.{i}.unit`), `PACKAGE_NOT_FOUND`, `PACKAGE_INACTIVE` (`items.{i}.package_id`) sob "Unidade ou fardo"; `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` (`items.{i}.supplier_id`) sob "Fornecedor"; `PURCHASE_CHANGED` 409 → alerta com "Recarregar e descartar minhas alterações"; `PURCHASE_EMPTY` 409 → alerta com a mensagem da API ("Inclua ao menos um insumo antes de confirmar a compra."); `PURCHASE_NOT_DRAFT` 409 → recarrega (a tela troca para a da 08) e avisa "Esta compra já foi feita. Os insumos não podem mais ser alterados."; `PURCHASE_NOT_FOUND` 404 → "Compra não encontrada" (§9.1); `FORBIDDEN_ROLE` 403 → alerta; rede, 5xx, `INVALID_RESPONSE` → alerta geral, o digitado fica.

## 7. Schemas

- **7.1 `purchase.schema.ts` (acréscimos; espelham Purchasing 02 §5 e Rev. 2):** `referenceSourceSchema` (`supplier|last_purchase`), `suggestionSourceSchema` (`last_purchase|lowest_price|only_link`), `purchaseItemStatusSchema` (`pending|received|cancelled`); `lineStockSchema` (`balance`, `projected_balance | null`, `daily_consumption | null`, `coverage_days | null`; só rascunho); `lastPurchaseSchema` (`unit_price`, `date`; por unidade de exibição); `purchaseItemSchema`: `id`, `position`, `item` (`itemRefSchema`), `quantity`, `unit | null`, `package | null`, `quantity_display`, `supplier | null`, `reference_price | null`, `reference_source | null`, `estimated_total | null`, `status`, `cancelled_at | null`, `cancelled_by_name | null`, `cancel_reason | null`, e (só rascunho) `category | null`, `stock | null`, `last_purchase | null`, `packages | null` (fardos ativos); `purchaseSchema`: `id`, `code`, `name`, `description | null`, `status`, `receiving`, `created_at`, `created_by_name`, `updated_at` (token do PATCH e confirm), `placed_at`, `placed_by_name`, `completed_at`, `cancelled_at`, `cancelled_by_name`, `cancel_reason`, `estimated_total`, `items_without_price`, `items`, `orders` (`unknown[]`, tipado na 08; `[]` no rascunho); `purchaseItemOptionSchema`: `item`, `category`, `balance`, `packages`, `suggested_supplier | null`, `suggested_supplier_source | null`, `reference_price | null`, `reference_source | null`, `last_purchase_price | null`. Campos de recebimento entram na 08 (o `z.object` ignora chaves a mais).
- **7.2 `item-supplier.schema.ts`** (espelha `ItemSupplierOut`, Inventory 53 §5; schema próprio da feature): `supplier {id, name, is_active}`, `primary_vendor_name | null`, `unit`, `price | null`, `price_updated_at | null`, `price_source | null` (`manual|entry|reversal|base_unit_change`), `linked_at`. Fardos de linha sem `packages` (só a da sugestão): 07 §7.
- **7.3 `purchase-draft-form.schema.ts`:** `draftLineSchema`: `key` (id do insumo; um por compra), `item`, `category | null`, `quantity` (texto do `BaseDecimalInput`, `''` em branco), `measure` (`'unit:kg'` | `'package:<uuid>'`), `supplierId | null`, `referencePrice | null` (por unidade de exibição), `referenceSource | null`, `packages`, `stock | null`, `lastPurchase | null`, `lastPurchasePrice | null` (fallback sem preço do fornecedor); `purchaseDraftFormSchema`: `name` (trim, 2 a 120: "Informe o nome da compra, com 2 a 120 caracteres."), `description` (≤ 500: "Use no máximo 500 caracteres."), `lines` (≤ 100) com `superRefine` por linha: quantidade > 0 ("Informe a quantidade."), ≤ 3 casas, inteira em g, ml e fardo ("Use um número inteiro de {unidade}."). Erros em `lines.{i}.quantity` e `lines.{i}.measure`; tipado com `z.input`.
- **7.4 `types.ts` (acréscimos):** `Purchase`, `PurchaseItem`, `PurchaseItemOption`, `ItemSupplier`, `LineStock`, `DraftLine`, `PurchaseDraftValues` (`z.input`), `DraftSubmission`, `PurchaseFeedback {alert, stale, fields}`.

## 8. Dados

- **8.1 `constants.ts`:** `PURCHASE_ITEM_SEARCH_MIN_LENGTH = 2`, `PURCHASE_ITEM_OPTIONS_LIMIT = 20`, `PURCHASE_FORM_FIELD_ORDER = ['name','description','lines']`, `UNITS_BY_BASE` (cópia: kg/g, l/ml, un), `UNIT_RATIO_TO_BASE = { kg: '1000', g: '1', l: '1000', ml: '1', un: '1' }`, avisos `PURCHASE_NOT_DRAFT_NOTICE`, `PURCHASE_PLACED_NOTICE` ("Compra feita. Agora é só receber as entregas de cada fornecedor."), `PURCHASE_DISCARDED_NOTICE` ("Rascunho descartado."), `DRAFT_SAVED_NOTICE` ("Rascunho salvo.").
- **8.2 `service.ts`:** `getPurchase`, `createPurchase(body)`, `updatePurchase(id, body)`, `confirmPurchase(id, expectedUpdatedAt)`, `discardPurchase(id)` (204), `listPurchaseItemOptions(search)`, `listItemSuppliers(itemId)`.
- **8.3 `utils.ts` (puras):** `measureOf(line)`; `quantityDisplay(quantity, measure, item, packages)` (unidade de exibição, 3 casas); `estimateLine(quantityDisplay, referencePrice)` (2 casas, HALF_UP; `null` sem preço ou quantidade); `draftTotals(lines)` → `{ total, withoutPrice }`; `quantityText(line)` ("8 kg" | "1 cx 6 L" + "= 6 L"); `forecastText(stock, now)` ("~2 dias · 20/12"; `urgent` com cobertura < 7; `hoje + coverage_days`, texto de tela); `lastPurchaseText(lastPurchase, unit)` ("R$ 5,20/kg · 09/12" | "Sem compra"); `supplierOptionLabel(option)` ("Hortifrúti São José — R$ 5,20/kg" | "… — sem preço"); `referenceText(price, source, unit)` ("R$ 5,20/kg · do fornecedor" | "· da última compra"); `lineFromOption(option)` (quantidade `''`, unidade de exibição, fornecedor sugerido); `lineFromItem(item)`; `toItemsBody(lines)` (lista completa por ordem da tela); `toCreateBody(values)` e `toUpdateBody(values, baseline, updatedAt)` (só o que mudou além do token; `items` completa se linhas mudaram); `countDraftChanges(values, baseline)`; `toLineErrors(apiError)` (`items.3.supplier_id` → `lines.3.supplierId`). A estimativa da tela segue a regra da API (Purchasing 02 §6.2) só para mostrar antes de salvar; depois valem os valores do `PurchaseOut` (D5). Ao trocar fornecedor: preço = `ItemSupplier.price` e, sem preço ou sem fornecedor, `lastPurchasePrice`/`last_purchase.unit_price` (decisão 11, Purchasing 02 D6); sem nenhum, `null` e "Sem preço"; sem base de consumo, previsão "—".
- **8.4 `usePurchaseDraftForm(purchase)`:** dono de `name`, `description`, `lines` e da `baseline` (cópia por função própria, `_purchasing/learn/2026-12-18-vue-reactive-proxies-break-structuredclone.md`); `addLine(line)` (no fim; ignora insumo já na compra), `removeLine(key)`, `updateLine(key, patch)`, `openKey` (uma linha aberta; a nova abre), `isDirty`, `changeCount`, `reseed(purchase)`, `discard()`; expõe `addLine` à 07.
- **8.5 `useSavePurchaseDraft()`:** `save(values)`: sem `purchase` → `createPurchase` + `router.replace` (libera guarda); com → `updatePurchase` com `toUpdateBody` (nada mudou → não chama a API); sucesso: cache `purchasingKeys.purchase(id)`, `invalidate(purchasingKeys.all)`, `reseed`, `DRAFT_SAVED_NOTICE`. `place(values)`: confirma (§10); sujo → `save` e depois `confirmPurchase` com o `updated_at` novo; limpo → só `confirmPurchase`; sucesso: cache com a Feita (a `PurchaseView` troca de tela) e `PURCHASE_PLACED_NOTICE`. `discard()`: com `purchase`, `discardPurchase` e volta a `compras-lista` com `PURCHASE_DISCARDED_NOTICE` (`history.state`); sem, só volta. Erros pelo `code` em `feedback`: `fields` (`name`, `description`, `lines.{i}.{campo}`; a linha com erro abre), `stale` com `PURCHASE_CHANGED`; `PURCHASE_NOT_DRAFT` → `refetch` e aviso; `PURCHASE_NOT_FOUND` → não encontrada. `saving` desabilita os três botões.

## 9. Componentes

- **9.1 `PurchaseView.vue`** (`props: { purchaseId?: string }`): sem `purchaseId` → `PurchaseDraftEditor` com `purchase = null`; com → `usePurchase`: carregando = "Voltar para Compras" e `BaseSkeleton`; erro de carga = `BaseAlert danger` com "Tentar novamente"; `PURCHASE_NOT_FOUND` ou id inválido = `BaseEmptyState` "Compra não encontrada" · "Ela pode ter sido descartada ou não pertencer a esta empresa." · "Voltar para Compras"; `draft` → `PurchaseDraftEditor`; outra situação → tela da 08 (`PurchaseReceive`). Aviso flutuante (`useNotice`).
- **9.2 `PurchaseDraftEditor.vue`:** `<section aria-labelledby="purchase-title" class="mx-auto flex max-w-5xl flex-col gap-6 pb-4">`: "Voltar para Compras" (secundário, `ArrowLeft`, passa pelo guarda); cabeçalho (`h1` "Nova compra", `PurchaseStatusBadge`, subtítulo do §3); `BaseAlert danger live` com `feedback.alert` (com `stale`, botão "Recarregar e descartar minhas alterações": refaz o `GET`, `reseed`, limpa); `PurchaseDataCard`; slot `recommendations` (07); `PurchaseItemsCard`; `PurchaseDraftBar`; `useLeaveGuard(isDirty)` e os diálogos do §10.
- **9.3 `PurchaseDataCard.vue`:** `BaseCard` + `BaseSectionHeader` (`ClipboardList`, "Dados da compra"); "Nome da compra" (`required`, `BaseInput`, `maxlength` 120, `name="purchase-name"`) e "Descrição" (opcional, `BaseTextarea` 4 linhas, contador `N/500`); erros do formulário e do servidor no campo.
- **9.4 `PurchaseItemsCard.vue`:** `BaseSectionHeader` (`ShoppingCart`, "Insumos da compra", `BaseBadge` "N insumos") + `PurchaseItemSearchField`; `BaseTable` com INSUMO · ESTOQUE · QUANTIDADE · FORNECEDOR · ESTIMATIVA (à direita) · ações (rótulo só para leitor de tela), linha aberta com a faixa expandida da UI-16 (`row-expanded`, slot `expanded`; células e faixa do `PurchaseLineRow`; ver Revisão 1 do desvio de implementação); vazio = `BaseEmptyState` compacto "Nenhum insumo na compra" · "Busque um insumo acima ou inclua uma sugestão."; rodapé (`bg-surface-subtle`): "N insumos" e, quando há, `Info` + "N sem preço, fora do total" (`amber`) (Rev. 4: "N com quantidade zerada" antes), à direita "Total estimado" e valor (`formatMoney`, `text-xl font-bold`); com 100 linhas a busca fica desabilitada ("Limite de 100 insumos por compra.").
- **9.5 `PurchaseItemSearchField.vue`:** `BaseCombobox` (`Search`, placeholder "Buscar insumo por nome para adicionar à compra", `aria-label` "Buscar insumo", mínimo 2 caracteres, atraso 300 ms); opção = nome + "SKU · categoria · estoque {saldo} {unidade}"; insumo já na compra desabilitado com " · Já na compra"; sem resultado "Nenhum insumo encontrado. Semi-preparados não entram em compras."; `select(option)` → `addLine(lineFromOption(option))` com quantidade em branco, unidade de exibição, fornecedor sugerido, linha aberta e foco em "Quantidade" (em até 2 toques, V2 §12).
- **9.6 `PurchaseLineRow.vue`** (props `line`, `open`, `errors`, `phone`; emite `toggle`, `remove`, `update`): **resumida:** nome (negrito) e "SKU · categoria"; ESTOQUE (`projected_balance` com unidade; sem base `balance`; sem `stock` "—"); QUANTIDADE (`quantityText`; em branco, ver Rev. 4); FORNECEDOR (nome ou "Sem fornecedor" cinza); ESTIMATIVA (`formatMoney` ou "—" com `BaseBadge amber` "Sem preço"); `BaseIconButton` abrir/fechar (`ChevronDown`/`ChevronUp`) e remover (`Trash2`, "Remover {insumo}"; sem confirmação, D9); linha com erro: borda esquerda `danger` e abre sozinha. **Aberta** (borda `primary-soft-border`): (1) faixa `bg-surface-subtle` com ESTOQUE · USO POR DIA ("1,7 kg/dia") · PREVISÃO DE ACABAR (`forecastText`, `text-danger-text` se urgente) · ÚLTIMA COMPRA (`lastPurchaseText`); sem `stock` a faixa não aparece; (2) **Quantidade** (`BaseDecimalInput`, `places` 3 — 0 em g, ml, un e fardo —, `suffix` unidade ou fardo, `required`), **Unidade ou fardo** (`BaseSelect`: `UNITS_BY_BASE[item.base_unit]` e fardos ativos "1 cx 6 L"; `required`), **Fornecedor** (`BaseSelect` com "Sem fornecedor" e vínculos **ativos** de `useItemSuppliers(item.id)` carregados ao abrir, rótulo `supplierOptionLabel`; carregando: mostra o atual e desabilita; erro: o atual, "Não foi possível carregar os fornecedores." e "Tentar novamente"); "Vendedor principal: {nome}" (`User`) quando há; (3) rodapé "PREÇO DE REFERÊNCIA" (`referenceText` ou "Sem preço") e "SUBTOTAL" (`formatMoney` ou "—"). Celular: resumida vira cartão; aberta empilha em largura total.
- **9.7 `PurchaseDraftBar.vue`:** cartão `sticky bottom-4 z-10` com sombra no fim do conteúdo (como `SupplierSaveBar`); props `changeCount`, `saving`, `saved`, `hasLines`; emite `discard`, `save`, `place`. Gravado sem alterações: "Descartar rascunho" (`ghost`, `Trash2`) · "Nenhuma alteração para salvar" · "Salvar rascunho" (secundário, **desabilitado**) e "Fazer compra" (primário, `CircleCheck`; desabilitado sem linhas). Com alterações: "Alterações não salvas" (`aria-live="polite"`) e botões ativos. Nunca salva: "Descartar" · "Ainda não salva". Salvando: botão clicado com `loading`, os três desabilitados. Celular: largura total, empilhados, primário primeiro.

## 10. Ações e erros

| Ação | Confirmação (`BaseConfirmDialog`) |
|------|-----------------------------------|
| Fazer compra | `neutral`: "Fazer a compra?" · "Depois de feita, os insumos, as quantidades e os fornecedores não mudam mais. A compra passa a aguardar as entregas." · "Fazer compra" / "Continuar editando" |
| Descartar rascunho (gravado) | `danger`: "Descartar o rascunho?" · "O rascunho {CP-0043} é apagado e não pode ser recuperado." · "Descartar rascunho" / "Continuar editando" |
| Descartar (nunca salva) | Sem diálogo; volta à lista; o guarda de saída pergunta se houver algo digitado |
| Sair com alterações | `neutral`: "Sair sem salvar?" · "Há alterações desta compra que ainda não foram salvas. Se sair agora, elas serão perdidas." · "Sair sem salvar" / "Continuar editando" |

Validação local antes da API (`purchaseDraftFormSchema`): nome, descrição e, por linha, quantidade e medida; o erro abre a linha e foca o primeiro campo (ordem `PURCHASE_FORM_FIELD_ORDER` e das linhas); erro do servidor some ao editar o campo. Erros da API: §6.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | `/compras/nova` é local; o rascunho nasce no primeiro "Salvar rascunho" ou "Fazer compra" (sem rascunho órfão; o `POST` exige nome) |
| D2 | Salvar explícito, com guarda de saída, sem salvamento automático; `PATCH` com lista completa e token (Purchasing 02 D1, D2) |
| D3 | "Fazer compra" pergunta antes (o "Feito" congela as linhas, T-02, sem volta) |
| D4 | Uma `PurchaseView` para `nova` e `:purchaseId`, que escolhe a tela pela situação (a URL não muda quando a compra muda de situação) |
| D5 | A tela estima subtotal e total enquanto edita; depois de salvar valem os valores da API (regra da Purchasing 02 §6.2) |
| D6 | Fornecedores da linha pela rota da Inventory 53, ativos, carregados ao abrir a linha (evita N leituras) |
| D7 | Sem telefone do vendedor no rascunho (P3) |
| D8 | Linha incluída entra com quantidade em branco e aberta; em branco bloqueia salvar (a API exige `quantity > 0`; Purchasing 03 Rev. 1) |
| D9 | Remover linha sem confirmação (nada gravado até salvar; descartar e guarda cobrem o erro) |
| D10 | Unidades copiadas de `movements/constants.ts` (uma feature não importa outra) |
| D11 | O ramo "não rascunho" da `PurchaseView` foi provisório até a 08 (a série só vira PR no fim) |

## 12. Ajustes em outras specs e docs (ao concluir)

`docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; `specs/purchasing/README.md` (situação); `features/purchasing/README.md` (arquivos novos).

## 13. Critérios de aceite

- [x] "Nova compra" abre `/compras/nova` sem gravar nada; o primeiro "Salvar rascunho" grava e troca a URL para `/compras/:id`.
- [x] O rascunho reabre com nome, descrição, linhas, estimativas, total e "N sem preço, fora do total", como o frame 01.
- [x] Buscar e incluir um insumo em até 2 toques; insumo já na compra aparece "Já na compra"; semi-preparado não aparece.
- [x] A linha aberta mostra estoque, uso por dia, previsão e última compra (Revisão 2), e edita quantidade, unidade ou fardo e fornecedor, com preço de referência e subtotal.
- [x] Salvar manda a lista completa com `expected_updated_at`; sem mudança, não chama a API.
- [x] "Fazer compra" pergunta, salva o que estiver sujo e confirma; a mesma URL passa a mostrar a compra Feita.
- [x] "Descartar rascunho" pergunta e apaga; volta à lista com o aviso.
- [x] Erros por campo e por linha (§6.2), `PURCHASE_CHANGED` com recarregar, `PURCHASE_EMPTY`, `PURCHASE_NOT_DRAFT`, `PURCHASE_NOT_FOUND`.
- [x] Sair com alterações pergunta (rota e fechamento da aba).
- [x] Em 390 px as linhas viram cartões e a barra empilha, sem rolagem horizontal.
- [x] README da feature atualizado; `check_harness` sem achados; `npm run test`, `vue-tsc -p tsconfig.app.json` e `lint` passam.
- [x] Verificação no navegador contra o frame `2112:1725` em 1280, 768 e 390 px com a API simulada; pilha real **não verificada** até a Purchasing 02 com a Revisão 2.

## 14. Casos de teste

**`utils.test.ts`**
1. `quantityDisplay`: 2 kg em insumo `g`; 3 caixas de 12 un; 1 cx de 6000 ml em insumo exibido em L → "6.000".
2. `estimateLine`: 0,333 kg × R$ 10,0001 arredonda `HALF_UP` em 2 casas; sem preço → `null`; sem quantidade → `null`.
3. `draftTotals`: soma só as linhas com preço e conta as sem preço.
4. `quantityText`: "8 kg"; "1 cx 6 L" com "= 6 L"; "2 bandejas" com "= 60 un".
5. `forecastText`: cobertura 2,0 → "~2 dias · {hoje+2}", urgente; 9,5 → não urgente; sem base → `null`.
6. `supplierOptionLabel` e `referenceText` com e sem preço, de fornecedor e de última compra.
7. `toItemsBody`: medida por unidade e por fardo; "Sem fornecedor" → `supplier_id: null`; quantidade em texto.
8. `toUpdateBody`: só o token quando nada mudou; `items` completo quando uma linha mudou; `description: null` quando apagada.
9. `toLineErrors`: `items.2.supplier_id` → `lines.2.supplierId`; `items.0.package_id` → `lines.0.measure`.

**`service.test.ts`**
10. `getPurchase` lê um rascunho com `stock`, `last_purchase`, `packages` e `category`, e uma compra Feita com esses campos nulos.
11. `createPurchase` e `updatePurchase` mandam o corpo do §6.1.
12. `confirmPurchase` manda `expected_updated_at`; `discardPurchase` aceita `204`.
13. `listPurchaseItemOptions` manda `search`; `listItemSuppliers` lê `/inventory/items/{id}/suppliers`.
14. Resposta fora do contrato (código `PD-0001`, campo faltando) → erro de validação.

**`schemas/purchase-draft-form.schema.test.ts`**
15. Nome com 1 e 121 caracteres, só espaços → erro no `name`.
16. Descrição com 501 → erro.
17. Linha com quantidade em branco ou 0 → "Informe a quantidade." em `lines.{i}.quantity`.
18. 1,5 em `g` e 1,5 caixa → "Use um número inteiro de …"; 1,5 kg passa.
19. 101 linhas → erro em `lines`.

**`composables/usePurchaseDraftForm.test.ts`**
20. `addLine` inclui no fim e abre a linha; o mesmo insumo de novo é ignorado.
21. `removeLine`, `updateLine` e `changeCount` (nome, uma linha nova, uma alterada, uma removida = 4).
22. `discard` volta à `baseline`; `reseed` troca a `baseline` e zera as alterações.
23. Trocar o fornecedor atualiza o preço de referência pelo do fornecedor; "Sem fornecedor" usa o da última compra; sem nenhum, `null`.
24. `baseline` com valores reativos não quebra a cópia.

**`composables/useSavePurchaseDraft.test.ts`**
25. Primeira gravação: `POST` e `router.replace` para `compras-compra` sem abrir o "Sair sem salvar?".
26. Rascunho limpo: "Salvar" não chama a API; sujo: `PATCH` com token e lista completa.
27. Fazer compra sujo: `PATCH` e depois `confirm` com o `updated_at` novo; limpo: só `confirm`.
28. `VALIDATION_ERROR` com `field=items.1.quantity` e `SUPPLIER_NOT_LINKED` com `items.0.supplier_id` viram erros nas linhas.
29. `PURCHASE_CHANGED` → `stale`; recarregar refaz o `GET` e zera o feedback.
30. `PURCHASE_NOT_DRAFT` → `refetch` e aviso; `PURCHASE_EMPTY` → alerta com a mensagem da API.
31. Descartar: `DELETE` e volta à lista com o aviso; nunca salva: volta sem chamar a API.

**`components/PurchaseDraftEditor.test.ts`**
32. Nova compra: h1 "Nova compra", selo "Rascunho", "Ainda não salva", cartões vazios e barra com "Descartar".
33. Rascunho gravado: subtítulo "CP-0043 · Criada por … · Salva às …", linhas e total como o frame.
34. Editar o nome mostra "Alterações não salvas" e habilita "Salvar rascunho".
35. Nome em branco ao salvar: erro no campo e foco nele, sem chamar a API.
36. Linha com quantidade em branco ao salvar: a linha abre com o erro.
37. "Fazer compra" abre a confirmação; confirmar chama o `confirm`; cancelar não chama nada.
38. "Descartar rascunho" abre a confirmação com o código.
39. `PURCHASE_CHANGED` mostra o alerta com "Recarregar e descartar minhas alterações".
40. Sair com alterações abre "Sair sem salvar?".

**`components/PurchaseItemSearchField.test.ts`**
41. Com 1 caractere não busca; com 2 busca (relógio simulado).
42. Opção já na compra aparece desabilitada com "Já na compra".
43. Sem resultado mostra "Nenhum insumo encontrado. Semi-preparados não entram em compras."

**`components/PurchaseLineRow.test.ts`**
44. Resumida: nome, "SKU · categoria", estoque, quantidade, fornecedor e estimativa; sem preço, "—" e "Sem preço".
45. Aberta: faixa de estoque com "Previsão de acabar" urgente em vermelho; sem `stock`, sem a faixa.
46. Select de unidade: kg e g para insumo `g`, mais os fardos ativas.
47. Select de fornecedor: "Sem fornecedor" e só os ativos, com o preço no rótulo; "Vendedor principal: {nome}".
48. Erro de linha: borda de erro e a mensagem sob o campo certo.
49. Remover emite `remove`; abrir/fechar com os rótulos acessíveis.

**`views/PurchaseView.test.ts`**
50. `nova` monta o editor sem chamar `GET`.
51. `:purchaseId` de rascunho monta o editor; carregando mostra o esqueleto.
52. `PURCHASE_NOT_FOUND` mostra "Compra não encontrada" e "Voltar para Compras".
53. Erro de rede mostra "Tentar novamente", que refaz o `GET`.
54. Compra Feita mostra o ramo da Purchasing 08 (até ela: "Esta compra já foi feita.").
