# Purchasing 04 — Insumos e preços no Editar fornecedor (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 03](./SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) (formulário único, `buildUpdatePayload`, barra de ações, ponto de encaixe); [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) Revisão 1 (`GET /suppliers/{id}/items`, `GET /suppliers/{id}/item-options`, bloco `items` do `PATCH`) |
| Bloqueia     | — (fecha a série de frontend de Fornecedores) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-03, F-04 e I-05; [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §3 e §6; Figma Fornecedores 03 · Editar (`2085:1535`), cartão "Insumos e preços" ([links](../../../docs/purchasing/figma/LINKS.md), Rodada 1 ajuste 3) |


> **Revisão 1 (2026-12-18) — implementação:** (1) `useSupplierEditForm` passa a ser dono das alterações pendentes (`usePendingItemChanges`) e entrega ao `onSubmit` um `EditSubmission {values, baseline, items, index}`; (2) `useSaveSupplier.save` recebe o bloco `items` e o índice das operações, e `toSaveFeedback` devolve `itemErrors` por insumo; (3) vincular com Situação "Inativo" é barrado no `SupplierEditForm` ("Fornecedor inativo não aceita novos vínculos. Reative-o ou remova os insumos novos."); (4) a busca mostra "Digite ao menos 2 letras." com menos de 2 caracteres; (5) verificação no navegador com a API simulada (`page.route`); a pilha real fica "não verificada" (sem Docker no ambiente da sessão).

> **Fidelidade — Insumos e preços** (Figma `2085:1535`, 1280 / 768 / 390 px): cartão com ícone, título, subtítulo e selo "12 insumos"; busca com lupa; tabela com Insumo (nome, SKU · categoria), Preço à direita ("R$ 24,50 / L"), Última atualização (data e origem), lápis e lixeira; "Sem preço" + "Informar preço" em vermelho; rodapé com "Exibindo 1 a 4 de 12 insumos" e paginação. Fluxo pendente verificado: selo "Novo" no vínculo, "Alterado" no preço corrigido, linha de desvínculo com "Desfazer", barra "3 alterações pendentes", e o `PATCH` enviou `expected_updated_at` e `items` só com `link`, `set_price` e `unlink`. Em 390 px a tabela vira cartões, sem rolagem horizontal. Diferença do frame: o rodapé usa "Exibindo N a M de T" (padrão das outras tabelas), não "Mostrando N–M".

---

## 1. Objetivo

O cartão **Insumos e preços** do Editar fornecedor: a tabela dos insumos que o fornecedor vende, cada um com o **preço** (R$ por unidade de exibição do insumo), a **busca** que vincula insumos novos, o diálogo **Editar preço**, o **desvincular** e a paginação. Tudo é alteração **pendente** até o "Salvar alterações" único da Purchasing 03, que envia o bloco `items` (`link`, `set_price`, `unlink`) como **diferença**, porque a tabela é paginada e a tela não tem todos os vínculos.

## 2. Escopo

**Dentro do escopo**
- Tabela paginada de vínculos (`GET /suppliers/{id}/items`) com insumo (nome, SKU, categoria), preço, última atualização (data e origem) e ações.
- Busca "Buscar insumo por nome ou SKU para vincular" (`GET /suppliers/{id}/item-options`), com "Já vinculado" e o limite de 20 fornecedores por insumo.
- Diálogo "Editar preço" ao vincular e ao corrigir; "Limpar preço"; "Informar preço" nos insumos sem preço.
- Alterações pendentes de vínculo, preço e desvínculo, mostradas na tabela, contadas na barra e enviadas no Salvar; erros do Salvar por linha.
- Estados sem frame: sem insumos, carregando, erro, fornecedor inativo, limites, alterações em outras páginas.

**Fora do escopo**
- Histórico de preço em tela (Inventory 53 D9).
- Fornecedor no detalhe do insumo (`GET /items/{item_id}/suppliers` e as rotas de escrita por par): spec própria, sem frame.
- Fornecedor na Nova movimentação (Inventory 54).
- Ordenar a tabela: ordem fixa por nome do insumo (Inventory 53 §4).
- Mudança no backend.

---

## 3. Inventário do Figma

Frame **Fornecedores 03 · Editar fornecedor** (`2085:1535`), cartão "Insumos e preços", lido pelo Figma MCP em 2026-12-18.

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Cabeçalho do cartão | Ícone de caixa, "Insumos e preços", "Preço na unidade de exibição do insumo. Entradas com este fornecedor também atualizam o preço." e o selo "12 insumos" à direita | Igual (`Package`; selo com o total efetivo, §9.1) |
| Busca | Campo "Buscar insumo por nome ou SKU para vincular", sem botão "Vincular insumo" | Igual: `BaseCombobox` em modo `search-only`; escolher um resultado abre o diálogo de preço (Rodada 1, ajuste 3) |
| Cabeçalho da tabela | INSUMO · PREÇO (à direita) · ÚLTIMA ATUALIZAÇÃO · (ações) | Igual |
| Linha | Nome em negrito e "SKU LT-014 · Laticínios"; preço "R$ 24,50 / L"; "12/12/2026" e, embaixo, "Entrada"; lápis e lixeira | Igual |
| Origens | Entrada, Manual, Estorno | + "Unidade alterada" (`base_unit_change`) |
| Sem preço | "Sem preço" em cinza e "Informar preço" em vermelho; data "—" | Igual; "Informar preço" é um botão de texto que abre o diálogo |
| Rodapé | "Mostrando 1–6 de 12 insumos" e paginação | **Diverge:** `BaseTableFooter` ("Exibindo 1 a 6 de 12 insumos"), o padrão das listas. `page_size` 10 (D4) |

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Texto do rodapé e 6 linhas por página | "Mostrando 1–6 de 12" | O de `BaseTableFooter`; 10 por página |
| O diálogo "Editar preço" | Não desenhado (só descrito no [LINKS](../../../docs/purchasing/figma/LINKS.md)) | §9.4 |
| Resultados da busca, "Já vinculado" | Não desenhados | §9.3 |
| Dados de exemplo | Fictícios | Só nos testes |

**Sem frame (desenho mínimo, a aprovar):** §9.3 a §9.6.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── constants.ts                               # ALTERAR — tamanho da página, limites, rótulos de origem (§8.1)
├── types.ts                                   # ALTERAR — SupplierItem, ItemOption, PendingItemChanges (§7.3)
├── utils.ts                                   # ALTERAR — formatUnitPrice, regras do pendente, bloco items (§8.3)
├── utils.test.ts                              # ALTERAR
├── service.ts                                 # ALTERAR — listSupplierItems, listItemOptions (§8.2)
├── service.test.ts                            # ALTERAR
├── schemas/
│   ├── supplier-item.schema.ts                # CRIAR — respostas (§7.1)
│   ├── supplier-price.schema.ts               # CRIAR — formulário do preço (§7.2)
│   └── supplier-price.schema.test.ts          # CRIAR
├── composables/
│   ├── useSupplierItems.ts                    # CRIAR — página de vínculos (§8.4)
│   ├── useItemOptions.ts                      # CRIAR — busca com atraso (§8.4)
│   ├── usePendingItemChanges.ts               # CRIAR — o diff local (§8.5)
│   ├── usePendingItemChanges.test.ts          # CRIAR
│   ├── useSupplierEditForm.ts                 # ALTERAR — dono do diff; sujo, descartar e reseed o incluem (§8.6)
│   └── useSaveSupplier.ts                     # ALTERAR — erros `items.*` por insumo (§8.7)
├── components/
│   ├── SupplierItemsSection.vue               # CRIAR — o cartão (§9.1)
│   ├── SupplierItemsSection.test.ts           # CRIAR
│   ├── SupplierItemsTable.vue                 # CRIAR — tabela e cartões (§9.2)
│   ├── SupplierItemsTable.test.ts             # CRIAR
│   ├── ItemSearchField.vue                    # CRIAR — a busca (§9.3)
│   ├── ItemSearchField.test.ts                # CRIAR
│   ├── SupplierPriceDialog.vue                # CRIAR — "Editar preço" (§9.4)
│   ├── SupplierPriceDialog.test.ts            # CRIAR
│   └── SupplierEditForm.vue                   # ALTERAR — encaixa o cartão (Purchasing 03 §9.1, item 4)
```

Conferido no código (2026-12-18): `BaseCombobox` em `search-only` lista sem termo e aceita opção `disabled` (aprendizado `_shared/2026-12-12-combobox-needs-search-only-to-list-without-term.md`); `BaseDecimalInput` entrega texto de ponto fixo ou `null` e aceita `places` e `suffix`; `formatDecimal`, `compareDecimal` e `formatMoney` estão em `@/shared/utils/decimal`; `UNIT_LABELS` do `inventory` é `{ kg, g, l: 'L', ml, un }` (copiado para a feature; uma feature não importa outra).

---

## 5. Rota e navegação

Sem rota nova. A paginação da tabela é **estado local** da seção (a URL do Editar não tem query): recarregar a página volta à página 1.

---

## 6. Contrato consumido

| Chamada | Query ou corpo | Resposta | Erros tratados |
|---------|----------------|----------|----------------|
| `GET /inventory/suppliers/{supplier_id}/items` | `page`, `page_size` | `PaginatedResponse[SupplierItemOut]` (ordem fixa: nome do insumo) | `SUPPLIER_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx |
| `GET /inventory/suppliers/{supplier_id}/item-options` | `search` (obrigatório, 1 a 120 caracteres) | `SuccessResponse[list[SupplierItemOptionOut]]`, até 20 | idem |
| `PATCH /inventory/suppliers/{supplier_id}` | bloco `items` (Purchasing 03 §6) | `SupplierOut` | `ITEM_NOT_FOUND`, `ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `SUPPLIER_ITEM_ALREADY_LINKED`, `ITEM_SUPPLIER_LIMIT_REACHED`, `SUPPLIER_ITEM_NOT_FOUND`, `SUPPLIER_INACTIVE`, `VALIDATION_ERROR` |

- `item-options` é uma lista limitada (`api-contract.md` §4.7): a tela mostra o que vier e, se vierem 20, a dica "Refine a busca para ver outros insumos."
- Preço: texto de ponto fixo com 4 casas (`"24.5000"`) ou `null`; nunca `Number` (`api-contract.md` §3).
- O bloco `items` tem `link` (`{ item_id, price? }`), `set_price` (`{ item_id, price }`, `null` limpa) e `unlink` (lista de ids); cada insumo aparece **uma vez** e no máximo **100** operações por gravação (Inventory 53 §4.1).
- Erro de uma operação traz `field = items.{bloco}.{i}.item_id` (o `unlink` pode vir como `items.unlink.{i}`; a tela lê só `bloco` e `i`); `SUPPLIER_INACTIVE` vem com `field=is_active` quando a própria gravação inativa o fornecedor.

---

## 7. Schemas

### 7.1. `schemas/supplier-item.schema.ts` (espelha a Inventory 53 §5)

```ts
export const supplierPriceSourceSchema = z.enum(['manual', 'entry', 'reversal', 'base_unit_change'])

export const supplierItemRefSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  sku: z.string().nullable(),
  category_name: z.string(),
  unit: unitSchema, // display unit: the unit of `price`
  base_unit: baseUnitSchema,
  is_active: z.boolean(),
})

