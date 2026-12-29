# Inventory 56 — Fornecedores no detalhe do insumo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (rotas por par e `GET /items/{item_id}/suppliers`); [Purchasing 04](../../purchasing/completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (diálogo "Editar preço", rótulos de origem, `UnitPrice`); a tela `ItemDetailView` e o cartão dos fardos de hoje, como padrão visual |
| Bloqueia     | — (a [Transactions 23](../../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md) liga a esta tela por um link, mas não depende dela) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-01, I-02 e I-05; **sem frame no Figma**: desenho mínimo aprovado pelo usuário em 2026-12-19 (§3) |

> **Revisão 1 (2026-12-19) — implementação:** (1) `ItemSuppliersCard` não recebe a prop `canEdit` (§9.1): o cartão só é montado no ramo de quem edita. (2) Os diálogos de vincular e de preço recebem a função `submit` do cartão (uma só instância de `useItemSupplierActions`, para a trava "uma ação por vez" valer entre os três) e **não fecham sozinhos**: fecham quando o resultado é `outcome`; erro mantém aberto (§9.3 e §9.4). (3) `SupplierPriceDialog` abre já com o preço atual (o `watch` da abertura é `immediate`). (4) Apoio novo: `components/item-suppliers.fixtures.ts` (dados fictícios dos testes e da story). (5) Casos 42 e 43 viraram um teste; o 46 cobre o fluxo inteiro de vincular (busca, escolha, envio, aviso e foco); o `BaseIconButton` desabilitado usa `aria-disabled`, e os testes olham isso. (6) O foco volta ao botão ou ao lápis depois de um atraso de 50 ms (o diálogo devolve o foco ao desmontar). (7) Verificado: Vitest inteiro (3265 testes), `vue-tsc -p tsconfig.app.json` e lint sem achados; **navegador e pilha real: não verificado** (fica para a verificação final da série, skill `verify`).

> **Revisão 2 (2026-12-20) — cadastro:** o cadastro do insumo também escolhe fornecedores, gravados junto do insumo ([Inventory 58](./SPEC-58-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) e [59](./SPEC-59-FRONT-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md)). Esta tela não muda.

## 1. Objetivo

No detalhe do insumo (`/estoque/:itemId`), admin e estoquista passam a **ver os fornecedores vinculados** com o preço de cada um (na unidade de exibição), a origem e a data da última mudança de preço (I-01, I-05), e a **vincular** um fornecedor, **editar o preço à mão** e **desvincular** (I-02), pelas rotas por par da Inventory 53. Cada ação grava na hora, sem depender do "Salvar alterações" do insumo (padrão dos fardos).

## 2. Escopo

**Dentro:** cartão "Fornecedores" no `ItemDetailView`, depois do cartão dos fardos e antes do histórico (decisão do usuário, 2026-12-19); diálogos "Vincular fornecedor" (busca de fornecedor ativo + preço opcional), "Editar preço" e a confirmação "Desvincular"; leitura e escrita por par na feature `inventory` (service, schemas, composables e chaves próprios, D1); estados carregando, vazio, erro com "Tentar novamente", sem permissão, insumo inativo, limite de 20, fornecedor inativo e insumo produzido; erros da API por `code` (§10).

**Fora:** histórico completo de preços (a API não tem rota de leitura; a tela mostra só a **última** mudança; lista e análise de preços ficam para a Onda 3, [acordo](../../../docs/purchasing/ACORDO.md)); fornecedor na Entrada ([Transactions 23](../../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md)); telas de Fornecedores (`/estoque/fornecedores`, Purchasing 01 a 04: o vínculo feito lá aparece aqui na próxima leitura); vendedor e telefone (o cartão mostra só `primary_vendor_name`, Inventory 53 §5); cozinheiro e aparelho compartilhado (D11); rota nova: nenhuma.

## 3. Inventário do Figma

**Não há frame** (decisão do usuário, 2026-12-19: mudança pequena que não altera o design do sistema). O desenho abaixo foi proposto e **aprovado** (numeração, posição, desvincular com confirmação). Referências visuais aprovadas: o cartão "Como este insumo é comprado?" (`ItemPackagesList`: cabeçalho, contador, linhas com borda, botão tracejado no fim) e a linha de preço da tabela "Insumos e preços" do Editar fornecedor (Fornecedores 03, `2085:1535`).

| Bloco | Desenho | Origem do padrão |
|-------|---------|------------------|
| Cabeçalho | `BaseSectionHeader` com `Store`, "Fornecedores" e "Preço por {unidade} de exibição do insumo. Entradas com fornecedor também atualizam o preço." (proposto, adaptado do Fornecedores 03) | `ItemPackagesList` |
| Contador | "N de 20 fornecedores" ("1 de 20 fornecedores"), à direita da linha "Fornecedores vinculados" (proposto) | contador dos fardos |
| Linha | Nome em negrito (`truncate`, `title`) com selo "Inativo" quando `!supplier.is_active`; embaixo "Vendedor: {primary_vendor_name}" (omitido sem vendedor); à direita o preço `R$ 24,50 / kg` e, embaixo, "12/12/2026 · Entrada"; depois o lápis "Editar preço de {nome}" e a lixeira "Desvincular {nome}". Fornecedor inativo: fundo `surface-muted` | `PackageRow`; "Última atualização" de `SupplierItemsTable` |
| Sem preço | "Sem preço" em cinza e botão de texto vermelho "Informar preço" (abre "Editar preço"); data "—" | `SupplierItemsTable` (Purchasing 04 §9.2) |
| Fim do cartão | Botão tracejado "Vincular fornecedor" | `ItemPackagesList` |
| Celular | Cada linha empilha: nome e selo, vendedor, preço e data, ações; sem rolagem horizontal | `flex-col md:flex-row` |

