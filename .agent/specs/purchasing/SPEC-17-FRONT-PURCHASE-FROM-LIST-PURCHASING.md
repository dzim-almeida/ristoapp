# Purchasing 17 — Nova compra a partir da lista (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 15 de frontend](./SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) ("Fazer compra" no detalhe, `usePurchaseList`); [Purchasing 06](./completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md) e [07](./completed/SPEC-07-FRONT-RECOMMENDATIONS-PURCHASING.md) de frontend (o rascunho e a Sugestão, **reaproveitados**); [Purchasing 14](./SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) (`source_list` no schema, `source_list_id` no `createPurchase`); backend [Purchasing 10](./completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) (detalhe da lista) e [Purchasing 11](./completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) (origem da compra) |
| Bloqueia     | Purchasing 18 (a linha "CP-0047 · da lista {nome}" lê a mesma origem) |
| Referência   | Decisões 1 e 2 do design da Onda 3 ([`LINKS.md`](../../docs/purchasing/figma/LINKS.md)); [`REVISOES-ONDA-3.md`](../../docs/purchasing/figma/REVISOES-ONDA-3.md) §4, decisões leves 1, 3, 4 e 5; Purchasing 11 §6.3 (o que a tela faz). Frame **Listas de compra 04 · Nova compra a partir da lista** (`2161:2818`, cópia do "Compra 01 · Nova compra" `2112:1725`) |


> **Aprovada pelo usuário em 2026-12-19** ("Aprovo cada uma"), junto com os desenhos mínimos marcados "proposta, a aprovar" que ela traz: valem como especificados. O que o usuário pedir diferente na verificação visual entra como Revisão.

> **Gate:** não verificada contra a pilha real até as Purchasing 10 e 11 (backend) estarem implementadas. Até lá, `axios-mock-adapter` e API simulada no navegador.

> **Sem rascunho novo:** esta spec **não** cria editor nem rascunho próprios. Ela semeia o editor da Purchasing 06 com as linhas da lista e manda a origem no primeiro `POST`; tudo o mais (busca, linha aberta, fornecedor, Sugestão de Compras, salvar, Fazer compra, descartar, sair sem salvar, erros) é o da Purchasing 06 e 07.

---

## 1. Objetivo

"Fazer compra" numa lista abre a **Nova compra já montada** (decisões 1 e 2 do design): o nome e a descrição da lista, uma linha por insumo ativo com o fornecedor que a lista mostra e a **quantidade zerada**, a preencher. Nada é gravado até salvar o rascunho ou fazer a compra; o primeiro salvamento grava a **origem** (`source_list_id`). A tela diz de onde veio: "Criada a partir da lista {nome} · ainda não salva" antes, e "CP-0047 · da lista {nome}" depois.

## 2. Escopo

**Dentro do escopo**
- `/compras/nova?lista={listId}`: lê o detalhe da lista e semeia o editor da Purchasing 06.
- Linha a partir do insumo da lista (`lineFromListItem`): sem o insumo inativo; fornecedor só quando o insumo não tem `problem`; referência e última compra da lista; quantidade em branco.
- Subtítulo com a origem antes e depois de salvar; aviso dos insumos que ficaram de fora.
- Rodapé "N com quantidade zerada" e "0 {unidade}" na linha em branco (D4).
- `source_list_id` no primeiro `POST` (pelo "Salvar rascunho" e pelo "Fazer compra" de uma compra ainda não salva).
- Estados: lendo a lista, lista não encontrada, erro, lista sem insumo ativo.

**Fora do escopo**
- Editar a lista a partir da compra, ou atualizar a lista com o que se comprou: fora (decisão 2 do design: a lista guarda só os insumos).
- Mudar ou limpar a origem depois de salva: fora (Purchasing 11 D3).
- Origem no cabeçalho da compra Feita, Concluída ou Cancelada: fora (o frame "Compra 07" não a mostra; a lista de Compras mostra, Purchasing 18).
- Preencher a quantidade com a da última compra: fora (decisão 2 do design: "quantidade zerada").

---

## 3. Inventário do Figma