export const supplierItemSchema = z.object({
  item: supplierItemRefSchema,
  price: z.string().nullable(), // R$ per display unit, 4 places
  price_updated_at: z.iso.datetime({ offset: true }).nullable(),
  price_source: supplierPriceSourceSchema.nullable(),
  linked_at: z.iso.datetime({ offset: true }),
})

export const itemOptionSchema = z.object({
  item: supplierItemRefSchema,
  is_linked: z.boolean(),
  at_supplier_limit: z.boolean(),
})
```

`unitSchema` e `baseUnitSchema` são os valores `kg | g | l | ml | un` e `g | ml | un` (espelho do `inventory`, definidos em `schemas/supplier-item.schema.ts`).

### 7.2. `schemas/supplier-price.schema.ts` — formulário do preço

```ts
export const PRICE_MAX = '99999.9999' // mirror of UnitPrice (Inventory 53 §3)
export const priceFormSchema = z.object({
  price: z
    .string()
    .nullable()
    .refine((value) => value === null || compareDecimal(value, '0') > 0, 'Informe um preço maior que zero.')
    .refine((value) => value === null || compareDecimal(value, PRICE_MAX) <= 0, 'O preço pode ir até R$ 99.999,9999.'),
})
```

Vazio (`null`) é válido: o vínculo existe sem preço, e "Limpar preço" é `null` (D2).

### 7.3. `types.ts`

```ts
type SupplierItem = z.infer<typeof supplierItemSchema>
type ItemOption = z.infer<typeof itemOptionSchema>
type SupplierItemRef = z.infer<typeof supplierItemRefSchema>

