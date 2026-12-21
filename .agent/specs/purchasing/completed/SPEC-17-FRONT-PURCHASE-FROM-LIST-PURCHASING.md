# Purchasing 17 — Nova compra a partir da lista (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 15 de frontend](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) ("Fazer compra" no detalhe, `usePurchaseList`); [Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) e [07](./SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) de frontend (rascunho e Sugestão, **reaproveitados**); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (`source_list` no schema, `source_list_id` no `createPurchase`); backend [Purchasing 10](./SPEC-10-PURCHASE-LISTS-PURCHASING.md) (detalhe da lista) e [Purchasing 11](./SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (origem da compra) |
| Bloqueia     | Purchasing 18 (a linha "CP-0047 · da lista {nome}" lê a mesma origem) |
| Referência   | Decisões 1 e 2 do design da Onda 3 ([`LINKS.md`](../../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4, decisões leves 1, 3, 4, 5; Purchasing 11 §6.3. Frame **Listas de compra 04 · Nova compra a partir da lista** (`2161:2818`, cópia do "Compra 01 · Nova compra" `2112:1725`) |

> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), com os desenhos mínimos "proposta, a aprovar"; o que o usuário pedir diferente na verificação visual entra como Revisão.
>
> **Gate (original):** não verificada contra a pilha real até as Purchasing 10 e 11 (backend) estarem implementadas; até lá, `axios-mock-adapter` e API simulada (o critério de aceite final registra a verificação com a pilha real).
>
> **Sem rascunho novo:** esta spec **não** cria editor nem rascunho próprios. Semeia o editor da Purchasing 06 com as linhas da lista e manda a origem no primeiro `POST`; o resto (busca, linha aberta, fornecedor, Sugestão, salvar, Fazer compra, descartar, sair sem salvar, erros) é o da 06 e 07.

## 1. Objetivo

"Fazer compra" numa lista abre a **Nova compra já montada** (decisões 1 e 2 do design): nome e descrição da lista, uma linha por insumo ativo com o fornecedor que a lista mostra e a **quantidade zerada**, a preencher. Nada é gravado até salvar o rascunho ou fazer a compra; o primeiro salvamento grava a **origem** (`source_list_id`). A tela diz de onde veio: "Criada a partir da lista {nome} · ainda não salva" antes e "CP-0047 · da lista {nome}" depois.

## 2. Escopo

**Dentro:** `/compras/nova?lista={listId}` lê o detalhe da lista e semeia o editor da 06; linha a partir do insumo (`lineFromListItem`): sem o insumo inativo, fornecedor só quando o insumo não tem `problem`, referência e última compra da lista, quantidade em branco; subtítulo com a origem antes e depois de salvar; aviso dos insumos que ficaram de fora; rodapé "N com quantidade zerada" e "0 {unidade}" na linha em branco (D4); `source_list_id` no primeiro `POST` ("Salvar rascunho" e "Fazer compra" de compra não salva); estados (lendo a lista, não encontrada, erro, sem insumo ativo).

**Fora:** editar a lista a partir da compra ou atualizá-la com o comprado (decisão 2 do design: guarda só os insumos); mudar ou limpar a origem depois de salva (Purchasing 11 D3); origem no cabeçalho da compra Feita, Concluída ou Cancelada (o frame "Compra 07" não a mostra; a lista de Compras mostra, 18); preencher a quantidade com a da última compra (decisão 2: "quantidade zerada").

## 3. Figma (resumo)

Frame **Listas de compra 04** (`2161:2818`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy): **comparação visual não verificada contra o frame**. Cópia do "Compra 01" aprovado, a pedido do usuário (mantém o desenho e os nomes antigos das camadas: "Pedido", "PD-0043"). Igual ao da 06, com: subtítulo da origem "Criada a partir da lista {nome} · ainda não salva" e, salva, "CP-0047 · da lista {nome} · Criada por … em … · Salva às …"; nome e descrição vindos da lista (D2); cartão "Sugestão de Compras" da 07 sem mudança (insumos da lista já na compra saem das sugestões, 07 D1); sem a faixa "Na compra · 6 insumos"; linha: estoque = `balance` da lista, quantidade em branco exibida "0 kg" (D4), fornecedor da lista, estimativa como na 06; "Sem fornecedor" quando `problem = supplier_unavailable` (11 §6.3); linha aberta como na 06, **sem telefone** (P3); rodapé "N insumos · (i) N com quantidade zerada" (texto aprovado) junto de "N sem preço, fora do total" quando houver, e "Total estimado"; barra "Descartar rascunho" · "Alterações não salvas" (já ao abrir; nada gravado) · "Salvar rascunho" · "Fazer compra".

**3.1 Campo × API:** nome e descrição = `PurchaseListDetailOut.name`, `description`; insumo, SKU, categoria, estoque = `items[].item`, `category`, `balance`; fornecedor = `items[].supplier` quando `problem` é `null`; referência "R$ 5,20/kg · do fornecedor" = `reference_price`, `reference_source`; "Última compra" (linha aberta) = `last_purchase.unit_price`, `date`; fardos = `packages`; "CP-0047 · da lista {nome}" depois de salvar = `PurchaseOut.source_list.name`; vendedor principal: o editor lê de `GET /inventory/items/{id}/suppliers` ao abrir a linha (06). **"Uso por dia" e "Previsão de acabar" na linha aberta: não existem no detalhe da lista:** a linha é como a da busca (`lineFromOption`: `stock` só com o saldo) e mostra "—" até o primeiro salvamento, quando o `PurchaseItemOut` traz `stock` (Purchasing 02 Rev. 2); comportamento aprovado da busca, sem pergunta. **Diferenças:** "PD-0043", "Criado por" e camadas "Pedido" → vocabulário da Onda 2 e textos aprovados da origem; unidade "maço" → do sistema; sem telefone do vendedor; sem a faixa "Na compra" (06 §3).

## 4. Arquivos afetados

`frontend/src/features/purchasing/` (nenhum arquivo novo; README só atualiza a descrição de `PurchaseView` e do editor): **alterar** `utils.ts` + `utils.test.ts` (casos 1 a 6; `lineFromListItem`, `draftFromList`, `blankQuantityCount`; `quantityText` e `toCreateBody`), `constants.ts` (§8.1), `composables/usePurchaseDraftForm.ts` + `.test.ts` (7, 8; semente opcional), `composables/useSavePurchaseDraft.ts` + `.test.ts` (9 a 11; `sourceListId` no primeiro `POST`), `components/PurchaseDraftEditor.vue` + `.test.ts` (12 a 15; props `seed` e `sourceList`; subtítulo da origem), `components/PurchaseItemsCard.vue` ("N com quantidade zerada" no rodapé), `components/PurchaseLineRow.vue` ("0 {unidade}" em cinza), `views/PurchaseView.vue` + `.test.ts` (16 a 21; `?lista=` lê a lista e semeia o editor).

Base: `usePurchaseDraftForm(purchase)` monta `baseline` e `values` de `toValues(purchase)` (vazio com `null`) e expõe `isDirty` pela contagem de mudanças; `PurchaseDraftEditor` escreve "Ainda não salva" sem compra; `useSavePurchaseDraft` faz `createPurchase(toCreateBody(values))` no primeiro salvamento (`persist()`); `lineFromOption` monta a linha da busca com `stock` só com o saldo e `lastPurchase: null`; `quantityText` devolvia `main: ''` para a quantidade em branco; `draftTotals` conta só "sem preço". O formulário já recusa salvar e "Fazer compra" com quantidade em branco ou 0 ("Informe a quantidade.", `purchase-draft-form.schema.ts`): é a decisão leve 1 (quantidade zerada só na tela).

## 5. Rota e navegação

Sem rota nova. `compras-nova` lê `lista`: `/compras/nova` → em branco (06 sem mudança); `/compras/nova?lista={uuid}` → a partir da lista (parâmetro que não é UUID é ignorado: em branco). Após o primeiro salvamento: `router.replace` para `compras-compra` **sem** `?lista=`. Recarregar antes de salvar remonta a partir da lista (nada gravado; a lista pode ter mudado). "Voltar para Compras" e guarda de saída como na 06.

## 6. Contrato consumido

`GET /purchasing/purchase-lists/{list_id}` ao abrir com `?lista=` (ou do cache se o detalhe acabou de ser lido) → `PurchaseListDetailOut` (`PURCHASE_LIST_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx). `POST /purchasing/purchases` no primeiro salvamento (ou "Fazer compra" antes de salvar) → `201 PurchaseOut` com `source_list` (erros da 06 e `PURCHASE_LIST_NOT_FOUND` com `field=source_list_id`: lista excluída com a compra aberta). Demais chamadas (`PATCH`, `confirm`, `DELETE`, `item-options`, `items/{id}/suppliers`, `recommendations`) como na 06 e 07. A lista **Inativa** é aceita como origem (Purchasing 11 D2); o `PATCH` nunca manda `source_list_id` (11 D3).

## 7. Schemas

Sem schema novo: detalhe da lista = 14 §7.1; `source_list` da compra = 14 §7.2; o formulário do rascunho (`purchase-draft-form.schema.ts`) **não muda** (a quantidade em branco já é recusada no envio).

## 8. Dados

- **8.1 `constants.ts`:** `FROM_LIST_UNSAVED(name)` = `Criada a partir da lista ${name} · ainda não salva`; `FROM_LIST_CODE(code, name)` = `${code} · da lista ${name}`; `BLANK_QUANTITY_TEXT(count)` = `${count} com quantidade zerada`; `LIST_ITEMS_LEFT_OUT(count)` = "1 insumo inativo da lista ficou de fora da compra." / "{N} insumos inativos da lista ficaram de fora da compra." (proposta); `LIST_GONE_ON_SAVE` = "A lista de origem foi excluída. Salve de novo para guardar a compra sem a origem." (proposta).
- **8.2 `utils.ts`:** `lineFromListItem(item)` → `DraftLine`: `key` = id do insumo; `item`; `category`; `quantity: ''` ("0 kg" na tela, D4; o formulário recusa salvar); `measure: unit:{item.unit}`; `supplierId`/`supplierName` só se `problem === null` (senão `null`); `referencePrice`/`referenceSource` da lista (com `supplier_unavailable` a API já dá o preço da última compra); `packages: item.packages`; `stock: { balance, projected_balance: null, daily_consumption: null, coverage_days: null }`; `lastPurchase` = `{ unit_price, date }` da lista ou `null`; `lastPurchasePrice`. `draftFromList(list)` → `{ values, leftOut }`: nome e descrição da lista (nome até 120, mesmo limite da compra; `null` → `''`), linhas dos insumos ativos na ordem de `position`, deixa de fora `problem = item_inactive` e conta `leftOut`. `blankQuantityCount(lines)` (em branco ou 0 contam). `quantityText`: quantidade em branco devolve `{ main: '0 {unidade}', detail: null, blank: true }`. `toCreateBody(values, sourceListId?)` acrescenta `source_list_id` só quando dado.
- **8.3 `usePurchaseDraftForm(purchase, seed?)`:** `seed: Ref<PurchaseDraftValues | null>` opcional; sem compra e com semente, `baseline` continua **vazio** e `values` recebe a semente (cópia própria), então `isDirty` é verdadeiro desde o início ("Alterações não salvas" e o guarda pergunta; nada gravado); semente que chega depois da montagem preenche uma vez, se o formulário ainda não foi tocado; `reseed(purchase)` após o primeiro `POST` como hoje.
- **8.4 `useSavePurchaseDraft(form, options)`:** `options.sourceListId: Ref<string | null>`; o **primeiro** `POST` (de `persist()`, usado pelo "Salvar rascunho" e pelo "Fazer compra" de compra não salva) chama `createPurchase(toCreateBody(values, options.sourceListId.value))`; `toPurchaseFeedback` trata `PURCHASE_LIST_NOT_FOUND` com `field=source_list_id`: alerta `LIST_GONE_ON_SAVE`, `sourceListId` vira `null`, formulário como está (o próximo salvamento grava sem origem). **Proposta, a aprovar:** a alternativa (descartar a compra montada) é mais destrutiva.

## 9. Componentes

- **9.1 `PurchaseView.vue`:** lê `route.query.lista` (primeiro valor, só UUID) na Nova compra; com lista, `usePurchaseList(listId)` (15): enquanto lê, o esqueleto da Nova compra; ao chegar, `draftFromList` vira a semente e `sourceList = { id, name }`; `leftOut > 0` → `BaseAlert info` acima do editor com `LIST_ITEMS_LEFT_OUT` (proposta); sem insumo ativo o editor abre sem linhas, com o mesmo aviso (só pela URL; o botão do detalhe fica desabilitado, 15 §9.3); `PURCHASE_LIST_NOT_FOUND` (**proposta, a aprovar**) → `BaseEmptyState` `SearchX` "Lista de compra não encontrada" · "Ela pode ter sido excluída. Você pode montar uma compra em branco." · botões "Nova compra" (`compras-nova` sem query, `router.replace`) e "Voltar para Listas de compra"; outro erro → `BaseAlert danger` com a mensagem e "Tentar novamente".
- **9.2 `PurchaseDraftEditor.vue`:** props `seed?` e `sourceList?: { id: string | null; name } | null`; subtítulo: não salva e com `sourceList` → `FROM_LIST_UNSAVED(name)`; salva e com `purchase.source_list` → `FROM_LIST_CODE(code, name)` + " · Criada por {nome} em {data} · Salva às {hora}"; sem origem, o de hoje. Rascunho com origem reaberto em `/compras/:purchaseId` mostra a origem pelo `source_list` da compra.
- **9.3 `PurchaseLineRow.vue` e `PurchaseItemsCard.vue`:** linha resumida em branco: "0 {unidade}" em `text-text-muted` (D4); na linha aberta o campo "Quantidade" fica **vazio** (placeholder "0"), para digitar sem apagar (`_shared/2026-10-26-masked-field-typing-appends.md`). Rodapé: "N insumos" · `Info` "N com quantidade zerada" (com `blankQuantityCount > 0`, tom `amber`) · "N sem preço, fora do total" (quando houver); vale para todo rascunho (D4).

## 10. Ações e erros

Lista inexistente ou de outra empresa ao abrir → `PURCHASE_LIST_NOT_FOUND`: estado do §9; lista excluída antes do primeiro salvamento → `PURCHASE_LIST_NOT_FOUND` (`field=source_list_id`) no `POST`: alerta `LIST_GONE_ON_SAVE`, salvar de novo grava sem origem; salvar ou "Fazer compra" com quantidade em branco → validação da tela "Informe a quantidade." na linha, foco na primeira (06); demais erros do rascunho como na 06 §10; cozinheiro → `FORBIDDEN_ROLE`: guarda de rota.

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Semear o editor da 06; sem tela, rascunho ou rota de leitura novos (decisão leve 3; Purchasing 11 D1) |
| D2 | Nome e descrição da compra vêm da lista (o frame preenche os dois; mesmo limite de nome, Purchasing 10 §5) |
| D3 | `?lista={id}` na URL de `compras-nova` (recarregar remonta; o detalhe só navega) |
| D4 | Quantidade em branco aparece "0 {unidade}" em cinza e o rodapé diz "N com quantidade zerada", em **todo** rascunho (busca, sugestão, lista); o valor é `''`, "0" só no texto (decisão leve 1); muda um detalhe visual da 06 (nota de revisão na 06) |
| D5 | Só o primeiro `POST` manda `source_list_id` (Purchasing 11 D3) |
| D6 | Lista excluída no meio: mantém a compra e salva sem origem no próximo envio (a API recusa a origem, não a compra) |
| D7 | Insumo inativo da lista fica de fora com aviso; o de fornecedor indisponível entra sem fornecedor (Purchasing 11 §6.3) |

## 12. Ajustes em outras specs e docs (ao concluir)

[Purchasing 06](./SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) (nota de revisão: linha em branco "0 {unidade}" e rodapé "N com quantidade zerada" (D4); editor com semente e origem); `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](../README.md).

## 13. Critérios de aceite

- [x] "Fazer compra" no detalhe abre `/compras/nova?lista={id}` com o nome, a descrição e uma linha por insumo ativo, cada uma com o fornecedor da lista (ou sem fornecedor, se indisponível), a referência e a quantidade "0 {unidade}".
- [x] Subtítulo "Criada a partir da lista {nome} · ainda não salva"; "Alterações não salvas" já ao abrir; sair pergunta.
- [x] Rodapé "N com quantidade zerada"; salvar e "Fazer compra" pedem a quantidade de cada linha.
- [x] O primeiro salvamento manda `source_list_id`; depois, "CP-NNNN · da lista {nome}" no subtítulo e a URL sem `?lista=`.
- [x] Insumos inativos ficam de fora com o aviso; lista não encontrada mostra o estado do §9.1.
- [x] A Nova compra em branco e o rascunho comum continuam como na Purchasing 06 e 07 (regressão).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [x] Navegador (skill `verify`) verificado com a pilha real (backend das Purchasing 10 e 11 já concluído), em 1280 e 390 px.

## 14. Casos de teste

**`utils.test.ts`**
1. `lineFromListItem` sem `problem`: fornecedor, referência, fardos, saldo, última compra e quantidade `''`.
2. `lineFromListItem` com `supplier_unavailable`: sem fornecedor; referência da última compra mantida.
3. `draftFromList`: nome, descrição (`null` → `''`), linhas na ordem de `position`, insumo inativo fora e `leftOut` certo.
4. `blankQuantityCount`: em branco e "0" contam; "1,5" não.
5. `quantityText` em branco → "0 kg" (`blank: true`); preenchido, como antes.
6. `toCreateBody` com e sem `sourceListId`.

**`composables/usePurchaseDraftForm.test.ts` (alterar)**
7. Com semente: `values` iguais à semente, `baseline` vazio, `isDirty` verdadeiro.
8. Semente chegando depois da montagem preenche uma vez; com o formulário já tocado, não sobrescreve.

**`composables/useSavePurchaseDraft.test.ts` (alterar)**
9. Primeiro salvamento com origem → `POST` com `source_list_id`; o segundo (`PATCH`) não manda a origem.
10. "Fazer compra" numa compra não salva com origem → `POST` com `source_list_id` e depois `confirm`.
11. `PURCHASE_LIST_NOT_FOUND` com `field=source_list_id` → alerta da lista excluída; o salvamento seguinte vai sem origem.

**`components/PurchaseDraftEditor.test.ts` (alterar)**
12. Não salva com origem: "Criada a partir da lista Hortifrúti da semana · ainda não salva".
13. Salva com `source_list`: "CP-0047 · da lista Hortifrúti da semana · Criada por …".
14. Rodapé "6 insumos · 6 com quantidade zerada"; a linha resumida mostra "0 kg".
15. Salvar com quantidade em branco: "Informe a quantidade." na primeira linha e nenhum `POST`.

**`views/PurchaseView.test.ts` (alterar)**
16. `/compras/nova?lista={id}`: lê o detalhe e mostra as linhas da lista; `/compras/nova` sem query: Nova compra em branco (regressão).
17. `?lista=abc` (não UUID): Nova compra em branco, sem chamada à lista.
18. Lista com um insumo inativo: o aviso "1 insumo inativo da lista ficou de fora da compra." e a linha ausente.
19. `PURCHASE_LIST_NOT_FOUND`: "Lista de compra não encontrada" com "Nova compra" e "Voltar para Listas de compra".
20. Depois do primeiro `POST`, a URL é `/compras/{id}` sem `lista` e o guarda de saída não pergunta.
21. Insumo da lista já na compra não aparece na Sugestão de Compras (regressão da Purchasing 07 D1).