Frame **Listas de compra 04 · Nova compra a partir da lista** (`2161:2818`), lido pelo Figma MCP (`get_metadata`) em 2026-12-19; sem imagem (proxy). **Comparação visual: não verificada contra o frame.** É cópia do "Compra 01" aprovado, a pedido do usuário: mantém o desenho daquela tela (e os nomes antigos das camadas: "Pedido", "PD-0043").

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Cabeçalho | "Voltar para Compras"; "Nova compra" + "Rascunho"; subtítulo "PD-0043 · Criado por Marina Lopes em 18/…" (sobra da cópia) | Igual ao da Purchasing 06, com o subtítulo da origem: "Criada a partir da lista {nome} · ainda não salva" e, salva, "CP-0047 · da lista {nome} · Criada por … em … · Salva às …" (textos aprovados) |
| Dados da compra | "Nome da compra *" = "Hortifrúti da semana"; "Descrição" = a descrição da lista | Nome e descrição vêm da lista (D2) |
| Sugestão de Compras | O cartão da Purchasing 07, com "Ver todas as 6" | Igual (sem mudança); insumos da lista já na compra saem das sugestões (Purchasing 07 D1) |
| Insumos da compra | Selo "6 insumos"; busca; faixa "Na compra · 6 insumos" | Sem a faixa (sobra de design, como na Purchasing 06 §3) |
| Linha | Estoque "4 kg"; quantidade **"0 kg"**; fornecedor; estimativa "R$ 0,00" | Estoque = `balance` da lista; quantidade em branco exibida "0 kg" (D4); fornecedor da lista; estimativa como na Purchasing 06 |
| Linha "Hortelã" | "Sem fornecedor" (o fornecedor da lista está inativo) | Linha sem fornecedor quando `problem = supplier_unavailable` (Purchasing 11 §6.3) |
| Linha aberta | Estoque, "Uso por dia 1,7 kg/dia", "Previsão de acabar ~2 dias · 20/12", "Última compra R$ 5,20/kg · 16/12"; quantidade "0" kg; "Quilograma (kg)"; fornecedor "Hortifrúti São José — R$ 5,20/kg"; "Vendedor principal: José Santos (11) 98432-1120"; "R$ 5,20/kg · do fornecedor"; "Subtotal R$ 0,00" | Como na Purchasing 06, **sem telefone** (P3); uso por dia e previsão: §3.1 |
| Rodapé | "6 insumos · (i) 6 com quantidade zerada"; "Total estimado R$ 0,00" | Igual ("N com quantidade zerada", texto aprovado), junto do "N sem preço, fora do total" quando houver |
| Barra | "Descartar rascunho" · "Alterações não salvas" · "Salvar rascunho" · "Fazer compra" | Igual (Purchasing 06); "Alterações não salvas" aparece já ao abrir (nada gravado) |
| Rodapé "RISTOAPP MANAGEMENT SYSTEM" | Casca antiga | Não existe no `MainLayout` |

### 3.1. Campo do frame × campo da API

| Texto do frame | Fonte na tela | Situação |
|----------------|---------------|----------|
| Nome e descrição | `PurchaseListDetailOut.name`, `description` | Existe |
| Insumo, SKU, categoria, estoque | `items[].item`, `category`, `balance` | Existe |
| Fornecedor da linha | `items[].supplier` quando `problem` é `null` | Existe |
| Referência "R$ 5,20/kg · do fornecedor" | `items[].reference_price`, `reference_source` | Existe |
| "Última compra R$ 5,20/kg · 16/12" (linha aberta) | `items[].last_purchase.unit_price`, `date` | Existe |
| Embalagens no "Unidade ou embalagem" | `items[].packages` | Existe |
| **"Uso por dia" e "Previsão de acabar" na linha aberta** | — | **Não existe no detalhe da lista.** A linha da lista é como a da busca (Purchasing 06 `lineFromOption`: `stock` só com o saldo): mostra "—" até o primeiro salvamento, quando o `PurchaseItemOut` traz `stock` (Purchasing 02 Revisão 2). Sem pergunta: é o comportamento aprovado da linha da busca |
| "CP-0047 · da lista {nome}" depois de salvar | `PurchaseOut.source_list.name` | Existe (Purchasing 11) |
| Vendedor principal | `supplier.primary_vendor.name` (sem telefone, P3) | O editor lê do `GET /inventory/items/{id}/suppliers` ao abrir a linha (Purchasing 06), sem mudança |

