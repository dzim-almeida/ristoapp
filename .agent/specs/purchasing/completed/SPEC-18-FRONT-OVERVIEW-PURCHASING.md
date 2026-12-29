# Purchasing 18 — Visão Geral de Compras: cartões, filtros, atalhos e menu ⋯ por linha (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (a lista `/compras`, **estendida**, não duplicada); [Purchasing 09](./SPEC-09-FRONT-PURCHASE-CLOSING-PURCHASING.md) (`CancelPurchaseDialog`, `usePurchaseActions`); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (rotas de Fornecedores e das listas, `source_list`); [Purchasing 15](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (a rota "Listas de compra"); backend [Purchasing 12](./SPEC-12-OVERVIEW-PURCHASING.md) (filtros e `GET /purchases/summary`) e [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (`source_list` na linha) |
| Bloqueia     | Purchasing 19 (o item "Análise de preços" do menu ⋯ abre a vista da 19) |
| Referência   | [Acordo](../../../docs/purchasing/ACORDO.md) decisões 3, 12, 16 e 20; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) V-01 a V-03; decisão 6 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); Purchasing 05 **Revisão 1** (o menu ⋯ substitui o "Sem menu ⋮ na linha"). Frame **Visão Geral 01 · Compras** (`2149:2261`). **Sem frame:** menu ⋯ das situações que não são Feita, estados dos cartões, período inválido, celular |

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar" (§9.6 e itens marcados); o que o usuário pedir diferente na verificação visual entra como Revisão.
>
> **Revisão 1 (2026-12-19, usuário):** cartões com ícone colorido (valor verde, aguardando recebimento âmbar, os outros cinza) e rótulos "Valor de compras no mês" e "Compras concluídas" (só o rótulo: o número segue `placed_count`); o filtro de período segue o de Movimentações: seletor Todo o período / Hoje / Últimos 7 dias / Este mês / Personalizado, com o calendário só em "Personalizado" (`?periodo=`, e `de`/`ate` juntos no personalizado). **Substitui o seletor de datas solto do §7.2 e do §9.2 (`BaseDateRangePicker` direto).**
>
> **Gate (original):** não verificada contra a pilha real até a Purchasing 12 (e a 11 para a origem na linha) estarem implementadas; até lá, `axios-mock-adapter` e API simulada (o critério de aceite final registra a verificação com a pilha real).
>
> **Q-F3 respondida (usuário, 2026-12-19): cartões sem legenda e sem atalhos (B), como o frame.** Alternativas descartadas: A (legenda e atalho pelos textos aprovados do `LINKS.md`: "dezembro de 2026", "entregas recebidas em dezembro", "Ver compras feitas", "Ver rascunhos") e C (cartão inteiro como link; `BaseStatCard` não é link). Consequência: a tela não usa `month` do resumo.

## 1. Objetivo

Completar a **Visão Geral** de Compras (decisão 20) sobre a lista `/compras`: quatro **cartões** do mês (valor comprado, compras do mês, aguardando recebimento, rascunhos abertos), filtros de **período** e **fornecedor**, botões **"Listas de compra"** e **"Fornecedores"** no cabeçalho (V-03), a **origem** da compra na linha ("CP-0047 · da lista {nome}") e um **menu ⋯ por linha** com as ações de cada situação.

## 2. Escopo

**Dentro:** cabeçalho "Listas de compra", "Fornecedores" e "Nova compra"; cartões (`GET /purchases/summary`), só rótulo e valor, com carregando e erro sem travar a lista; filtros de período (`BaseDateRangePicker`, ver Rev. 1) e fornecedor (`BaseSelect`) na aba Compras, na URL, combinados com situação, busca e página; origem da lista abaixo do nome; coluna de ações com o menu ⋯ (`PurchaseRowMenu`) nas duas abas; ações do menu: abrir, receber entrega, análise de preços (navegam), **descartar rascunho** e **cancelar compra** (na lista, com os diálogos e regras existentes).

**Fora:** outro mês nos cartões, gráficos, séries (Purchasing 12 §2); período e fornecedor na aba Rascunhos (D4); concluir compra, corrigir valor e cancelar recebimento pelo menu (ficam na compra, 09); busca de fornecedor dentro do filtro com mais de 100 fornecedores (D5).