interface PendingLink { item: SupplierItemRef; price: string | null }
interface PendingPrice { itemId: string; price: string | null; page: number } // an item already linked; page = where its row is
interface PendingUnlink { itemId: string; page: number }
interface PendingItemChanges { link: PendingLink[]; setPrice: PendingPrice[]; unlink: PendingUnlink[] }
```

`SupplierItemsBlock` (o tipo do corpo) é o da Purchasing 03.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const SUPPLIER_ITEMS_PAGE_SIZE = 10
export const SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100 // mirror of the API: operations per save
export const SUPPLIERS_PER_ITEM_MAX = 20 // mirror of the API
export const ITEM_SEARCH_MIN_LENGTH = 2
export const ITEM_OPTIONS_LIMIT = 20 // mirror of the API
export const PRICE_SOURCE_LABELS = {
  manual: 'Manual',
  entry: 'Entrada',
  reversal: 'Estorno',
  base_unit_change: 'Unidade alterada',
} as const
export const UNIT_LABELS = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' } as const
```

### 8.2. `service.ts`

```ts
async listSupplierItems(supplierId: string, page: number): Promise<Paginated<SupplierItem>>
// GET /inventory/suppliers/{id}/items?page&page_size=SUPPLIER_ITEMS_PAGE_SIZE, paginatedEnvelope(supplierItemSchema)
async listItemOptions(supplierId: string, search: string): Promise<ItemOption[]>
// GET /inventory/suppliers/{id}/item-options?search=, successEnvelope(itemOptionSchema.array())
```