Divergência intencional: só a lista não ter paginação (no máximo 20 linhas, `api-contract.md` §4.7).

### 3.1. Estados (desenho mínimo)

| Estado | Mostra |
|--------|--------|
| Carregando | Três `BaseSkeleton`; "Vincular fornecedor" desabilitado |
| Vazio | "Nenhum fornecedor vinculado." e "Vincule um fornecedor para guardar o preço dele e usá-lo nas Entradas e nas compras." (proposto) |
| Erro ao carregar | `BaseAlert` danger com a mensagem do servidor (ou "Não foi possível carregar os fornecedores.") e "Tentar novamente"; o resto da tela segue |
| Sem permissão | `403 FORBIDDEN_ROLE`: a sessão é relida (`lostTheRole`); sem o papel, "Acesso negado". O cozinheiro nunca chega aqui (ramo próprio) |
| Insumo inativo | Lê normalmente; "Vincular fornecedor" desabilitado com a dica "Reative o insumo para vincular fornecedores." (editar preço e desvincular seguem) |
| 20 fornecedores | Botão desabilitado com a dica "Limite de 20 fornecedores por insumo atingido." |
| Fornecedor inativo | Selo "Inativo"; editar preço e desvincular seguem permitidos (Inventory 53 §6.2); não entra na busca de vincular |
| Insumo produzido (`kind === 'semi_prepared'`) | No lugar do cartão, nota no cartão dos fardos: "Insumos produzidos não têm fornecedor." Nada é lido da API (a rota recusaria) |
| Ação em andamento | Lápis, lixeira e botão tracejado desabilitados; nenhuma ação em paralelo (como `usePackageActions`) |

## 4. Estrutura de arquivos

Todos em `frontend/src/features/inventory/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/item-supplier.schema.ts` (+ `.test.ts`, casos 1 a 4) | criar | `itemSupplierSchema`, `supplierOptionSchema` (§7.1) |
| `schemas/item-supplier-form.schema.ts` | criar | Formulário do preço e do vínculo (§7.2) |
| `components/item-suppliers.fixtures.ts` | criar | Fornecedores fictícios dos testes e da story (apoio) |
| `types.ts` | alterar | `ItemSupplier`, `SupplierOption`, `SupplierPriceSource` (§7.3) |
| `constants.ts` | alterar | `inventoryKeys.itemSuppliers` e `supplierSearch`, limites, rótulos de origem, textos (§8.1) |
| `service.ts` (+ `.test.ts`, casos 5 a 12) | alterar | `listItemSuppliers`, `searchSuppliers`, `linkSupplier`, `setSupplierPrice`, `unlinkSupplier` (§8.2) |
| `utils.ts` (+ `.test.ts`, casos 13 a 16) | alterar | `formatSupplierPrice`, `priceUpdateText`, `supplierCountText` (§8.3) |
| `composables/useItemSuppliers.ts`, `useSupplierSearch.ts` | criar | Consulta e busca (§8.4) |
| `composables/useItemSupplierActions.ts` (+ `.test.ts`, casos 17 a 30) | criar | Vincular, editar preço e desvincular, com confirmação e erros por `code` (§8.5) |
| `components/ItemSuppliersCard.vue` (+ `.test.ts`, casos 31 a 46) | criar | O cartão (§9.1) |
| `components/ItemSupplierRow.vue` | criar | Uma linha (§9.2) |
| `components/LinkSupplierDialog.vue` (+ `.test.ts`, casos 47 a 54) | criar | §9.3 |
| `components/SupplierPriceDialog.vue` (+ `.test.ts`, casos 55 a 58) | criar | §9.4 |
| `views/ItemDetailView.vue` | alterar | Monta o cartão depois do dos fardos; nota do insumo produzido; repassa avisos (§9.5) |
| `views/ItemDetailView.test.ts` (casos 59 a 63), `ItemDetailView.stories.ts` | alterar | O `beforeEach` e a story simulam `listItemSuppliers` |
| `README.md` | alterar | Linhas de `components/`, `composables/`, `schemas/` e `service.ts` (AGENT §5) |

**Código de produção fora desta lista: nenhum** (nada em `backend/`, `shared/` ou outra feature).

**Testes existentes que a mudança quebra** (conferidos com `grep`):
- `ItemDetailView.test.ts` (o `beforeEach` simula o `inventoryService` método a método): sem o spy novo, a consulta do cartão vai à rede e cai no estado de erro, que o alerta de outros testes (`getByRole('alert')`) pode encontrar. **Fazer:** `vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([])` no `beforeEach` e ajustar só os testes cuja contagem de `alert`/`status` mudar.
- `ItemDetailView.stories.ts` (pré-carrega o cache com `setQueryData`): o cartão lê com `staleTime: 0` e refaz a consulta ao montar. **Fazer:** na `render` da story, `inventoryService.listItemSuppliers = async () => SUPPLIERS` (dois fictícios, um inativo).
- Outras features que importam o detalhe: nenhuma.