**Sobras e diferenças do desenho** (a spec vence):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| "PD-0043", "Criado por", camadas "Pedido" | Cópia do frame da Onda 2 | Vocabulário da Onda 2 ("CP-", "Criada") e os textos aprovados da origem |
| Unidade "maço" ("1 maço", "0 maço") | Exemplo | Unidades do sistema |
| Telefone do vendedor | "(11) 98432-1120" | Fora (P3 da Onda 2) |
| Faixa "Na compra · 6 insumos" | Grupo | Fora (Purchasing 06 §3) |

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── utils.ts                                   # ALTERAR — lineFromListItem, draftFromList, blankQuantityCount; quantityText e toCreateBody (§8.2)
├── utils.test.ts                              # ALTERAR — casos 1 a 6
├── constants.ts                               # ALTERAR — textos da origem (§8.1)
├── composables/
│   ├── usePurchaseDraftForm.ts                # ALTERAR — semente opcional (§8.3)
│   ├── usePurchaseDraftForm.test.ts           # ALTERAR — casos 7 e 8
│   ├── useSavePurchaseDraft.ts                # ALTERAR — opção sourceListId no primeiro POST (§8.4)
│   └── useSavePurchaseDraft.test.ts           # ALTERAR — casos 9 a 11
├── components/
│   ├── PurchaseDraftEditor.vue                # ALTERAR — props `seed` e `sourceList`; subtítulo da origem (§9.2)
│   ├── PurchaseDraftEditor.test.ts            # ALTERAR — casos 12 a 15
│   ├── PurchaseItemsCard.vue                  # ALTERAR — "N com quantidade zerada" no rodapé (§9.3)
│   └── PurchaseLineRow.vue                    # ALTERAR — "0 {unidade}" em cinza na linha em branco (§9.3)
└── views/
    ├── PurchaseView.vue                       # ALTERAR — `?lista=`: lê a lista e semeia o editor (§9.1)
    └── PurchaseView.test.ts                   # ALTERAR — casos 16 a 21
```

Nenhum arquivo novo; README da feature só atualiza a descrição de `PurchaseView` e do editor.

Conferido no código (2026-12-19): `usePurchaseDraftForm(purchase)` monta `baseline` e `values` de `toValues(purchase)` (vazio quando `null`) e expõe `isDirty` pela contagem de mudanças (`composables/usePurchaseDraftForm.ts:25-45`); `PurchaseDraftEditor` recebe `purchase` e escreve "Ainda não salva" sem compra (`components/PurchaseDraftEditor.vue:44-47`); `useSavePurchaseDraft` faz `createPurchase(toCreateBody(values))` no primeiro salvamento (`:98`); `lineFromOption` monta a linha da busca com `stock` só com o saldo e `lastPurchase: null` (`utils.ts:377`); `quantityText` devolve `main: ''` para a quantidade em branco (`utils.ts:338`); `draftTotals` conta só "sem preço" (`utils.ts:324`); o rodapé mostra "N sem preço, fora do total" (`PurchaseItemsCard.vue:87`). O formulário já recusa salvar e "Fazer compra" com a quantidade em branco ou 0 ("Informe a quantidade.", `purchase-draft-form.schema.ts:47`): é a decisão leve 1 (quantidade zerada só na tela).

---

## 5. Rota e navegação

Sem rota nova. `compras-nova` (`/compras/nova`) lê o parâmetro `lista` da URL:

- `/compras/nova` → Nova compra em branco (Purchasing 06, sem mudança).
- `/compras/nova?lista={uuid}` → Nova compra a partir da lista. Parâmetro que não é UUID: ignorado (Nova compra em branco).
- Depois do primeiro salvamento: `router.replace` para `compras-compra` (como hoje), **sem** o `?lista=`.
- Recarregar a página antes de salvar monta de novo a partir da lista (nada foi gravado; a lista pode ter mudado).
- "Voltar para Compras" e o guarda de saída: como na Purchasing 06.

---

## 6. Contrato consumido

| Chamada | Quando | Resposta | Erros tratados |
|---------|--------|----------|----------------|
| `GET /purchasing/purchase-lists/{list_id}` | Ao abrir com `?lista=` (ou do cache, se o detalhe acabou de ser lido) | `PurchaseListDetailOut` | `PURCHASE_LIST_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx |
| `POST /purchasing/purchases` | Primeiro salvamento (ou "Fazer compra" antes de salvar) | `201 PurchaseOut` com `source_list` | Os da Purchasing 06 e `PURCHASE_LIST_NOT_FOUND` (`field=source_list_id`): a lista foi excluída enquanto a compra estava aberta |
| Os demais (`PATCH`, `confirm`, `DELETE`, `item-options`, `items/{id}/suppliers`, `recommendations`) | Como na Purchasing 06 e 07 | — | Como lá |