`updateSupplier` (Purchasing 03) já carrega o bloco `items`.

### 8.3. `utils.ts` (acréscimos, funções puras)

- `formatUnitPrice(price: string, unit: Unit): string` → `R$ 24,50 / L`: `R$ ${formatDecimal(price, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[unit]}` (2 casas no mínimo e até 4 quando o preço as usa).
- `itemMeta(item: SupplierItemRef): string` → `SKU LT-014 · Laticínios`, ou só a categoria sem SKU.
- `priceUpdateText(row): { date: string; source: string } | null`: `formatDate(price_updated_at)` e o rótulo da origem; `null` sem preço.
- `itemsNoun(total)`: "insumo" / "insumos".
- `pendingOperations(changes): number` = `link.length + setPrice.length + unlink.length`.
- `toItemsBlock(changes): { block: SupplierItemsBlock | undefined; index: { link: string[]; set_price: string[]; unlink: string[] } }`: monta o bloco só com o que há (`undefined` sem operação) e devolve, para cada lista, os ids **na ordem enviada**, para traduzir o `{i}` de `items.{bloco}.{i}` de volta ao insumo (§8.7). `link` sem preço omite `price` (o backend entende `None`).
- `toItemErrors(fields, index): Record<string, string>`: lê `items.(link|set_price|unlink).{i}`, e devolve `itemId → mensagem`.
- `effectiveItemCount(supplier.item_count, changes)` = `item_count + link.length − unlink.length`.

### 8.4. Composables de consulta

- `useSupplierItems(supplierId, page)`: `useQuery` com `purchasingKeys.supplierItems(id, page)`, `placeholderData: keepPreviousData`, `refetchOnWindowFocus: false` (mesma razão da Purchasing 03 D3).
- `useItemOptions(supplierId, searchText)`: `refDebounced(searchText, SEARCH_DEBOUNCE_MS)`; só consulta com ao menos `ITEM_SEARCH_MIN_LENGTH` caracteres (`enabled`); chave `purchasingKeys.itemOptions(id, termo)`; `staleTime` 0; `placeholderData: keepPreviousData`.

### 8.5. `usePendingItemChanges()`

Estado do diff local, **fora** do TanStack Query (é estado de formulário). Expõe `changes` (ref de `PendingItemChanges`), `operations` (computed) e as ações, todas respeitando o teto de 100 operações (`canAddOperation`):

| Ação | Regra |
|------|-------|
| `linkItem(item, price)` | Acrescenta em `link` (ordem de inclusão). Recusa se o insumo já está em `link`. Conta como operação nova |
| `setPrice(row, price, page)` | Insumo **já vinculado**: se `price` for igual ao do servidor (`compareDecimal`, ou os dois `null`), remove a operação existente (voltou ao que era); senão grava em `setPrice` com a `page` da linha. Insumo **em `link`**: troca o `price` do `PendingLink`; não cria operação |
| `removeLink(itemId)` | Tira da lista `link` (o insumo some da tabela; nada a desfazer) |
| `unlink(row, page)` | Acrescenta em `unlink` com a `page`; apaga o `setPrice` do mesmo insumo |
| `undoUnlink(itemId)` | Tira de `unlink` |
| `clear()` | Zera tudo (descartar, recarregar, depois do Salvar) |

Cada `itemId` está em **uma** das três listas, no máximo. Uma operação nova só entra se `operations < 100`; mudar o preço de um insumo que já tem operação sempre pode (não aumenta o total).

### 8.6. `useSupplierEditForm` (alterado)

Passa a criar o `usePendingItemChanges()` e a:
- incluir `operations` em `changeCount` e em `isDirty` (`countChanges(baseline, current, operations)`);
- limpar o diff em `discard()` e `reseed()`;
- passar `toItemsBlock(changes).block` para `buildUpdatePayload` e guardar o `index` do envio para traduzir os erros (§8.7).

Antes de enviar, uma checagem local: com `is_active === false` e `link.length > 0`, **não envia** e marca `fields.is_active` = "Fornecedor inativo não aceita novos vínculos. Reative-o ou remova os insumos novos." (o backend recusaria com `SUPPLIER_INACTIVE`, D6).

### 8.7. `useSaveSupplier` (alterado)