## 5. Rota e navegação

Nenhuma rota nova. O cartão vive em `ITEM_DETAIL_ROUTE_NAME` (`estoque-insumo`), só de admin e estoquista no menu e na rota (Inventory 34). O link "Vincular no detalhe do insumo" da Transactions 23 chega aqui pelo nome da rota.

## 6. Contrato consumido

Prefixo `/api/v1/inventory`. Todas as rotas são de `InventoryWriterContext`: **admin e estoquista; o cozinheiro recebe `403 FORBIDDEN_ROLE`** ([Inventory 53 §4](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md)).

| Chamada | Query ou corpo | Resposta | Erros tratados |
|---------|----------------|----------|----------------|
| `GET /items/{item_id}/suppliers` | — | `SuccessResponse[list[ItemSupplierOut]]` (até 20; ativos primeiro, depois nome do fornecedor) | `ITEM_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx |
| `GET /suppliers` | `search`, `status=active`, `page=1`, `page_size=20` | `PaginatedResponse[SupplierListOut]` (nome ou vendedor, sem acento) | `FORBIDDEN_ROLE`, rede, 5xx |
| `POST /suppliers/{supplier_id}/items` | `{ item_id, price }` (`price` texto de ponto fixo até 4 casas, ou `null`) | `201`, `SuccessResponse[SupplierItemOut]` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_ALREADY_LINKED`, `SUPPLIER_INACTIVE`, `ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `ITEM_SUPPLIER_LIMIT_REACHED`, `VALIDATION_ERROR`, `FORBIDDEN_ROLE` |
| `PATCH /suppliers/{supplier_id}/items/{item_id}` | `{ price }` (a chave é obrigatória; `null` limpa) | `200`, `SuccessResponse[SupplierItemOut]` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_NOT_FOUND`, `VALIDATION_ERROR`, `FORBIDDEN_ROLE` |
| `DELETE /suppliers/{supplier_id}/items/{item_id}` | — | `204` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_NOT_FOUND`, `FORBIDDEN_ROLE` |

`ItemSupplierOut` (conferido em `backend/src/modules/inventory/schemas/suppliers.py`): `price` (texto, R$ por **unidade de exibição**, 4 casas, ou `null`), `price_updated_at` (ou `null`), `price_source` (`manual`, `entry`, `reversal`, `base_unit_change`, ou `null`), `supplier { id, name, is_active }`, `primary_vendor_name` (ou `null`), `unit` (a de exibição do insumo, a do `price`) e `linked_at`. A resposta de `POST` e `PATCH` é `SupplierItemOut` (outro formato, com `item`); a tela **não a usa**: depois de cada gravação relê a lista (D5).

### 6.1. Códigos de erro e mensagem na tela

Mensagens do servidor (Inventory 52 e 53) valem quando a coluna "Tela" diz "servidor".

| `code` | Quando | Tela |
|--------|--------|------|
| `FORBIDDEN_ROLE` | Papel perdido depois de abrir a tela | `lostTheRole()` (`useItemCache`): sem o papel, "Acesso negado" |
| `ITEM_NOT_FOUND` | O insumo foi excluído | "Insumo não encontrado" (relê o insumo, `cache.refresh`) |
| `SUPPLIER_NOT_FOUND` | O fornecedor sumiu entre a busca e o envio | Aviso vermelho "Este fornecedor não existe mais."; relê a lista |
| `SUPPLIER_ITEM_ALREADY_LINKED` | Vínculo criado por outra pessoa (corrida) | Aviso vermelho "Este fornecedor já está vinculado ao insumo."; relê; o diálogo fecha |
| `SUPPLIER_ITEM_NOT_FOUND` | Vínculo removido por outra pessoa (preço ou desvincular) | Aviso vermelho "Este fornecedor não está mais vinculado ao insumo."; relê; o diálogo fecha |
| `SUPPLIER_INACTIVE` | Fornecedor inativado entre a busca e o envio | Mensagem do servidor no diálogo ("Este fornecedor está inativo. Reative-o antes de continuar."); segue aberto para escolher outro |
| `ITEM_INACTIVE` | Insumo inativado em outra aba | Aviso vermelho com a mensagem do servidor; relê o insumo e a lista |
| `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | Só tela velha (o insumo virou produzido) | Aviso vermelho com a mensagem do servidor; relê o insumo |
| `ITEM_SUPPLIER_LIMIT_REACHED` | O 20º vínculo chegou antes | Aviso vermelho com a mensagem do servidor; relê a lista |
| `VALIDATION_ERROR` (`price`) | Preço recusado (o cliente valida antes; só uma regra nova chegaria aqui) | Mensagem sob o campo de preço do diálogo |
| rede, 5xx, demais | — | No diálogo: "Não foi possível salvar. Tente novamente." (proposto); nada muda na lista |

## 7. Schemas

### 7.1. `schemas/item-supplier.schema.ts` (espelha a Inventory 53 §5)