- A lista **Inativa** é aceita como origem (Purchasing 11 D2).
- O `PATCH` nunca manda `source_list_id` (Purchasing 11 D3).

---

## 7. Schemas

Sem schema novo: o detalhe da lista é o da Purchasing 14 §7.1 e o `source_list` da compra, o da Purchasing 14 §7.2. O formulário do rascunho (`purchase-draft-form.schema.ts`) **não muda**: a quantidade em branco já é recusada no envio.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const FROM_LIST_UNSAVED = (name: string) => `Criada a partir da lista ${name} · ainda não salva`
export const FROM_LIST_CODE = (code: string, name: string) => `${code} · da lista ${name}`
export const BLANK_QUANTITY_TEXT = (count: number) => `${count} com quantidade zerada`
export const LIST_ITEMS_LEFT_OUT = (count: number) =>
  count === 1 ? '1 insumo inativo da lista ficou de fora da compra.' : `${count} insumos inativos da lista ficaram de fora da compra.` // proposal
export const LIST_GONE_ON_SAVE = 'A lista de origem foi excluída. Salve de novo para guardar a compra sem a origem.' // proposal
```

### 8.2. `utils.ts` (acréscimos e mudanças)

```ts
/** A list item becomes a line (Purchasing 11 §6.3): blank quantity, the display unit, the list's supplier when usable. */
export function lineFromListItem(item: PurchaseListItem): DraftLine {
  const usable = item.problem === null
  return {
    key: item.item.id,
    item: item.item,
    category: item.category,
    quantity: '', // "0 kg" on screen (D4); the form refuses to save it (decision leve 1)
    measure: `unit:${item.item.unit}`,
    supplierId: usable ? (item.supplier?.id ?? null) : null,
    supplierName: usable ? (item.supplier?.name ?? null) : null,
    referencePrice: item.reference_price, // with supplier_unavailable, the API already gives the last purchase's price
    referenceSource: item.reference_source,
    packages: item.packages,
    stock: { balance: item.balance, projected_balance: null, daily_consumption: null, coverage_days: null },
    lastPurchase: item.last_purchase ? { unit_price: item.last_purchase.unit_price, date: item.last_purchase.date } : null,
    lastPurchasePrice: item.last_purchase?.unit_price ?? null,
  }
}

/** The seed of the editor: the list's name and description, the lines of the active items, in the list's order. */
export function draftFromList(list: PurchaseListDetail): { values: PurchaseDraftValues; leftOut: number }

/** How many lines still have a blank (or zero) quantity: the footer's "N com quantidade zerada". */
export function blankQuantityCount(lines: DraftLine[]): number