Os erros com `field` começando em `items.` viram `SaveFeedback.itemErrors: Record<itemId, string>` (`toItemErrors`), com a mensagem do servidor (que já diz o motivo: "Este insumo já está vinculado ao fornecedor.", "Limite de 20 fornecedores por insumo atingido.", "Insumos produzidos não têm fornecedor.", "Este insumo não está vinculado ao fornecedor."). `ITEM_INACTIVE` e `ITEM_NOT_FOUND` trazem a mensagem do servidor na linha. Em todos, as outras operações pendentes **continuam** no diff (nada foi gravado, tudo ou nada): o usuário corrige a linha (ou a remove) e salva de novo. O `focus` aponta para o primeiro insumo com erro.

---

## 9. Componentes

### 9.1. `SupplierItemsSection.vue`

`<section aria-labelledby="supplier-items-title">` dentro de um cartão, depois do cartão de vendedores. Props: `supplierId`, `itemCount` (do fornecedor), `supplierActive` (o valor **atual** da Situação no formulário), `changes` (`v-model:changes`), `errors: Record<itemId, string>`. Estrutura:

1. `BaseSectionHeader` `Package`, título "Insumos e preços", descrição "Preço na unidade de exibição do insumo. Entradas com este fornecedor também atualizam o preço.", e à direita um `BaseBadge` "N insumos" / "1 insumo" (`effectiveItemCount`; `aria-live="polite"`).
2. `ItemSearchField`.
3. `SupplierItemsTable` + `BaseTableFooter` (`page-size` 10, `count` e `total` do **servidor**, `noun` `itemsNoun`; só com dados).
4. `SupplierPriceDialog`, aberto pela seção (a tabela e a busca só pedem).

Orquestra: guarda `page` local; abre o diálogo com `{ mode: 'link', item }` (vinda da busca) ou `{ mode: 'edit', row }` (lápis ou "Informar preço"); ao confirmar, chama `linkItem` ou `setPrice`. **Depois de vincular**, volta à página 1 (onde as linhas novas aparecem, §9.2) e anuncia ao leitor de tela "{nome} será vinculado ao salvar." Quando uma página some (a última linha da última página foi desvinculada e salvou) volta à última existente.

Com erros em linhas de outra página, a seção leva à página da primeira (`PendingPrice.page` e `PendingUnlink.page`; as linhas novas estão sempre na 1) e foca a linha.

### 9.2. `SupplierItemsTable.vue`

`BaseTable` dentro do cartão (borda e raio da tabela somem), `caption` "Insumos e preços do fornecedor". Linhas, na ordem: **as linhas novas do diff** (`changes.link`, só na página 1, antes das do servidor) e as linhas da página.

| Coluna | Conteúdo |
|--------|----------|
| Insumo | Nome em negrito (`truncate`, `title`) com o selo "Inativo" se `!item.is_active`; embaixo `itemMeta`. Linha nova: selo "Novo". Linha com erro: a mensagem em vermelho sob o nome (`role="alert"`) |
| Preço (à direita) | `formatUnitPrice(price, item.unit)`; sem preço: "Sem preço" em cinza e o botão de texto vermelho "Informar preço" embaixo. Preço pendente: o novo valor com o selo "Alterado" |
| Última atualização | `formatDate(price_updated_at)` e embaixo a origem (`PRICE_SOURCE_LABELS`); "—" sem preço. Linha com preço pendente ou nova: "Ao salvar" |
| Ações (rótulo só para leitores de tela) | Lápis "Editar preço de {nome}" e lixeira "Desvincular {nome}" |

- **Desvincular** é imediato e **desfazível**, sem confirmação (D3): a linha fica esmaecida com "Será desvinculado ao salvar. O histórico de preço continua." e os ícones dão lugar ao botão "Desfazer". Numa linha **nova**, a lixeira remove a linha do diff.
- Linhas desvinculadas e linhas novas continuam aparecendo; o rodapé e a paginação são os do servidor.
- Os botões que criariam operação nova ficam desabilitados com 100 operações pendentes (§9.5).
- **Celular** (`useMediaQuery('(max-width: 639px)')`): cartões com nome, meta, preço, atualização e os mesmos botões; sem rolagem horizontal.

### 9.3. `ItemSearchField.vue`

`BaseCombobox` (`search-only`) com `placeholder` "Buscar insumo por nome ou SKU para vincular", `aria-label` "Buscar insumo para vincular", `hint` "Digite ao menos 2 letras.", `emptyText` "Nenhum insumo encontrado." e `loading`. Cada resultado: rótulo = nome; descrição = `itemMeta`; **desabilitado** com a descrição acrescida de "· Já vinculado" quando `is_linked` **ou** o insumo está em `changes.link`, e de "· Limite de 20 fornecedores" quando `at_supplier_limit` e não vinculado. Com 20 resultados, um texto pequeno sob o campo diz "Refine a busca para ver outros insumos." Escolher um resultado emite `select(option)`; o campo se limpa.

Estados do campo:

| Situação | O campo |
|----------|---------|
| `supplierActive === false` | Desabilitado, com a dica "Reative o fornecedor para vincular novos insumos." (quem muda a Situação para Ativo no mesmo formulário libera o campo, D6) |
| 100 operações pendentes | Desabilitado, com a dica "Limite de 100 alterações de insumos por salvamento. Salve para continuar." |
| Erro na busca | Lista vazia com o texto "Não foi possível buscar os insumos." |

### 9.4. `SupplierPriceDialog.vue`

`BaseDialog` `size="sm"`, título **"Editar preço"**. Props: `mode` (`'link' | 'edit'`), `item` (`SupplierItemRef`), `price` (valor atual ou `null`), `open`. Emite `confirm(price)`.

- Descrição: o nome do insumo e `itemMeta`.
- `BaseField` "Preço por {unidade}" (`UNIT_LABELS[item.unit]`) com `BaseDecimalInput` (`places` 4, `suffix` "R$", `alignEnd`), `aria-describedby` para a dica "Opcional. É o preço na unidade de exibição do insumo ({unidade}). Só é gravado ao salvar o fornecedor."
- Validação do `priceFormSchema` ao confirmar; erro sob o campo.
- Botão de texto **"Limpar preço"**, visível quando o campo tem valor (esvazia o campo).
- Rodapé: "Cancelar" (secundário) e o primário: **"Vincular"** (`mode: 'link'`) ou **"Aplicar"** (`mode: 'edit'`). No modo `link`, cancelar **não** vincula.
- O foco inicial vai ao campo de preço; Enter confirma.

### 9.5. Limites e estados sem frame (desenho mínimo)

| Estado | Mostra |
|--------|--------|
| Sem insumos vinculados e sem pendências | No lugar das linhas: "Nenhum insumo vinculado." e "Use a busca acima para vincular o primeiro insumo." |
| Carregando | Linhas esqueleto; busca já utilizável |
| Erro ao carregar a tabela | `BaseAlert danger` com a mensagem do servidor e "Tentar novamente"; o resto do formulário segue editável |
| Fornecedor inativo | Busca desabilitada (§9.3); lápis e lixeira seguem (corrigir preço e desvincular são permitidos, Inventory 53 §6.2) |
| Insumo inativo na tabela | Selo "Inativo" no nome; lápis e lixeira seguem |
| Insumo com 20 fornecedores | "Limite de 20 fornecedores" no resultado, desabilitado |
| 100 alterações pendentes | Busca, "Informar preço" e lixeiras desabilitados, com a dica do §9.3; o lápis das linhas que já têm operação segue |
| Alterações em outra página | Contadas na barra de ações da Purchasing 03; a linha reaparece (esmaecida ou com "Alterado") quando o usuário volta à página dela |
| Falha ao salvar uma linha | Mensagem do servidor sob o nome do insumo; a seção leva o usuário à primeira linha com erro |

---

## 10. Ações e erros