- `itemSupplierSchema`: `price` (`z.string().nullable()`, R$ por unidade de exibição, 4 casas), `price_updated_at` (`iso.datetime({ offset: true })` nulo), `price_source` (`z.string().nullable()`, texto de propósito, D6), `supplier` (`{ id: uuid, name: min(1), is_active }`), `primary_vendor_name` (nulo), `unit` (`unitSchema` de `common.schema`), `linked_at` (`iso.datetime({ offset: true })`).
- `supplierOptionSchema` (linha de `GET /suppliers`, só o que a busca precisa): `id`, `name`, `is_active`, `primary_vendor: { name } | null`.

`price_source` é `z.string().nullable()` e **não** `z.enum`: um enum fechado numa feature que lê API compartilhada derruba a tela inteira quando o backend ganha um valor (aprendizado `purchasing/learn/2026-12-18-frame-fields-missing-from-api.md`). Os quatro valores conhecidos viram o tipo `SupplierPriceSource` (§7.3) e o mapa de rótulos (§8.1); valor fora do mapa mostra "Alterado".

### 7.2. `schemas/item-supplier-form.schema.ts`

`SUPPLIER_PRICE_MAX = '99999.9999'` (espelho de `UnitPrice`, Inventory 53 §3). `supplierPriceFormSchema`: `price` string nula; `null` é válido (o vínculo fica sem preço); senão `compareDecimal(value, '0') > 0` ("Informe um preço maior que zero.") e `compareDecimal(value, SUPPLIER_PRICE_MAX) <= 0` ("O preço pode ir até R$ 99.999,9999.") (`compareDecimal` de `@/shared/utils/decimal`). `linkSupplierFormSchema` = o anterior + `supplierId: z.uuid('Escolha o fornecedor.')`. Os textos são os do "Editar preço" da Purchasing 04 §7.2 (aprovados); `BaseDecimalInput` com `:places="4"` já impede mais de 4 casas.

### 7.3. `types.ts` (acréscimos)

`SupplierPriceSource = 'manual' | 'entry' | 'reversal' | 'base_unit_change'`; `ItemSupplier` e `SupplierOption` (de `z.infer`).

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

- `SUPPLIERS_PER_ITEM_MAX = 20` (espelho da API, Inventory 53 §6.2), `SUPPLIER_SEARCH_MIN_LENGTH = 2`, `SUPPLIER_SEARCH_SIZE = 20`, `SUPPLIER_SEARCH_DEBOUNCE_MS = 300`.
- `PRICE_SOURCE_LABELS`: `manual` "Manual", `entry` "Entrada", `reversal` "Estorno", `base_unit_change` "Unidade alterada"; `PRICE_SOURCE_FALLBACK = 'Alterado'`. Cópia **intencional** dos da `purchasing` (D1).
- `ITEM_SUPPLIER_NOTICES`: `linked` "Fornecedor vinculado.", `priceSaved` "Preço atualizado.", `unlinked` "Fornecedor desvinculado.", `supplierGone` "Este fornecedor não existe mais.", `alreadyLinked` "Este fornecedor já está vinculado ao insumo.", `notLinked` "Este fornecedor não está mais vinculado ao insumo."; `ITEM_SUPPLIERS_LOAD_ERROR` "Não foi possível carregar os fornecedores."; `ITEM_SUPPLIER_SAVE_ERROR` "Não foi possível salvar. Tente novamente."
- `inventoryKeys.itemSuppliers(itemId)` = `['inventory', 'item', itemId, 'suppliers']` e `supplierSearch(term)` = `['inventory', 'supplier-search', term]` (sob `'inventory'`, para qualquer escrita do estoque recarregá-las).

### 8.2. `service.ts` (acréscimos ao `inventoryService`; cada chamada valida com zod)

| Função | Chamada |
|--------|---------|
| `listItemSuppliers(itemId)` | `GET /inventory/items/{itemId}/suppliers` → `ItemSupplier[]` |
| `searchSuppliers(term)` | `GET /inventory/suppliers` com `search`, `status: 'active'`, `page_size: 20` → `SupplierOption[]` (só `data`) |
| `linkSupplier(supplierId, itemId, price)` | `POST /inventory/suppliers/{supplierId}/items` com `{ item_id, price }` → `void` (o corpo é descartado, D5) |
| `setSupplierPrice(supplierId, itemId, price)` | `PATCH /inventory/suppliers/{supplierId}/items/{itemId}` com `{ price }` (a chave sempre vai; `null` limpa) → `void` |
| `unlinkSupplier(supplierId, itemId)` | `DELETE` na mesma rota → `void` |

Ids por `encodeURIComponent`.

### 8.3. `utils.ts` (acréscimos, puras)

`formatSupplierPrice(price, unit)` → `"R$ 24,50 / kg"` (`formatDecimal`, `minPlaces: 2`, `maxPlaces: 4`, `UNIT_LABELS[unit]`; `null` → `"Sem preço"`); `priceUpdateText(row)` → `{ date: "12/12/2026", source: "Entrada" }` (`null` sem preço ou sem data; origem desconhecida → "Alterado"); `supplierCountText(count)` → `"1 de 20 fornecedores"`, `"3 de 20 fornecedores"`.

### 8.4. Consultas