// quantityText: a blank quantity returns { main: `0 ${unit}`, detail: null, blank: true } (D4)
// toCreateBody(values, sourceListId?: string | null): adds source_list_id only when given
```

`draftFromList` deixa de fora o `problem = item_inactive` e conta quantos saíram (`leftOut`). O nome da lista vira o nome da compra (até 120, o mesmo limite; Purchasing 10 §5).

### 8.3. `usePurchaseDraftForm(purchase, seed?)`

Novo parâmetro opcional `seed: Ref<PurchaseDraftValues | null>`. Sem compra e com semente: `baseline` continua **vazio** e `values` recebe a semente (cópia própria). Por isso `isDirty` é verdadeiro desde o início: "Alterações não salvas" aparece e o guarda de saída pergunta (nada foi gravado). Quando a semente chega depois da montagem (a lista carregando), `values` a recebe uma vez, se o formulário ainda não foi tocado. `reseed(purchase)` depois do primeiro `POST` funciona como hoje.

### 8.4. `useSavePurchaseDraft(form, options)`

Nova opção `options.sourceListId: Ref<string | null>`. O **primeiro** `POST` sai do `persist()` (usado pelo "Salvar rascunho" e pelo "Fazer compra" de uma compra não salva, `useSavePurchaseDraft.ts:89-110`) e chama `createPurchase(toCreateBody(values, options.sourceListId.value))`. `toPurchaseFeedback` ganha o caso `PURCHASE_LIST_NOT_FOUND` com `field=source_list_id`: o alerta `LIST_GONE_ON_SAVE`, `sourceListId` vira `null` e o formulário fica como está (o próximo salvamento grava sem origem). **Proposta, a aprovar:** a alternativa seria descartar a compra montada; manter o que a pessoa já preencheu é o menos destrutivo.

---

## 9. Componentes

### 9.1. `PurchaseView.vue`

- Lê `route.query.lista` (primeiro valor, só se for UUID) quando é Nova compra.
- Com lista: `usePurchaseList(listId)` (Purchasing 15). Enquanto lê, o esqueleto da Nova compra (o mesmo do carregamento da compra). Quando chega, `draftFromList` vira a semente do editor e `sourceList = { id, name }`.
- `leftOut > 0`: `BaseAlert` `info` acima do editor com `LIST_ITEMS_LEFT_OUT(leftOut)` (proposta).
- Nenhum insumo ativo (`values.lines` vazio): o editor abre sem linhas, com o mesmo aviso (todos ficaram de fora) — chega-se aqui só pela URL, porque o botão do detalhe fica desabilitado (Purchasing 15 §9.3).
- `PURCHASE_LIST_NOT_FOUND` (**proposta, a aprovar**): `BaseEmptyState` `SearchX`, título "Lista de compra não encontrada", texto "Ela pode ter sido excluída. Você pode montar uma compra em branco.", botões "Nova compra" (`compras-nova` sem query, `router.replace`) e "Voltar para Listas de compra".
- Outro erro: `BaseAlert` `danger` com a mensagem do servidor e "Tentar novamente".

### 9.2. `PurchaseDraftEditor.vue`

Props novas: `seed?: PurchaseDraftValues | null` e `sourceList?: { id: string | null; name: string } | null`. Subtítulo:
- Não salva e com `sourceList`: `FROM_LIST_UNSAVED(name)`.
- Salva e com `purchase.source_list`: `FROM_LIST_CODE(code, name)` + " · Criada por {nome} em {data} · Salva às {hora}" (o resto do subtítulo da Purchasing 06).
- Sem origem: o de hoje.

Um rascunho com origem reaberto em `/compras/:purchaseId` (salvo antes) mostra o subtítulo com a origem pelo `source_list` da compra.

### 9.3. `PurchaseLineRow.vue` e `PurchaseItemsCard.vue`

- Linha resumida com a quantidade em branco: "0 {unidade}" em `text-text-muted` (D4). Na linha aberta, o campo "Quantidade" fica **vazio** (placeholder "0"), não com o texto "0": a pessoa digita sem apagar nada (`_shared/2026-10-26-masked-field-typing-appends.md`).
- Rodapé do cartão: "N insumos" · `Info` "N com quantidade zerada" (quando `blankQuantityCount > 0`, no tom `amber`, como o "sem preço") · "N sem preço, fora do total" (quando houver). Vale para qualquer rascunho (busca, sugestão, lista): uma regra só (D4).

---

## 10. Ações e erros

| Situação | Código | Tela |
|----------|--------|------|
| Lista inexistente ou de outra empresa ao abrir | `PURCHASE_LIST_NOT_FOUND` | Estado do §9.1 |
| Lista excluída antes do primeiro salvamento | `PURCHASE_LIST_NOT_FOUND` (`field=source_list_id`) no `POST` | Alerta `LIST_GONE_ON_SAVE`; salvar de novo grava sem origem |
| Salvar ou "Fazer compra" com quantidade em branco | — (validação da tela) | "Informe a quantidade." na linha, foco na primeira (Purchasing 06) |
| Demais erros do rascunho | Os da Purchasing 06 §10 | Como lá |
| Cozinheiro | `FORBIDDEN_ROLE` | Guarda de rota |

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Semear o editor da Purchasing 06; sem tela, rascunho ou rota de leitura novos | Decisão leve 3 (sem rota "itens da lista para a compra") e Purchasing 11 D1; o rascunho já valida, salva e faz a compra |
| D2 | Nome e descrição da compra vêm da lista | O frame preenche os dois; o nome da lista tem o mesmo limite do nome da compra (Purchasing 10 §5) |
| D3 | `?lista={id}` na URL de `compras-nova` | Recarregar a página remonta a compra (nada gravado); o detalhe só precisa navegar |
| D4 | Quantidade em branco aparece como "0 {unidade}" em cinza e o rodapé diz "N com quantidade zerada", em **todo** rascunho | Frame e textos aprovados; decisão leve 1 (o valor é `''`, "0" só no texto). Uma regra para toda linha em branco (busca, sugestão, lista) evita dois jeitos de mostrar a mesma coisa; muda um detalhe visual da Purchasing 06 (nota de revisão, §12) |
| D5 | Só o primeiro `POST` manda `source_list_id` | Purchasing 11 D3: a origem nasce na criação |
| D6 | Lista excluída no meio: mantém a compra e salva sem origem no próximo envio | O que a pessoa preencheu vale mais que a origem; a API recusa a origem, não a compra |
| D7 | O insumo inativo da lista fica de fora com um aviso; o de fornecedor indisponível entra sem fornecedor | Purchasing 11 §6.3 e os avisos aprovados do detalhe ("não entra na compra", "entra sem fornecedor") |

## 12. Ajustes em outras specs e docs (ao concluir)

- [Purchasing 06](./completed/SPEC-06-FRONT-PURCHASE-DRAFT-PURCHASING.md): nota "Revisão N" — a linha em branco mostra "0 {unidade}" e o rodapé "N com quantidade zerada" (D4); o editor aceita uma semente e a origem (Purchasing 17).
- `docs/purchasing/SUMMARY.md` e `CHANGELOG.md`; README da feature; [índice](./README.md).

---

## 13. Critérios de aceite

- [ ] "Fazer compra" no detalhe abre `/compras/nova?lista={id}` com o nome, a descrição e uma linha por insumo ativo, cada uma com o fornecedor da lista (ou sem fornecedor, se indisponível), a referência e a quantidade "0 {unidade}".
- [ ] Subtítulo "Criada a partir da lista {nome} · ainda não salva"; "Alterações não salvas" já ao abrir; sair pergunta.
- [ ] Rodapé "N com quantidade zerada"; salvar e "Fazer compra" pedem a quantidade de cada linha.
- [ ] O primeiro salvamento manda `source_list_id`; depois, "CP-NNNN · da lista {nome}" no subtítulo e a URL sem `?lista=`.
- [ ] Insumos inativos ficam de fora com o aviso; lista não encontrada mostra o estado do §9.1.
- [ ] A Nova compra em branco e o rascunho comum continuam como na Purchasing 06 e 07 (regressão).
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passam.
- [ ] Navegador (skill `verify`) com a API simulada; pilha real **não verificada** até as Purchasing 10 e 11 (backend).

## 14. Casos de teste

**`utils.test.ts`**
1. `lineFromListItem` sem `problem`: fornecedor, referência, embalagens, saldo, última compra e quantidade `''`.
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