| Situação | `code` | Tela |
|----------|--------|------|
| Vincular insumo já vinculado (corrida) | `SUPPLIER_ITEM_ALREADY_LINKED` | Mensagem do servidor na linha nova; o usuário a remove |
| Insumo inativado, produzido ou removido depois da busca | `ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `ITEM_NOT_FOUND` | Mensagem do servidor na linha |
| Insumo chegou a 20 fornecedores | `ITEM_SUPPLIER_LIMIT_REACHED` | Mensagem do servidor na linha |
| Vínculo removido por outra pessoa (preço ou desvínculo pendente) | `SUPPLIER_ITEM_NOT_FOUND` | Mensagem do servidor na linha; "Desfazer" ou "Descartar alterações" |
| Vincular com a Situação "Inativo" | `SUPPLIER_INACTIVE` (`field=is_active`) | Sob a Situação (Purchasing 03); checado antes de enviar (§8.6) |
| Preço inválido (cliente recusa antes) | `VALIDATION_ERROR` com `items.link.{i}.price` | Se vier: mensagem na linha |
| Muitas operações, insumo repetido (não deve acontecer pela tela) | `VALIDATION_ERROR` com `field=items` | Alerta geral |
| Demais (rede, 5xx, `FORBIDDEN_ROLE`) | — | Alerta geral da Purchasing 03; o diff continua intacto |

Nada é gravado antes do Salvar; descartar, recarregar (`SUPPLIER_CHANGED`) e sair sem salvar limpam o diff (a Purchasing 03 já confirma esses passos).

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O diff de vínculos é estado local (`usePendingItemChanges`), enviado como diferença | A tabela é paginada: a tela não tem a lista completa para mandar (Inventory 53 §4.1, Revisão 1) |
| D2 | Preço opcional: vincular sem preço e "Limpar preço" são permitidos | F-03/F-04 e a Inventory 53 (`price` opcional; `null` limpa) |
| D3 | Desvincular é desfazível e sem confirmação | Só vale no Salvar, que já tem confirmações; o histórico do par fica, e a linha diz isso |
| D4 | 10 insumos por página (o frame mostra 6 de 12 como exemplo) | O Editar passa a ter uma tabela útil sem paginar demais; a API aceita até 100 |
| D5 | Depois de vincular, volta à página 1 e as linhas novas aparecem ali, antes das do servidor | O usuário vê o insumo "entrar na tabela" (Rodada 1, ajuste 3) mesmo vindo de outra página; sem inventar posição na ordem por nome |
| D6 | Vincular exige a Situação "Ativo" **no formulário**, não no gravado | O backend avalia pela situação final da gravação (Inventory 53 §4.1): reativar e vincular juntos é aceito |
| D7 | Cada pendente guarda a página da sua linha | Para levar o usuário à linha com erro sem consultar de novo |
| D8 | Vínculo e preço seguem "o último valor vence": a tela não avisa de Entrada ocorrida durante a edição | Inventory 52 §2.4 e decisão 9: o `updated_at` do fornecedor não muda com a Entrada |
| D9 | `refetchOnWindowFocus: false` na tabela e na carga | Mesma razão da Purchasing 03 D3: a tela parte de uma fotografia |

## 12. Ajustes em outras specs e docs (ao concluir)

- Purchasing 03 §9.1 e §8.5: o ponto de encaixe passa a conter a seção (nota de revisão na 03 se o texto divergir ao implementar).
- `docs/purchasing/CHANGELOG.md` e `SUMMARY.md` (fim da série: Fornecedores 100% no frontend; pendente: fornecedor no detalhe do insumo e na Nova movimentação).
- `frontend/src/features/purchasing/README.md`.
- `specs/purchasing/README.md`: situação das quatro specs.
- Skill `verify`: fluxo "vincular, corrigir preço, desvincular, salvar" no roteiro da série.

---

## 13. Critérios de aceite

- [x] O cartão "Insumos e preços" mostra a tabela com nome, SKU e categoria, preço "R$ 24,50 / L", data e origem, lápis e lixeira, como o frame 03.
- [x] Insumo sem preço mostra "Sem preço" e "Informar preço", que abre o diálogo.
- [x] A busca encontra insumos da empresa por nome ou SKU; escolher um abre "Editar preço"; confirmar põe o insumo na tabela com o selo "Novo"; cancelar não vincula.
- [x] "Já vinculado" e "Limite de 20 fornecedores" aparecem desabilitados na busca.
- [x] Corrigir preço, vincular e desvincular só gravam no "Salvar alterações" e contam na barra ("N alterações pendentes").
- [x] Desvincular é desfazível; "Descartar alterações" limpa tudo.
- [x] O Salvar envia um único `PATCH` com `items.link`, `items.set_price` e `items.unlink` só com o que mudou, `expected_updated_at` e nada de insumos fora da diferença.
- [x] Voltar o preço ao valor original remove a alteração da contagem.
- [x] Erro de uma linha aparece sob o insumo certo (inclusive vindo de outra página) e nada é gravado; as outras alterações continuam pendentes.
- [x] Fornecedor inativo: busca desabilitada com a dica; reativar na Situação a libera; vincular com Situação "Inativo" é barrado antes de enviar.
- [x] Paginação do servidor funciona com alterações pendentes (linhas voltam como estavam).
- [x] Tablet e celular sem rolagem horizontal (390 px).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` passam.
- [x] Verificação visual contra o frame `2085:1535` em 1280, 768 e 390 px (skill `verify`; API simulada se preciso, "não verificado" para a pilha real).

## 14. Casos de teste

**`utils.test.ts`**
1. `formatUnitPrice("24.5000", "l")` → `R$ 24,50 / L`; `"0.0125"` → `R$ 0,0125 / kg`; `"1234.5"` → `R$ 1.234,50 / kg`.
2. `itemMeta`: com e sem SKU.
3. `priceUpdateText`: data e origem; `null` sem preço; os quatro rótulos de origem.
4. `toItemsBlock`: sem operação → `block: undefined`; com as três listas → o bloco e o `index` na ordem enviada; `link` sem preço omite `price`; `set_price` com `null` mantém a chave.
5. `toItemErrors`: `items.link.1.item_id` e `items.unlink.0.item_id` viram o `itemId` certo; campo desconhecido é ignorado.
6. `effectiveItemCount`: soma os `link` e subtrai os `unlink`.