- `useItemSuppliers(itemId, enabled)`: `useQuery` em `inventoryKeys.itemSuppliers(id)`, `enabled` só com `canEdit` **e** insumo comprado (`kind === 'raw'`), `retry: false`, `staleTime: 0`, `gcTime: 0` (preço de abertura antiga nunca reaparece; o vínculo pode mudar pelo Editar fornecedor). Devolve a consulta e `suppliers` (lista sem `undefined`).
- `useSupplierSearch(term)`: `useQuery` em `inventoryKeys.supplierSearch(term)`, `enabled` com o termo aparado de **2 ou mais** letras; o termo chega ao cache com atraso de `SUPPLIER_SEARCH_DEBOUNCE_MS` (`refDebounced` do VueUse, como `useSimilarItems`). Só fornecedores **ativos**.

### 8.5. `useItemSupplierActions(item)` — vincular, editar preço e desvincular

Um composable por caso de uso (`frontend-architecture.md` §4), no formato de `usePackageActions`. `SupplierOutcome` = `{ notice, tone: 'success' | 'danger' }` ou `null` (o papel se perdeu ou a tela está saindo). API: `link(item, supplierId, price)` e `setPrice(item, row, price)` → `{ outcome } | { error } | { fields: { price? } }`; `request(row)` abre a confirmação, `confirm()` envia (→ `SupplierOutcome`), `cancel()` fecha; `busy`, `confirmation` (título, corpo, rótulo, `tone: 'danger'`), `dialogError`.

1. Toda gravação é uma `useMutation`; `busy` vale enquanto envia (nenhuma ação em paralelo; o botão de confirmar também fica desabilitado).
2. **Depois de qualquer gravação com sucesso e de qualquer erro de estado** (`SUPPLIER_ITEM_ALREADY_LINKED`, `SUPPLIER_ITEM_NOT_FOUND`, `SUPPLIER_NOT_FOUND`, `ITEM_SUPPLIER_LIMIT_REACHED`, `ITEM_INACTIVE`): `invalidateQueries({ queryKey: inventoryKeys.itemSuppliers(item.id) })` e aguarda a releitura; no erro de insumo (`ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`) relê também o insumo (`useItemCache().refresh`).
3. `FORBIDDEN_ROLE` → `cache.lostTheRole()`; `true` devolve `{ outcome: null }`.
4. Confirmação de desvincular (proposta, aprovada em 2026-12-19): título `Desvincular {fornecedor}?`; corpo `O insumo deixa de aparecer nas Entradas e nas compras deste fornecedor. O histórico de preços fica guardado.`; botão `Desvincular` (`danger`). O erro do envio aparece no `BaseAlert` do diálogo (`dialogError`), como os fardos.
5. Preço: o texto vai como está (`"24.5000"`), `null` limpa; nunca `Number`.

## 9. Componentes

### 9.1. `ItemSuppliersCard.vue`

`BaseCard size="lg" as="div"` com `<section aria-labelledby="item-suppliers-title">`. Props: `item: Item` (sem `canEdit`, Revisão 1). Evento `notice: [message, tone]` (aviso flutuante da página). Monta `useItemSuppliers`, `useItemSupplierActions` e os três diálogos (§9.3, §9.4 e o `BaseConfirmDialog`). Ordem: cabeçalho, linha "Fornecedores vinculados" + contador, estado (§3.1) ou lista de `ItemSupplierRow`, botão tracejado "Vincular fornecedor" (classes do "Adicionar fardo"). Desabilita o botão quando carregando, erro de carga, `busy`, insumo inativo ("Reative o insumo para vincular fornecedores.") ou 20 vínculos ("Limite de 20 fornecedores por insumo atingido."); a dica fica em `text-xs text-text-muted` sob o botão, ligada por `aria-describedby`.

### 9.2. `ItemSupplierRow.vue`

Props `row: ItemSupplier`, `disabled`; eventos `edit`, `remove`. `<li data-part="supplier-line">` com as classes da linha dos fardos (`rounded-xl border border-border bg-surface p-4 flex flex-col gap-3 md:flex-row md:items-center`, `bg-surface-muted` se inativo). Preço com `tabular-nums`. "Informar preço" é `<button type="button">` de texto vermelho (`text-primary hover:underline`) que emite `edit`. Rótulos só para leitor de tela: `Editar preço de {nome}` e `Desvincular {nome}` (`BaseIconButton`, `Pencil` e `Trash2`).

### 9.3. `LinkSupplierDialog.vue`

`BaseDialog size="sm"`, título "Vincular fornecedor", descrição `{item.name}`. `BaseField` "Fornecedor" com `BaseCombobox` `search-only` (padrão do `ItemSearchField` da Purchasing 04: "Digite ao menos 2 letras.", "Nenhum fornecedor encontrado.", "Não foi possível buscar os fornecedores."; a descrição da opção é o vendedor principal); os **já vinculados** (prop `linkedIds`) aparecem desabilitados com " · Já vinculado". Depois, `BaseField` `Preço por {unidade}` com `BaseDecimalInput` (`:places="4"`, `suffix="R$"`, `align-end`, `placeholder="0,00"`), dica "Opcional. É o preço na unidade de exibição do insumo ({unidade})." e botão de texto "Limpar preço" quando há valor. Rodapé "Cancelar" e "Vincular" (`loading`). Valida com `linkSupplierFormSchema`; erro de `price` do servidor sob o campo, demais no `BaseAlert`; `SUPPLIER_INACTIVE` mantém aberto com a mensagem e limpa a escolha. Reabrir começa vazio.

### 9.4. `SupplierPriceDialog.vue`