## 3. Figma (resumo)

Frame **Visão Geral 01 · Compras** (`2149:2261`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy): **comparação visual não verificada contra o frame**. O usuário reordenou os cartões e pôs as abas acima ("o frame vale como está", decisão 6). Breadcrumb "Início › Compras"; `h1` "Compras", subtítulo "Monte compras, acompanhe as entregas de cada fornecedor e receba no estoque."; botões "Listas de compra" (secundário, ícone de lista), "Fornecedores" (secundário, `Building`), "Nova compra" (primário, `Plus`); abas `BaseSegmentedControl` "Compras · Rascunhos" **acima** dos cartões (ordem: abas, cartões, cartão da lista); `BaseStatCard` × 4 (ícone, rótulo, valor, **sem legenda nem atalho**): "Valor comprado no mês" R$ 18.450,80, "Compras do mês" 14, "Aguardando recebimento" 3, "Rascunhos abertos" 2; filtros: busca "Buscar por nome ou código (CP-0042)", "Todas as situações", período (calendário), "Todos os fornecedores" (o período começa **vazio**, "Todo o período", D3); colunas COMPRA · FORNECEDORES · INSUMOS · TOTAL ESTIMADO · DATA · SITUAÇÃO · (ações); célula Compra "Nome" + "CP-0047 · da lista Hortifrúti da semana" ou "CP-0046" (`source_list`); `BaseIconButton` "Ações da compra" (`EllipsisVertical`) em toda linha; menu da Feita: "Abrir compra" (`Eye`), "Receber entrega" (`Truck`), divisória, "Cancelar compra" (`X`); rodapé `BaseTableFooter` "Exibindo 1 a 6 de 14 compras". **Diferenças:** coluna Data segue "Feita em 19/12/2026" (`purchaseDateText`, D6); `AppHeader` existente.

**3.1 Campo × API:** cartões = `PurchasesSummaryOut.purchased_total`, `placed_count`, `awaiting_receipt_count`, `draft_count` (`month` existe, mas **não aparece**, Q-F3 B); "da lista {nome}" = `PurchaseListOut.source_list.name`; período e fornecedor = `date_from`, `date_to`, `supplier_id` em `GET /purchases` (Purchasing 12); opções do fornecedor = `GET /inventory/suppliers` (`SupplierListOut`: `id`, `name`, `is_active`; até 100 por página); menu por situação = `status`, `receiving` ("Cancelar compra" desabilitado com `receiving`, D7).

## 4. Arquivos afetados

`frontend/src/features/purchasing/`: **alterar** `constants.ts` (§8.1), `types.ts` (`PurchaseFilters` com período e fornecedor; `PurchasesSummary`), `utils.ts` + `utils.test.ts` (casos 1 a 4), `service.ts` + `service.test.ts` (5 a 7), `schemas/purchase.schema.ts` (`purchasesSummarySchema`), `schemas/purchase-filters.schema.ts` + `.test.ts` (8 a 11), `composables/usePurchaseFilters.ts` (`setPeriod`, `setSupplier`; `clear` zera os dois), `components/PurchaseFilters.vue` (período e fornecedor na aba Compras), `PurchasesTable.vue` + `.test.ts` (21, 22), `views/PurchasesView.vue` + `.test.ts` (23 a 30); **criar** `composables/usePurchasesSummary.ts`, `useSupplierOptions.ts`, `usePurchaseRowActions.ts`, `components/PurchasesSummaryCards.vue` + `.test.ts` (12 a 15), `PurchaseRowMenu.vue` + `.test.ts` (16 a 20). README da feature ganha as linhas; `CancelPurchaseDialog.vue` (09) é reaproveitado.

Base: `BaseStatCard` tem `label`, `value`, `icon`, `loading`, `caption` e slot `caption`, sem link; `BaseDateRangePicker` recebe `{ start, end }` em `YYYY-MM-DD`, `max`, `label`, `placeholder`; o menu por linha da Contagem (`RoutineRowMenu.vue`) é o precedente de `BaseDropdownMenu` + `BaseIconButton` `EllipsisVertical`; `cancelPurchase(id, reason)` e `discardPurchase(id)` não pedem token; `usePurchaseActions(purchaseId, announce)` faz o cancelamento com os erros da 09; `receiving` = "Feita com algum insumo recebido", o mesmo que bloqueia o cancelamento (`PURCHASE_HAS_RECEIPTS`); a API limita `page_size` a 100.