**`composables/usePendingItemChanges.test.ts`**
7. `linkItem` acrescenta; repetir o mesmo insumo é recusado.
8. `setPrice` de insumo vinculado grava a operação com a página; voltar ao preço original a remove; `null` igual a `null` a remove.
9. `setPrice` de insumo em `link` troca o preço sem criar operação.
10. `removeLink` tira da lista; `unlink` apaga o `setPrice` do mesmo insumo; `undoUnlink` desfaz.
11. Um insumo nunca aparece em duas listas.
12. Com 100 operações, `linkItem` e `unlink` novos são recusados; mudar o preço de quem já tem operação funciona.
13. `clear` zera tudo.

**`schemas/supplier-price.schema.test.ts`**
14. `null` é válido; `"0"` e `"0.0000"` → "Informe um preço maior que zero."; `"99999.9999"` válido; `"100000"` → "O preço pode ir até R$ 99.999,9999.".

**`service.test.ts`**
15. `listSupplierItems` chama `/inventory/suppliers/{id}/items` com `page` e `page_size=10`; id com caractere especial passa por `encodeURIComponent`.
16. `listItemOptions` chama `.../item-options?search=`; aceita `is_linked` e `at_supplier_limit`.
17. Resposta com preço sem origem (`price: null`, `price_source: null`) é aceita; origem desconhecida falha na validação.

**`components/SupplierItemsTable.test.ts`**
18. Mostra nome, "SKU LT-014 · Laticínios", preço, data e origem.
19. Sem preço: "Sem preço" e "Informar preço" (emite `edit-price`).
20. Insumo inativo mostra o selo "Inativo".
21. Linha nova (do diff) aparece antes das do servidor com "Novo" e "Ao salvar"; a lixeira dela emite `remove-link`.
22. Preço pendente mostra o valor novo com "Alterado".
23. Desvínculo pendente esmaece a linha, mostra "Será desvinculado ao salvar. O histórico de preço continua." e "Desfazer".
24. Erro da linha aparece sob o nome com `role="alert"`.
25. Com o limite de operações, "Informar preço" e a lixeira de linhas sem operação ficam desabilitados.
26. `phone` renderiza cartões.

**`components/ItemSearchField.test.ts`**
27. Um termo de 1 letra não consulta e mostra "Digite ao menos 2 letras.".
28. Resultado `is_linked` e resultado já em `changes.link` ficam desabilitados com "Já vinculado".
29. `at_supplier_limit` fica desabilitado com "Limite de 20 fornecedores".
30. Escolher um resultado emite `select` e limpa o campo.
31. `supplierActive: false` desabilita o campo com "Reative o fornecedor para vincular novos insumos."; com 100 operações, a dica do limite.
32. 20 resultados mostram, sob o campo, "Refine a busca para ver outros insumos.".

**`components/SupplierPriceDialog.test.ts`**
33. Modo `link`: título "Editar preço", botão "Vincular"; confirmar com o campo vazio emite `confirm(null)`.
34. Modo `edit`: botão "Aplicar"; parte do preço atual; "Limpar preço" esvazia o campo e confirmar emite `null`.
35. Preço zero mostra "Informe um preço maior que zero." e não emite.
36. Digitar "24,5" emite `"24.5000"` (texto de ponto fixo com as 4 casas do `BaseDecimalInput`), nunca número.
37. Cancelar não emite `confirm`; Enter confirma.
38. O rótulo mostra a unidade do insumo ("Preço por L").

**`components/SupplierItemsSection.test.ts`**
39. Mostra o selo "12 insumos"; vincular um insumo o leva a "13 insumos"; desvincular, a "11".
40. Escolher um insumo na busca abre o diálogo; confirmar o coloca na tabela, volta à página 1 e anuncia "{nome} será vinculado ao salvar.".
41. Editar o preço de uma linha do servidor marca "Alterado" e conta na barra; voltar ao valor original some.
42. Trocar de página e voltar mantém as alterações pendentes das linhas.
43. Sem insumos: "Nenhum insumo vinculado."; erro de carga: "Tentar novamente" e o resto do formulário editável.
44. Erro de linha vindo de outra página leva à página da linha e a destaca.

**`composables/useSupplierEditForm.test.ts` e `useSaveSupplier.test.ts` (acréscimos)**
45. As operações de insumo entram em `changeCount` e em `isDirty`; `discard` e `reseed` as limpam.
46. O corpo do `PATCH` traz `items` só com operações, e `expected_updated_at` sempre.
47. `ITEM_SUPPLIER_LIMIT_REACHED` com `items.link.0.item_id` → `itemErrors[itemId]` com a mensagem do servidor; o diff continua.
48. `SUPPLIER_ITEM_NOT_FOUND` em `items.set_price.0.item_id` e `items.unlink.0.item_id` → o insumo certo.
49. Com `is_active: false` e um `link` pendente, não envia e marca `fields.is_active`.
50. Reativar (`is_active: true`) e vincular na mesma gravação envia os dois.