Adaptação do diálogo da Purchasing 04 §9.4, sem o modo `link` e **sem** "Só é gravado ao salvar o fornecedor" (aqui grava na hora). Título "Editar preço", descrição `{fornecedor} · {item.name}`, campo `Preço por {unidade}`, dica "Opcional. É o preço na unidade de exibição do insumo ({unidade}).", "Limpar preço", rodapé "Cancelar" e "Salvar". Sem mudança (mesmo valor, ou os dois nulos), "Salvar" só fecha, sem API. Valida com `supplierPriceFormSchema`.

### 9.5. `ItemDetailView.vue`

- Monta `ItemSuppliersCard` **depois** do `BaseCard` dos fardos e antes do histórico, com `v-if="!isSemiPrepared"`; `@notice="say"`.
- Insumo produzido: "Insumos produzidos não têm fornecedor." entra como segundo parágrafo do cartão `data-part="no-packages"` (que passa a ter dois parágrafos, `data-part="no-suppliers"` no novo), sem cartão extra.
- Nada mais muda; o formulário do insumo e o "Salvar alterações" não participam (D3). O ramo do cozinheiro (`cookMode`) não monta o cartão.

## 10. Ações e erros

Tabela do §6.1, mais: depois de vincular, o diálogo fecha, a lista relê e o aviso "Fornecedor vinculado." aparece, com o foco no botão "Vincular fornecedor"; depois de salvar o preço, fecha, relê, "Preço atualizado.", foco no lápis da mesma linha (se ainda existir); depois de desvincular, fecha a confirmação, relê, "Fornecedor desvinculado.", foco no botão "Vincular fornecedor". Aviso de erro de estado (vínculo já feito, removido, limite): vermelho, no aviso flutuante (`say(message, 'danger')`).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Service, schemas, chaves e rótulos de fornecedor **próprios da feature `inventory`**, copiados da `purchasing` (que já tem a leitura por insumo, Purchasing 06 D6) | `frontend-architecture.md` §3.3: features não se importam e `shared/` não tem regra de negócio. A duplicação é pequena (um schema e cinco chamadas), registrada aqui e na Transactions 23; a cópia da `purchasing` **não é tocada** |
| D2 | O cartão fica depois dos fardos e antes do histórico | Aprovado (2026-12-19): mesmo padrão e perto do que se compra |
| D3 | Cada ação grava na hora pelas rotas por par; o formulário do insumo e o "Salvar alterações" não participam | Pedido do usuário; padrão dos fardos; as duas gravações não dependem uma da outra |
| D4 | Desvincular pede confirmação | Aprovado (2026-12-19): ação imediata e sem volta fácil (refazer perde o preço digitado) |
| D5 | Depois de gravar, a tela **relê** `GET /items/{id}/suppliers` e não usa o corpo de `POST`/`PATCH` | O `SupplierItemOut` não traz fornecedor nem vendedor (a linha precisa dos dois); reler traz ordem e estado reais e cobre a corrida com outra pessoa |
| D6 | `price_source` lido como texto, com "Alterado" para origem desconhecida | Aprendizado `purchasing/learn/2026-12-18-frame-fields-missing-from-api.md` |
| D7 | I-05 na tela é só a **última** mudança (data e origem) | A API não tem rota de histórico (Inventory 53 §4); lista e análise de preços são da Onda 3. Registrado no resumo de Compras |
| D8 | Insumo produzido não lê a API e mostra a nota | `GET` aceita, mas `link` recusa (`SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`); ler lista sempre vazia seria chamada inútil |
| D9 | Só fornecedor **ativo** na busca de vincular; inativo já vinculado permanece (editar preço e desvincular valem) | Inventory 53 §6.2: vincular exige ativo; corrigir preço e desvincular não |
| D10 | `staleTime: 0` e `gcTime: 0` nas duas consultas | O vínculo muda também pelo Editar fornecedor e pela Entrada (preço); 30 s mostraria preço velho |
| D11 | O cartão só existe no ramo de quem edita (admin e estoquista), que também vê valores; o cozinheiro não tem rota nem cartão | `can_view_costs` esconde R$ do cozinheiro (decisão 16); `InventoryWriterContext` já recusa a leitura; o ramo `cookMode` não monta o cartão |

## 12. Ajustes em outras specs e docs (ao concluir)

- `features/inventory/README.md`: `components/`, `composables/`, `schemas/` e `service.ts` ganham as entradas novas (AGENT §5).
- `docs/inventory/CHANGELOG.md` e `SUMMARY.md` (Inventory 56 pronta); `docs/purchasing/SUMMARY.md`: tirar "Fornecedor no detalhe do insumo" das "Pendências conhecidas" e registrar a limitação do histórico (D7); `AGENT.md` §1: o `inventory` passa a "até Inventory 56".
- `specs/inventory/README.md`: situação da Inventory 56 e tabela de dependências; `specs/purchasing/README.md`: só a referência "fornecedor no detalhe do insumo: Inventory 56".
- Aprendizado em `docs/purchasing/learn/` **se** a verificação achar algo (regra `session-learnings`).

## 13. Critérios de aceite