## 5. Rota e navegação

Sem rota nova: `/compras` (`compras-lista`) ganha `de`, `ate` (`YYYY-MM-DD`) e `fornecedor` (UUID), só na aba Compras (Rev. 1: `periodo`). "Listas de compra" → `PURCHASE_LISTS_ROUTE_NAME`; "Fornecedores" → `SUPPLIERS_ROUTE_NAME` (14). Menu ⋯: "Abrir compra" e "Receber entrega" → `PURCHASE_ROUTE_NAME`; "Análise de preços" → `PURCHASE_ROUTE_NAME` com `query: { vista: 'analise' }` (a vista é da 19; antes dela abre a compra Concluída normalmente). Sem atalhos nos cartões (Q-F3 B).

## 6. Contrato consumido

`GET /purchasing/purchases` (os da 05 + `date_from?`, `date_to?`, `supplier_id?`) → `PaginatedResponse[PurchaseListOut]` com `source_list` (erros `VALIDATION_ERROR` com `field=date_to`, `FORBIDDEN_ROLE`, rede, 5xx, `INVALID_RESPONSE`); `GET /purchasing/purchases/summary` → `PurchasesSummaryOut` (mesmos erros, no próprio cartão); `GET /inventory/suppliers` (`page=1`, `page_size=100`) → `PaginatedResponse[SupplierListOut]` (erro: o filtro de fornecedor fica desabilitado com "Não foi possível carregar os fornecedores.", proposta); `DELETE /purchasing/purchases/{id}` → `204` (`PURCHASE_NOT_DRAFT`, `PURCHASE_NOT_FOUND`); `POST .../{id}/cancel` (`reason`) → `PurchaseOut` (erros da 09: `PURCHASE_HAS_RECEIPTS`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_FOUND`, `VALIDATION_ERROR` no motivo). O período é da **data da compra** (`placed_at`); no rascunho, da criação (Purchasing 12 §4.1); fornecedor de outra empresa: lista vazia (12 D7).

## 7. Schemas

- **7.1 `purchasesSummarySchema`** (em `purchase.schema.ts`): `month` (`z.iso.date()`, primeiro dia do mês, São Paulo), `placed_count`, `purchased_total` (`decimalText`, R$, 2 casas), `awaiting_receipt_count`, `draft_count` (inteiros ≥ 0); `supplierOptionSchema`: `id`, `name`, `is_active` (de `SupplierListOut`).
- **7.2 `purchase-filters.schema.ts` (acréscimos):** `de` e `ate` (`z.iso.date()`, `.catch(undefined)`), `fornecedor` (`z.uuid()`, `.catch(undefined)`); `readPurchaseQuery`: `ate` antes de `de` descarta os dois (período impossível = sem período); só na aba Compras; `toPurchaseParams`: `date_from`, `date_to`, `supplier_id` só quando definidos e só na aba Compras.
- **7.3 `types.ts`:** `PurchaseFilters` ganha `period: { start: string | null; end: string | null }` e `supplierId: string | null`; `PurchasesSummary`, `SupplierOption` (`z.infer`); `PurchaseRowAction = 'open' | 'receive' | 'analysis' | 'discard' | 'cancel'`.

## 8. Dados

- **8.1 `constants.ts`:** `SUPPLIER_OPTIONS_PAGE_SIZE = 100` (máximo da API, D5); `SUMMARY_STALE_MS = 60_000`; `PURCHASE_ROW_ACTION_LABELS` (`open` "Abrir compra", `receive` "Receber entrega", `analysis` "Análise de preços", `discard` "Descartar rascunho", `cancel` "Cancelar compra"); `SUMMARY_ERROR_TEXT = 'Não foi possível carregar os números do mês.'` (proposta); `purchasingKeys` ganha `purchasesSummary()` e `supplierOptions()`.
- **8.2 `service.ts`:** `listPurchases(filters)` manda também `date_from`, `date_to`, `supplier_id`; `getPurchasesSummary()` (`GET /purchasing/purchases/summary`); `supplierService.listSupplierOptions()` → `{ options, total }` (`GET /inventory/suppliers?page=1&page_size=100`, todas as situações, por nome).
- **8.3 `utils.ts` (puras):** `sourceListText(entry)` ("CP-0047 · da lista Hortifrúti da semana" | "CP-0046"); `rowActions(entry)` → `{ action, disabled, hint }[]` (rascunho: open, discard; Feita: open, receive, cancel (desabilitado com `receiving`, hint `CANCEL_PURCHASE_BLOCKED_HINT`); Concluída: open, analysis; Cancelada: open); `supplierOptionText(option)` ("Ceasa Central" | "Ceasa Central (inativo)").
- **8.4 Composables:** `usePurchasesSummary()` (`purchasingKeys.purchasesSummary()`, `staleTime: SUMMARY_STALE_MS`; toda escrita de Compras já invalida `purchasingKeys.all`); `useSupplierOptions()` (`staleTime` 5 min); `usePurchaseRowActions(announce)`: guarda a linha e abre o diálogo certo; `discard(entry)` chama `discardPurchase` (sucesso: "Rascunho descartado.", invalida `purchasingKeys.all`; `PURCHASE_NOT_DRAFT`: aviso `danger` "Esta compra já foi feita." e relê; `PURCHASE_NOT_FOUND`: "Este rascunho já tinha sido descartado." e relê, proposta); `cancel` usa `usePurchaseActions(purchaseId)` da 09 com o id da linha (mesmo diálogo e erros; sucesso: "Compra cancelada." e relê).

## 9. Componentes

- **9.1 `PurchasesView.vue`:** cabeçalho → abas (`BaseSegmentedControl`, saem do `PurchaseFilters`) → `PurchasesSummaryCards` → cartão da lista (`PurchaseFilters` sem abas, `PurchasesTable`, `BaseTableFooter`); ações (`flex-wrap`, `w-full sm:w-auto`): "Listas de compra" (secundário, `ListChecks`), "Fornecedores" (secundário, `Building2`), "Nova compra" (primário, `Plus`); monta `CancelPurchaseDialog`, o `BaseConfirmDialog` de descarte e o aviso flutuante (`useNotice`).
- **9.2 `PurchaseFilters.vue`:** na aba Compras, depois da busca e da situação: `BaseDateRangePicker` (`label` "Filtrar por período", `placeholder` "Todo o período", `max` hoje, `md:w-64`; escolher volta à página 1; **Rev. 1: seletor de períodos como o de Movimentações**) e `BaseSelect` (`label` "Filtrar por fornecedor", "Todos os fornecedores" + `supplierOptionText`, `highlighted` com um escolhido, `md:w-56`); fornecedor da URL fora das opções carregadas: opção extra "Fornecedor selecionado" (D5); na aba Rascunhos, só a busca; "Limpar filtros" zera busca, situação, período e fornecedor.
- **9.3 `PurchasesSummaryCards.vue`:** grade `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4`, nesta ordem: Valor comprado no mês (`formatMoney(purchased_total)`, `Banknote`), Compras do mês (`placed_count`, `ShoppingCart`), Aguardando recebimento (`awaiting_receipt_count`, `Truck`), Rascunhos abertos (`draft_count`, `FileText`); sem `caption` nem link (Q-F3 B); carregando: `loading` nos quatro; erro (proposta): "—" nos quatro e, abaixo, `SUMMARY_ERROR_TEXT` + `ghost sm` "Tentar novamente" (a lista segue); zeros no começo do mês: "R$ 0,00" e "0"; aparecem nas duas abas.
- **9.4 `PurchaseRowMenu.vue`** (prop `purchase`; emite `discard`, `cancel`): `BaseDropdownMenu align="end"`, gatilho `BaseIconButton EllipsisVertical` `label` "Ações da compra {código}". Feita (e Recebendo): "Abrir compra" (`Eye`) · "Receber entrega" (`Truck`) · divisória · "Cancelar compra" (`X`) — **desenhado**; Rascunho: "Abrir compra" · divisória · "Descartar rascunho" (`Trash2`) — proposta; Concluída: "Abrir compra" · "Análise de preços" (`ChartColumn`) — proposta; Cancelada: "Abrir compra" — proposta. Feita com `receiving`: "Cancelar compra" desabilitado com "Cancele os recebimentos antes de cancelar a compra." (09). "Abrir compra", "Receber entrega" e "Análise de preços" são links (`RouterLink`); "Receber entrega" abre a compra (recebimento da 08).
- **9.5 `PurchasesTable.vue`:** célula COMPRA com `sourceListText` abaixo do nome, em cinza (`truncate`, `title` com o texto inteiro); coluna nova à direita sem título visível (`<span class="sr-only">Ações</span>`) com `PurchaseRowMenu` nas duas abas; celular: ⋯ no canto do cartão ao lado do selo; o link do nome continua.
- **9.6 Estados sem frame (proposta, a aprovar):** cartões carregando = `BaseStatCard loading`; cartões com erro = §acima; período sem resultado = "Nenhuma compra encontrada" (05) com "Ajuste a busca, a situação, o período ou o fornecedor." e "Limpar filtros"; período inválido vindo da URL (`ate` antes de `de`) = ignorado (a lista abre sem período; `VALIDATION_ERROR` da API, se vier, cai no erro com a mensagem do servidor); fornecedores sem carregar = select desabilitado com "Não foi possível carregar os fornecedores." no `title` e para leitores de tela; descartando/cancelando = diálogo com `loading` e menu da linha desabilitado; celular = cabeçalho com três botões em coluna, cartões em uma coluna (`sm`: duas), filtros empilhados, linhas em cartões com ⋯.

## 10. Ações e erros

| Ação | Código | Tela |
|------|--------|------|
| Descartar rascunho (diálogo "Descartar o rascunho?" · "O rascunho {nome} ({código}) será apagado. O código não volta." (proposta) · "Descartar rascunho" / "Continuar") | — | "Rascunho descartado."; lista e cartões releem |
| | `PURCHASE_NOT_DRAFT` | Aviso `danger` "Esta compra já foi feita."; relê |
| | `PURCHASE_NOT_FOUND` | "Este rascunho já tinha sido descartado."; relê |
| Cancelar compra (`CancelPurchaseDialog`, motivo 10 a 500) | — | "Compra cancelada."; relê |
| | `PURCHASE_HAS_RECEIPTS`, `PURCHASE_ALREADY_CANCELLED`, `PURCHASE_NOT_FOUND` | Como na 09 (`toActionFeedback`): no diálogo ou aviso e releitura |
| Lista | `VALIDATION_ERROR` (`date_to`), rede, 5xx | Erro da lista com a mensagem e "Tentar novamente" |
| Cartões | rede, 5xx | Estado de erro dos cartões |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A Visão Geral é a lista `/compras` estendida (decisão 6 do design; Purchasing 12 D1) |
| D2 | Abas acima dos cartões; cartões nas duas abas, só rótulo e valor (frame "vale como está"; Q-F3 B) |
| D3 | Período começa vazio ("Todo o período"): começar no mês esconderia compras antigas ainda abertas |
| D4 | Período e fornecedor só na aba Compras (nos rascunhos bastam a busca e "Atualizado em", Purchasing 05 D3) |
| D5 | Fornecedor num `BaseSelect` com até 100 fornecedores, inativos "(inativo)"; o da URL fora da lista aparece como "Fornecedor selecionado" (busca paginada seria outra spec) |
| D6 | A coluna Data continua "Feita em …" (texto da 05; o período filtra pela data da compra) |
| D7 | "Cancelar compra" desabilitado na linha com `receiving`, com dica visível (a API recusa, `PURCHASE_HAS_RECEIPTS`; dica da 09) |
| D8 | Descartar e cancelar na própria lista; abrir, receber e análise navegam |
| D9 | O menu ⋯ substitui o "Sem menu ⋮ na linha" da Purchasing 05 (05 Rev. 1) |

## 12. Ajustes em outras specs e docs (ao concluir)

[Purchasing 05 de frontend](./SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (nota: menu ⋯, cartões, filtros e botões entraram pela 18, cumprindo a Rev. 1); `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

## 13. Critérios de aceite

- [x] Cabeçalho com "Listas de compra", "Fornecedores" e "Nova compra", cada um na rota certa.
- [x] Os quatro cartões com os números do mês, na ordem do frame, sem legenda nem atalho; erro nos cartões não trava a lista.
- [x] Período e fornecedor filtram a aba Compras, ficam na URL e combinam com situação, busca e página.
- [x] A linha mostra "CP-NNNN · da lista {nome}" quando a compra veio de uma lista.
- [x] Menu ⋯ com os itens de cada situação; descartar e cancelar funcionam da lista, com os avisos; "Cancelar compra" desabilitado com recebimento.
- [x] Em 390 px: sem rolagem horizontal; cartões, filtros e linhas empilhados.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [x] Navegador (skill `verify`, 1280 e 390 px) verificado com a pilha real (backend da Purchasing 12 já concluído).

## 14. Casos de teste

**`utils.test.ts`**
1. (removido com a Q-F3 B: sem textos do mês)
2. `sourceListText`: com origem → "CP-0047 · da lista Hortifrúti da semana"; lista excluída (`id: null`) → o mesmo texto; sem origem → "CP-0046".
3. `rowActions`: rascunho (abrir, descartar); Feita (abrir, receber, cancelar habilitado); Recebendo (cancelar desabilitado com a dica); Concluída (abrir, análise); Cancelada (abrir).
4. `supplierOptionText`: ativo e "(inativo)".

**`service.test.ts`**
5. `listPurchases` na aba Compras com período e fornecedor → `date_from`, `date_to`, `supplier_id`; na aba Rascunhos, nenhum dos três.
6. `getPurchasesSummary` valida a resposta; `purchased_total` como número → erro de validação.
7. `listSupplierOptions` chama `/inventory/suppliers` com `page_size=100`, sem `status`.

**`schemas/purchase-filters.schema.test.ts`**
8. `de=2026-12-01&ate=2026-12-19` → período; `de=2026-13-01` → sem `de`.
9. `ate` antes de `de` → sem período.
10. `fornecedor` não UUID → sem fornecedor.
11. `toPurchaseQuery` omite período e fornecedor vazios; aba Rascunhos não grava período nem fornecedor.

**`components/PurchasesSummaryCards.test.ts`**
12. Ordem e valores: "Valor comprado no mês" R$ 18.450,80; "Compras do mês" 14; "Aguardando recebimento" 3; "Rascunhos abertos" 2.
13. Nenhum cartão tem legenda nem link (Q-F3 B).
14. Carregando: esqueletos nos quatro.
15. Erro: "—" nos quatro, o texto e "Tentar novamente" refaz a consulta.

**`components/PurchaseRowMenu.test.ts`**
16. Feita: "Abrir compra" e "Receber entrega" levam à compra; "Cancelar compra" emite `cancel`.
17. Recebendo: "Cancelar compra" desabilitado com "Cancele os recebimentos antes de cancelar a compra.".
18. Rascunho: "Abrir compra" e "Descartar rascunho" (emite `discard`).
19. Concluída: "Análise de preços" leva à compra com `?vista=analise`.
20. Cancelada: só "Abrir compra"; o gatilho tem o nome "Ações da compra CP-0043".

**`components/PurchasesTable.test.ts` (alterar)**
21. A linha com origem mostra "CP-0047 · da lista …"; sem origem, só o código.
22. Coluna de ações nas duas abas; no celular, o ⋯ no cartão.

**`views/PurchasesView.test.ts` (alterar)**
23. Cabeçalho: "Listas de compra" → `compras-listas`; "Fornecedores" → `compras-fornecedores`; "Nova compra" → `compras-nova`.
24. Ordem: abas, cartões, lista.
25. Escolher um período grava `?de=&ate=`, volta à página 1 e refaz a consulta com `date_from` e `date_to`.
26. Escolher um fornecedor grava `?fornecedor=` e manda `supplier_id`; trocar para Rascunhos esconde os dois filtros e a consulta vai sem eles.
27. "Limpar filtros" zera busca, situação, período e fornecedor.
28. Descartar pelo menu: diálogo, `DELETE`, aviso "Rascunho descartado." e nova consulta da lista e dos cartões.
29. Cancelar pelo menu: `CancelPurchaseDialog` com o código da linha; motivo enviado; aviso "Compra cancelada.".
30. `PURCHASE_NOT_DRAFT` ao descartar: aviso "Esta compra já foi feita." e nova consulta.