- [ ] O detalhe do insumo comprado mostra o cartão "Fornecedores" depois dos fardos e antes do histórico, para admin e estoquista; o cozinheiro **não** o vê e a rota de fornecedores do insumo nunca é chamada no ramo dele.
- [ ] A lista mostra cada fornecedor com o preço na unidade de exibição do insumo, a data e a origem da última mudança; ativos primeiro, na ordem da API.
- [ ] "Vincular fornecedor": a busca mostra só fornecedores **ativos**, os já vinculados desabilitados com "Já vinculado"; o preço é opcional; depois de vincular a linha aparece e o aviso diz "Fornecedor vinculado.".
- [ ] "Editar preço" grava na hora; preço vazio limpa; sem mudança, não chama a API; erro de validação aparece sob o campo.
- [ ] "Desvincular" pede confirmação com o texto aprovado, e a linha some depois.
- [ ] Estados: carregando (esqueleto), vazio, erro com "Tentar novamente", insumo inativo (botão desabilitado com a dica), 20 fornecedores (idem), fornecedor inativo (selo, ações permitidas), insumo produzido (só a nota, sem chamada à API).
- [ ] Cada erro de §6.1 produz a mensagem da tabela e relê a lista quando a tabela manda reler.
- [ ] Nenhuma ação roda em paralelo (botões desabilitados enquanto grava; duplo clique envia uma vez).
- [ ] `vue-tsc -p tsconfig.app.json`, lint e a suíte inteira do frontend (`npm run test`) sem falhas.
- [ ] **Navegador (skill `verify`, 1280 e 390 px, sem rolagem horizontal):** vincular com e sem preço, editar e limpar o preço, desvincular, fornecedor inativo na lista, limite de 20, insumo inativo, insumo produzido, e um vínculo feito no Editar fornecedor que aparece aqui ao reabrir o insumo. Estoquista e cozinheiro entram na verificação (o cozinheiro não vê o cartão).

## 14. Casos de teste (Vitest; dados fictícios, ex.: "Hortifrúti São José", "Laticínios Boa Vista")

### `schemas/item-supplier.schema.test.ts` (novo)

| # | Caso | Esperado |
|---|------|----------|
| 1 | `itemSupplierSchema` com preço, origem `entry`, vendedor e fornecedor ativo | Aceita |
| 2 | Sem preço (`price`, `price_updated_at` e `price_source` nulos) e sem vendedor | Aceita |
| 3 | `price_source` desconhecido (`"import"`) | Aceita (lido como texto, D6) |
| 4 | `supplierPriceFormSchema`: `null`, `"0"`, `"-1"`, `"100000"`, `"24.5"` | `null` e `"24.5"` válidos; as outras três recusadas com os textos do §7.2 |

### `service.test.ts` (acrescentar; adaptador HTTP simulado)

| # | Caso | Esperado |
|---|------|----------|
| 5 | `listItemSuppliers` | `GET /inventory/items/{id}/suppliers`, lista validada |
| 6 | Resposta com campo inválido (`supplier.id` não UUID) | Erro de validação (zod) |
| 7 | `searchSuppliers("hort")` | `GET /inventory/suppliers` com `search=hort`, `status=active`, `page_size=20`; devolve só `data` |
| 8 | `linkSupplier(s, i, "24.5000")` | `POST /inventory/suppliers/{s}/items` com `{ item_id, price: "24.5000" }`; resolve `void` |
| 9 | `linkSupplier(s, i, null)` | O corpo leva `price: null` |
| 10 | `setSupplierPrice(s, i, null)` | `PATCH` com `{ price: null }` (a chave vai) |
| 11 | `unlinkSupplier` | `DELETE`, resolve em `204` |
| 12 | Ids com caracteres especiais | Passam por `encodeURIComponent` |

### `utils.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 13 | `formatSupplierPrice("24.5", "kg")`, `("5.2000", "l")`, `("0.1234", "un")`, `(null, "kg")` | `R$ 24,50 / kg`, `R$ 5,20 / L`, `R$ 0,1234 / un`, `Sem preço` |
| 14 | `priceUpdateText` com origem `entry`, `manual`, `reversal`, `base_unit_change` | Data `dd/mm/aaaa` e `Entrada`, `Manual`, `Estorno`, `Unidade alterada` |
| 15 | `priceUpdateText` sem preço; com origem desconhecida | `null`; origem `Alterado` |
| 16 | `supplierCountText(1)` e `(3)` | `1 de 20 fornecedores`, `3 de 20 fornecedores` |

### `composables/useItemSupplierActions.test.ts` (`inventoryService` simulado)

| # | Caso | Esperado |
|---|------|----------|
| 17 | `link` com sucesso | Chama `linkSupplier`; relê `itemSuppliers`; devolve aviso "Fornecedor vinculado." |
| 18 | `link` com `SUPPLIER_ITEM_ALREADY_LINKED` | Aviso vermelho "Este fornecedor já está vinculado ao insumo."; relê a lista |
| 19 | `link` com `SUPPLIER_INACTIVE` | `{ error }` com a mensagem do servidor; o diálogo não fecha |
| 20 | `link` com `SUPPLIER_NOT_FOUND` | Aviso "Este fornecedor não existe mais."; relê a lista |
| 21 | `link` com `ITEM_SUPPLIER_LIMIT_REACHED` | Aviso com a mensagem do servidor; relê a lista |
| 22 | `link` com `ITEM_INACTIVE` e com `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | Aviso com a mensagem do servidor; relê o insumo e a lista |
| 23 | `link` com `ITEM_NOT_FOUND` | `{ outcome: null }`; relê o insumo (a tela vira "não encontrado") |
| 24 | `link` com `VALIDATION_ERROR` em `price` | `{ fields: { price } }` com a mensagem do servidor |
| 25 | `setPrice` com sucesso; com `SUPPLIER_ITEM_NOT_FOUND` | "Preço atualizado."; "Este fornecedor não está mais vinculado ao insumo." com a lista relida |
| 26 | `request` + `confirm` | Confirmação com título, corpo e botão aprovados; `confirm` chama `unlinkSupplier`, relê, aviso "Fornecedor desvinculado." |
| 27 | `confirm` com `SUPPLIER_ITEM_NOT_FOUND` | A lista é relida e o aviso é o de "não está mais vinculado" |
| 28 | `FORBIDDEN_ROLE` em qualquer ação, com papel perdido e com papel mantido | `lostTheRole()` decide: `{ outcome: null }` na primeira; mensagem do servidor na segunda |
| 29 | Rede ou 5xx | `{ error: "Não foi possível salvar. Tente novamente." }`; a lista não é relida |
| 30 | Duas ações seguidas com a primeira em curso | `busy` é `true`; a segunda não envia (uma chamada só) |

### `components/ItemSuppliersCard.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 31 | Carregando | Esqueletos e botão "Vincular fornecedor" desabilitado |
| 32 | Lista com 2 fornecedores (um inativo, um sem preço) | Nomes, "Vendedor: …", preço formatado, data e origem; selo "Inativo"; "Sem preço" e "Informar preço"; contador "2 de 20 fornecedores" |
| 33 | Vazio | "Nenhum fornecedor vinculado." e o texto de apoio |
| 34 | Erro de carga e "Tentar novamente" | `BaseAlert` com a mensagem; o botão relê a lista |
| 35 | Insumo inativo | Botão desabilitado com a dica de reativar; lápis e lixeira habilitados |
| 36 | 20 fornecedores | Botão desabilitado com a dica do limite |
| 37 | Clicar em "Vincular fornecedor" | Abre o diálogo com a lista de já vinculados |
| 38 | Clicar no lápis e em "Informar preço" | Abre "Editar preço" com o preço atual e o nome do fornecedor |
| 39 | Clicar na lixeira | Abre a confirmação "Desvincular {nome}?" com o texto aprovado |
| 40 | Confirmar desvincular com sucesso | Chama o service, a linha some, o evento `notice` traz "Fornecedor desvinculado." |
| 41 | Fornecedor inativo | Lápis e lixeira presentes e habilitados; fundo `surface-muted` |
| 42 | Ação em curso | Lápis, lixeira e o botão tracejado desabilitados |
| 43 | Rótulos acessíveis | "Editar preço de {nome}" e "Desvincular {nome}" |
| 44 | Origem desconhecida na resposta | A linha mostra "Alterado" e a lista continua inteira |
| 45 | Preço em `g` (unidade de exibição `g`) | `R$ 0,0100 / g`; a unidade vem de `unit` da linha, não do insumo na tela |
| 46 | Foco depois de vincular | Volta ao botão "Vincular fornecedor" |

### `components/LinkSupplierDialog.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 47 | Abre vazio, sem erro antigo, mesmo reaberto | Campo de busca vazio, sem preço |
| 48 | Menos de 2 letras | "Digite ao menos 2 letras." e nenhuma chamada |
| 49 | Busca com resultado | Opções com nome e vendedor; só ativos (a chamada leva `status=active`) |
| 50 | Fornecedor já vinculado | Opção desabilitada com " · Já vinculado"; não seleciona |
| 51 | Sem escolher fornecedor e "Vincular" | "Escolha o fornecedor."; nenhuma chamada |
| 52 | Escolher e vincular sem preço | Chama `link` com `price: null` |
| 53 | Preço `"0"` | "Informe um preço maior que zero."; nenhuma chamada |
| 54 | `SUPPLIER_INACTIVE` do servidor | Mensagem no diálogo, que segue aberto, e a escolha é limpa |

### `components/SupplierPriceDialog.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 55 | Abre com o preço atual; "Limpar preço" | O campo mostra o valor; limpar o zera |
| 56 | Salvar com preço novo | Emite a confirmação com o texto de ponto fixo |
| 57 | Salvar sem mudar | Fecha sem chamar a API |
| 58 | Valor acima do teto | "O preço pode ir até R$ 99.999,9999." |

### `views/ItemDetailView.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 59 | Admin e estoquista, insumo comprado | O cartão aparece depois dos fardos e antes do histórico |
| 60 | Cozinheiro | Nenhum cartão; `listItemSuppliers` não é chamado |
| 61 | Insumo produzido | Sem cartão; a nota "Insumos produzidos não têm fornecedor."; `listItemSuppliers` não é chamado |
| 62 | Aviso do cartão | O aviso flutuante da página mostra "Preço atualizado." depois de editar |
| 63 | `ITEM_NOT_FOUND` ao gravar | A tela vira "Insumo não encontrado" |

> **Isolamento de tenant e papel:** não há regra de tenant no frontend (o `company_id` vem do JWT). Os casos de papel são os 28, 60 e a verificação no navegador (§13).
