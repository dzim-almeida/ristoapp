# Inventory 56 — Fornecedores no detalhe do insumo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 53](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (rotas por par e `GET /items/{item_id}/suppliers`); [Purchasing 04](../../purchasing/completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (diálogo "Editar preço", rótulos de origem, `UnitPrice`); a tela `ItemDetailView` e o cartão das embalagens de hoje, como padrão visual |
| Bloqueia     | — (a [Transactions 23](../../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md) liga a esta tela por um link, mas não depende dela) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-01, I-02 e I-05; **sem frame no Figma**: desenho mínimo aprovado pelo usuário em 2026-12-19 (§3) |

> **Revisão 1 (2026-12-19) — implementação:** (1) `ItemSuppliersCard` não recebe a prop `canEdit` (§9.1): o cartão só é montado no ramo de quem edita, então a prop seria sempre `true`. (2) Os diálogos de vincular e de preço recebem a função `submit` do cartão (uma só instância de `useItemSupplierActions`, para a trava "uma ação por vez" valer entre os três) e **não fecham sozinhos**: fecham quando o resultado é `outcome`; erro mantém aberto (§9.3 e §9.4). (3) `SupplierPriceDialog` abre já com o preço atual (o `watch` da abertura é `immediate`). (4) Arquivo de apoio novo: `components/item-suppliers.fixtures.ts` (dados fictícios dos testes e da story). (5) Casos 42 e 43 viraram um teste; o 46 cobre o fluxo inteiro de vincular (busca, escolha, envio, aviso e foco); o `BaseIconButton` desabilitado usa `aria-disabled`, e os testes olham isso. (6) O foco volta ao botão ou ao lápis depois de um atraso de 50 ms (o diálogo devolve o foco ao desmontar). (7) Verificado: Vitest inteiro (3265 testes), `vue-tsc -p tsconfig.app.json` e lint sem achados; **navegador e pilha real: não verificado** (o critério de aceite do navegador fica para a verificação final da série, skill `verify`).

> **Revisão 2 (2026-12-20) — cadastro:** o cadastro do insumo também escolhe fornecedores, gravados junto do insumo ([Inventory 57](./SPEC-57-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) e [58](./SPEC-58-FRONT-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md)). Esta tela não muda.

## 1. Objetivo

No detalhe do insumo (`/estoque/:itemId`), o admin e o estoquista passam a **ver os fornecedores vinculados** ao insumo com o preço de cada um (na unidade de exibição do insumo), a origem e a data da última mudança de preço (I-01, I-05), e a **vincular** um fornecedor, **editar o preço à mão** e **desvincular** (I-02), usando as rotas por par da Inventory 53. Cada ação grava na hora, sem depender do "Salvar alterações" do formulário do insumo (padrão das embalagens).

## 2. Escopo

**Dentro do escopo**
- Cartão "Fornecedores" no `ItemDetailView`, depois do cartão das embalagens e antes do histórico (decisão do usuário, 2026-12-19).
- Diálogos "Vincular fornecedor" (busca de fornecedor ativo + preço opcional), "Editar preço" e a confirmação "Desvincular".
- Leitura e escrita por par na feature `inventory` (service, schemas, composables, chaves de cache próprios; D1).
- Estados: carregando, vazio, erro com "Tentar novamente", sem permissão, insumo inativo, limite de 20, fornecedor inativo, insumo produzido.
- Erros da API por `code` (§10).

**Fora do escopo**
- Histórico completo de preços (lista de mudanças): a API não tem rota de leitura do histórico. A tela mostra só a **última** mudança (data e origem). A lista e a análise de preços ficam para a Onda 3 ([acordo](../../../docs/purchasing/ACORDO.md), "Análise de preços").
- Fornecedor na Entrada: [Transactions 23](../../transactions/completed/SPEC-23-FRONT-ENTRY-SUPPLIER-TRANSACTIONS.md).
- Telas de Fornecedores (`/estoque/fornecedores`): já existem (Purchasing 01 a 04); o vínculo feito lá aparece aqui na próxima leitura.
- Vendedor e telefone do fornecedor: o cartão mostra só o nome do vendedor principal (`primary_vendor_name`); o telefone fica no detalhe do fornecedor (Inventory 53 §5).
- Cozinheiro: não vê o cartão (D11). Aparelho compartilhado: não usa esta tela.
- Rota nova: nenhuma.

## 3. Inventário do Figma

**Não há frame** (decisão do usuário, 2026-12-19: mudança pequena que não altera o design do sistema). O desenho abaixo foi proposto e **aprovado pelo usuário** (numeração, posição, desvincular com confirmação) antes desta spec. Referências visuais já aprovadas: o cartão "Como este insumo é comprado?" (`ItemPackagesList`: cabeçalho, contador, linhas com borda, botão tracejado no fim) e a linha de preço da tabela "Insumos e preços" do Editar fornecedor (Fornecedores 03, `2085:1535`).

| Bloco | Desenho | Origem do padrão |
|-------|---------|------------------|
| Cabeçalho | `BaseSectionHeader` com ícone `Store`, título "Fornecedores" e descrição "Preço por {unidade} de exibição do insumo. Entradas com fornecedor também atualizam o preço." (texto proposto, adaptado do Fornecedores 03) | `ItemPackagesList` |
| Contador | "N de 20 fornecedores" (singular "1 de 20 fornecedores"), à direita da linha "Fornecedores vinculados" (texto proposto) | contador das embalagens |
| Linha | Nome em negrito (`truncate`, `title`) com o selo "Inativo" quando `!supplier.is_active`; embaixo "Vendedor: {primary_vendor_name}" (omitido sem vendedor); à direita o preço `R$ 24,50 / kg` e, embaixo, "12/12/2026 · Entrada" (data e origem); depois o lápis "Editar preço de {nome}" e a lixeira "Desvincular {nome}". Fornecedor inativo: fundo `surface-muted` (como a embalagem inativa) | `PackageRow`; coluna "Última atualização" de `SupplierItemsTable` |
| Sem preço | "Sem preço" em cinza e o botão de texto vermelho "Informar preço" (abre "Editar preço"); data "—" | `SupplierItemsTable` (Purchasing 04 §9.2) |
| Fim do cartão | Botão tracejado "Vincular fornecedor" (mesmo botão tracejado das embalagens) | `ItemPackagesList` |
| Celular | Cada linha empilha: nome e selo, vendedor, preço e data, ações; sem rolagem horizontal | `ItemPackagesList` (`flex-col md:flex-row`) |

Divergências intencionais em relação ao padrão: nenhuma além da lista não ter paginação (no máximo 20 linhas, `api-contract.md` §4.7).

### 3.1. Estados (desenho mínimo)

| Estado | Mostra |
|--------|--------|
| Carregando | Três linhas `BaseSkeleton`; o botão "Vincular fornecedor" aparece desabilitado |
| Vazio | "Nenhum fornecedor vinculado." e, embaixo, "Vincule um fornecedor para guardar o preço dele e usá-lo nas Entradas e nas compras." (texto proposto) |
| Erro ao carregar | `BaseAlert` danger com a mensagem do servidor (ou "Não foi possível carregar os fornecedores.") e o botão "Tentar novamente"; o resto da tela segue |
| Sem permissão | `403 FORBIDDEN_ROLE`: a sessão é relida (`lostTheRole`); sem o papel, a tela vai para "Acesso negado". O cozinheiro nunca chega aqui (ramo próprio da tela) |
| Insumo inativo | Cartão lê normalmente; "Vincular fornecedor" desabilitado com a dica "Reative o insumo para vincular fornecedores." (editar preço e desvincular seguem) |
| 20 fornecedores | Botão desabilitado com a dica "Limite de 20 fornecedores por insumo atingido." |
| Fornecedor inativo | Selo "Inativo"; editar preço e desvincular seguem permitidos (Inventory 53 §6.2); não entra na busca de vincular |
| Insumo produzido (`kind === 'semi_prepared'`) | No lugar do cartão, uma nota no cartão das embalagens: "Insumos produzidos não têm fornecedor." Nada é lido da API (a rota recusaria) |
| Ação em andamento | Lápis, lixeira e botão tracejado desabilitados; nenhuma ação em paralelo (como `usePackageActions`) |

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/schemas/item-supplier.schema.ts` | criar | Respostas da API: `itemSupplierSchema`, `supplierOptionSchema`, envelopes (§7.1) |
| `frontend/src/features/inventory/schemas/item-supplier-form.schema.ts` | criar | Formulário do preço e do vínculo (§7.2) |
| `frontend/src/features/inventory/components/item-suppliers.fixtures.ts` | criar | Fornecedores fictícios dos testes e da story (arquivo de apoio) |
| `frontend/src/features/inventory/schemas/item-supplier.schema.test.ts` | criar | Casos 1 a 4 |
| `frontend/src/features/inventory/types.ts` | alterar | `ItemSupplier`, `SupplierOption`, `SupplierPriceSource` (§7.3) |
| `frontend/src/features/inventory/constants.ts` | alterar | `inventoryKeys.itemSuppliers` e `supplierSearch`, limites, rótulos de origem e textos (§8.1) |
| `frontend/src/features/inventory/service.ts` | alterar | `listItemSuppliers`, `searchSuppliers`, `linkSupplier`, `setSupplierPrice`, `unlinkSupplier` (§8.2) |
| `frontend/src/features/inventory/utils.ts` | alterar | `formatSupplierPrice`, `priceUpdateText`, `supplierCountText` (§8.3) |
| `frontend/src/features/inventory/composables/useItemSuppliers.ts` | criar | Consulta dos fornecedores do insumo (§8.4) |
| `frontend/src/features/inventory/composables/useSupplierSearch.ts` | criar | Busca de fornecedor ativo para vincular (§8.4) |
| `frontend/src/features/inventory/composables/useItemSupplierActions.ts` | criar | Vincular, editar preço e desvincular, com a confirmação e os erros por `code` (§8.5) |
| `frontend/src/features/inventory/components/ItemSuppliersCard.vue` | criar | O cartão: estados, lista, botão tracejado (§9.1) |
| `frontend/src/features/inventory/components/ItemSupplierRow.vue` | criar | Uma linha (§9.2) |
| `frontend/src/features/inventory/components/LinkSupplierDialog.vue` | criar | Busca de fornecedor e preço opcional (§9.3) |
| `frontend/src/features/inventory/components/SupplierPriceDialog.vue` | criar | "Editar preço" do insumo (§9.4) |
| `frontend/src/features/inventory/views/ItemDetailView.vue` | alterar | Monta o cartão depois do das embalagens; mostra a nota do insumo produzido; repassa os avisos (§9.5) |
| `frontend/src/features/inventory/README.md` | alterar | Linhas de `components/`, `composables/`, `schemas/` e `service.ts` (AGENT §5) |
| `frontend/src/features/inventory/service.test.ts` | alterar | Casos 5 a 12 |
| `frontend/src/features/inventory/utils.test.ts` | alterar | Casos 13 a 16 |
| `frontend/src/features/inventory/composables/useItemSupplierActions.test.ts` | criar | Casos 17 a 30 |
| `frontend/src/features/inventory/components/ItemSuppliersCard.test.ts` | criar | Casos 31 a 46 |
| `frontend/src/features/inventory/components/LinkSupplierDialog.test.ts` | criar | Casos 47 a 54 |
| `frontend/src/features/inventory/components/SupplierPriceDialog.test.ts` | criar | Casos 55 a 58 |
| `frontend/src/features/inventory/views/ItemDetailView.stories.ts` | alterar | A story simula `listItemSuppliers` (§4, "Testes existentes") |
| `frontend/src/features/inventory/views/ItemDetailView.test.ts` | alterar | Casos 59 a 63; o `beforeEach` ganha o spy de `listItemSuppliers` (§4, "Testes existentes") |

**Código de produção fora desta lista: nenhum.** Nenhum arquivo de `backend/`, de `shared/` nem de outra feature muda.

**Testes existentes que a mudança quebra** (conferidos com `grep` em `ItemDetailView.test.ts` e nos que montam o detalhe):
- `ItemDetailView.test.ts` (o `beforeEach` das linhas ~170 a 177 simula o `inventoryService` método a método): sem o spy novo `listItemSuppliers`, a consulta do cartão vai à rede e o cartão cai no estado de erro, que o alerta de outros testes (`getByRole('alert')`) pode encontrar. **O que fazer:** acrescentar `vi.spyOn(inventoryService, 'listItemSuppliers').mockResolvedValue([])` ao `beforeEach` e ajustar só os testes cuja contagem de `alert`/`status` mudar.
- `ItemDetailView.stories.ts` (hoje pré-carrega o cache com `setQueryData` e troca `inventoryService.findSimilarItems` por uma função, linha ~123): o cartão lê com `staleTime: 0`, então refaz a consulta ao montar. **O que fazer:** na `render` da story, `inventoryService.listItemSuppliers = async () => SUPPLIERS` (dois fornecedores fictícios, um inativo), no mesmo estilo; o arquivo entra na tabela de arquivos afetados (alterar).
- Testes de outras features que importam o detalhe: nenhum (as features não se importam).

## 5. Rota e navegação

Nenhuma rota nova. O cartão vive em `ITEM_DETAIL_ROUTE_NAME` (`estoque-insumo`), que já é só de admin e estoquista no menu e na rota (Inventory 34). O link "Vincular no detalhe do insumo" da Transactions 23 chega aqui pelo nome da rota.

## 6. Contrato consumido

Prefixo `/api/v1/inventory`. Todas as rotas abaixo são de `InventoryWriterContext`: **admin e estoquista; o cozinheiro recebe `403 FORBIDDEN_ROLE`** ([Inventory 53 §4](./SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md)).

| Chamada | Query ou corpo | Resposta | Erros tratados |
|---------|----------------|----------|----------------|
| `GET /items/{item_id}/suppliers` | — | `SuccessResponse[list[ItemSupplierOut]]` (até 20; ordem fixa: ativos primeiro, depois nome do fornecedor) | `ITEM_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx |
| `GET /suppliers` | `search`, `status=active`, `page=1`, `page_size=20` | `PaginatedResponse[SupplierListOut]` (nome ou vendedor, sem acento) | `FORBIDDEN_ROLE`, rede, 5xx |
| `POST /suppliers/{supplier_id}/items` | `{ item_id, price }` (`price` texto de ponto fixo até 4 casas, ou `null`) | `201`, `SuccessResponse[SupplierItemOut]` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_ALREADY_LINKED`, `SUPPLIER_INACTIVE`, `ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `ITEM_SUPPLIER_LIMIT_REACHED`, `VALIDATION_ERROR`, `FORBIDDEN_ROLE` |
| `PATCH /suppliers/{supplier_id}/items/{item_id}` | `{ price }` (a chave é obrigatória; `null` limpa o preço) | `200`, `SuccessResponse[SupplierItemOut]` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_NOT_FOUND`, `VALIDATION_ERROR`, `FORBIDDEN_ROLE` |
| `DELETE /suppliers/{supplier_id}/items/{item_id}` | — | `204` | `SUPPLIER_NOT_FOUND`, `ITEM_NOT_FOUND`, `SUPPLIER_ITEM_NOT_FOUND`, `FORBIDDEN_ROLE` |

Formato de `ItemSupplierOut` (conferido em `backend/src/modules/inventory/schemas/suppliers.py`): `price` (texto, R$ por **unidade de exibição**, 4 casas, ou `null`), `price_updated_at` (ou `null`), `price_source` (`manual`, `entry`, `reversal`, `base_unit_change`, ou `null`), `supplier { id, name, is_active }`, `primary_vendor_name` (ou `null`), `unit` (a unidade de exibição do insumo, a do `price`) e `linked_at`. A resposta de `POST` e `PATCH` é `SupplierItemOut` (outro formato, com `item`); a tela **não a usa**: depois de cada gravação relê a lista (D5).

### 6.1. Códigos de erro e mensagem na tela

Mensagens do servidor (Inventory 52 e 53) valem quando a coluna "Tela" diz "servidor".

| `code` | Quando | Tela |
|--------|--------|------|
| `FORBIDDEN_ROLE` | Papel perdido depois de abrir a tela | `lostTheRole()` (`useItemCache`): sem o papel, vai para "Acesso negado" |
| `ITEM_NOT_FOUND` | O insumo foi excluído | A tela vira "Insumo não encontrado" (relê o insumo, `cache.refresh`) |
| `SUPPLIER_NOT_FOUND` | O fornecedor sumiu entre a busca e o envio | Aviso vermelho "Este fornecedor não existe mais."; relê a lista |
| `SUPPLIER_ITEM_ALREADY_LINKED` | Vínculo criado por outra pessoa (corrida) | Aviso vermelho "Este fornecedor já está vinculado ao insumo."; relê a lista; o diálogo fecha |
| `SUPPLIER_ITEM_NOT_FOUND` | Vínculo removido por outra pessoa (preço ou desvincular) | Aviso vermelho "Este fornecedor não está mais vinculado ao insumo."; relê a lista; o diálogo fecha |
| `SUPPLIER_INACTIVE` | Fornecedor inativado entre a busca e o envio | Mensagem do servidor no diálogo ("Este fornecedor está inativo. Reative-o antes de continuar."); o diálogo segue aberto para escolher outro |
| `ITEM_INACTIVE` | Insumo inativado em outra aba | Aviso vermelho com a mensagem do servidor; relê o insumo e a lista |
| `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED` | Só uma tela velha (o insumo virou produzido) | Aviso vermelho com a mensagem do servidor; relê o insumo |
| `ITEM_SUPPLIER_LIMIT_REACHED` | O 20º vínculo chegou antes | Aviso vermelho com a mensagem do servidor; relê a lista |
| `VALIDATION_ERROR` (`price`) | Preço recusado (o cliente valida antes; só uma regra nova chegaria aqui) | Mensagem sob o campo de preço do diálogo |
| rede, 5xx, demais | — | Mensagem do diálogo: "Não foi possível salvar. Tente novamente." (texto proposto); nada muda na lista |

## 7. Schemas

### 7.1. `schemas/item-supplier.schema.ts` (espelha a Inventory 53 §5)

```ts
// Responses of the supplier routes read by the item detail (Inventory 56 §7.1)
import { z } from 'zod'

import { unitSchema } from './common.schema' // the display unit of the inventory (already there)

export const itemSupplierSchema = z.object({
  price: z.string().nullable(), // R$ per display unit, 4 places
  price_updated_at: z.iso.datetime({ offset: true }).nullable(),
  // Read as text on purpose (D6): a new origin in the backend must not break the whole list
  price_source: z.string().nullable(),
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
  primary_vendor_name: z.string().nullable(),
  unit: unitSchema,
  linked_at: z.iso.datetime({ offset: true }),
})

// A row of GET /suppliers, only what the search needs
export const supplierOptionSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: z.object({ name: z.string() }).nullable(),
})
```

`price_source` é `z.string().nullable()` e **não** `z.enum`: um enum fechado numa feature que lê uma API compartilhada derruba a tela inteira quando o backend ganha um valor (aprendizado `purchasing/learn/2026-12-18-frame-fields-missing-from-api.md`). Os quatro valores conhecidos (`manual`, `entry`, `reversal`, `base_unit_change`) viram o tipo `SupplierPriceSource` (§7.3) e o mapa de rótulos (§8.1); valor fora do mapa mostra "Alterado".

### 7.2. `schemas/item-supplier-form.schema.ts`

```ts
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

export const SUPPLIER_PRICE_MAX = '99999.9999' // mirror of UnitPrice (Inventory 53 §3)

/** The price of the link dialogs: empty (null) is valid, the link then has no price. */
export const supplierPriceFormSchema = z.object({
  price: z
    .string()
    .nullable()
    .refine((value) => value === null || compareDecimal(value, '0') > 0, 'Informe um preço maior que zero.')
    .refine((value) => value === null || compareDecimal(value, SUPPLIER_PRICE_MAX) <= 0, 'O preço pode ir até R$ 99.999,9999.'),
})

/** "Vincular fornecedor": the chosen supplier is required. */
export const linkSupplierFormSchema = supplierPriceFormSchema.extend({
  supplierId: z.uuid('Escolha o fornecedor.'),
})
```

Os textos de erro são os do diálogo "Editar preço" da Purchasing 04 §7.2 (aprovados). `BaseDecimalInput` com `:places="4"` já impede mais de 4 casas.

### 7.3. `types.ts` (acréscimos)

```ts
export type SupplierPriceSource = 'manual' | 'entry' | 'reversal' | 'base_unit_change'
export type ItemSupplier = z.infer<typeof itemSupplierSchema>
export type SupplierOption = z.infer<typeof supplierOptionSchema>
```

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const SUPPLIERS_PER_ITEM_MAX = 20 // mirror of the API (Inventory 53 §6.2)
export const SUPPLIER_SEARCH_MIN_LENGTH = 2
export const SUPPLIER_SEARCH_SIZE = 20
export const SUPPLIER_SEARCH_DEBOUNCE_MS = 300

export const PRICE_SOURCE_LABELS: Record<SupplierPriceSource, string> = {
  manual: 'Manual',
  entry: 'Entrada',
  reversal: 'Estorno',
  base_unit_change: 'Unidade alterada',
}
export const PRICE_SOURCE_FALLBACK = 'Alterado'

export const ITEM_SUPPLIER_NOTICES = {
  linked: 'Fornecedor vinculado.',
  priceSaved: 'Preço atualizado.',
  unlinked: 'Fornecedor desvinculado.',
  supplierGone: 'Este fornecedor não existe mais.',
  alreadyLinked: 'Este fornecedor já está vinculado ao insumo.',
  notLinked: 'Este fornecedor não está mais vinculado ao insumo.',
} as const
export const ITEM_SUPPLIERS_LOAD_ERROR = 'Não foi possível carregar os fornecedores.'
export const ITEM_SUPPLIER_SAVE_ERROR = 'Não foi possível salvar. Tente novamente.'

// inventoryKeys (acréscimos): under 'inventory' so any write of the stock reloads them
itemSuppliers: (itemId: string) => ['inventory', 'item', itemId, 'suppliers'] as const,
supplierSearch: (term: string) => ['inventory', 'supplier-search', term] as const,
```

Os rótulos de origem repetem os da `purchasing` (`PRICE_SOURCE_LABELS`): cópia **intencional** (D1; as features não se importam).

### 8.2. `service.ts` (acréscimos ao `inventoryService`; cada chamada valida com zod)

| Função | Chamada |
|--------|---------|
| `listItemSuppliers(itemId)` | `GET /inventory/items/{itemId}/suppliers` → `ItemSupplier[]` |
| `searchSuppliers(term)` | `GET /inventory/suppliers` com `search: term`, `status: 'active'`, `page_size: 20` → `SupplierOption[]` (só `data`) |
| `linkSupplier(supplierId, itemId, price)` | `POST /inventory/suppliers/{supplierId}/items` com `{ item_id, price }`; devolve `void` (o corpo de `SupplierItemOut` é descartado, D5) |
| `setSupplierPrice(supplierId, itemId, price)` | `PATCH /inventory/suppliers/{supplierId}/items/{itemId}` com `{ price }` (a chave sempre vai, `null` limpa) → `void` |
| `unlinkSupplier(supplierId, itemId)` | `DELETE /inventory/suppliers/{supplierId}/items/{itemId}` → `void` |

Todos os ids vão por `encodeURIComponent`.

### 8.3. `utils.ts` (acréscimos, funções puras)

| Função | Resultado |
|--------|-----------|
| `formatSupplierPrice(price, unit)` | `"R$ 24,50 / kg"` (`formatDecimal` com `minPlaces: 2`, `maxPlaces: 4`, e `UNIT_LABELS[unit]`); `null` → `"Sem preço"` |
| `priceUpdateText(row)` | `{ date: "12/12/2026", source: "Entrada" }`; `null` sem preço ou sem data; origem desconhecida → `"Alterado"` |
| `supplierCountText(count)` | `"1 de 20 fornecedores"`, `"3 de 20 fornecedores"` |

### 8.4. Consultas

- `useItemSuppliers(itemId, enabled)`: `useQuery` em `inventoryKeys.itemSuppliers(id)`, `enabled` só com `canEdit` **e** insumo comprado (`kind === 'raw'`), `retry: false`, `staleTime: 0`, `gcTime: 0` (um preço de uma abertura antiga nunca reaparece; o vínculo pode ter mudado pelo Editar fornecedor). Devolve a consulta e `suppliers` (a lista, sem `undefined`).
- `useSupplierSearch(term)`: `useQuery` em `inventoryKeys.supplierSearch(term)`, `enabled` com o termo aparado de **2 ou mais** letras; o termo chega ao cache com atraso de `SUPPLIER_SEARCH_DEBOUNCE_MS` (300), com `refDebounced` do VueUse, como `useSimilarItems`. Só fornecedores **ativos** (`status=active` no pedido).

### 8.5. `useItemSupplierActions(item)` — vincular, editar preço e desvincular

Um composable por caso de uso (`frontend-architecture.md` §4), no formato de `usePackageActions`:

```ts
/** A notice for the page, or nothing (the role was lost, or the screen is leaving). */
export type SupplierOutcome = { notice: string; tone: 'success' | 'danger' } | null

link(item: Item, supplierId: string, price: string | null): Promise<{ outcome: SupplierOutcome } | { error: string } | { fields: { price?: string } }>
setPrice(item: Item, row: ItemSupplier, price: string | null): Promise<same>
// unlink: request(row) opens the confirmation; confirm() sends; cancel() closes
request(row: ItemSupplier): void
confirm(): Promise<SupplierOutcome>
cancel(): void
busy: Ref<boolean>
confirmation: Ref<Confirmation | null> // title, body, confirmLabel, tone: 'danger'
dialogError: Ref<string | null>
```

Regras:
1. Toda gravação é uma `useMutation`; `busy` vale enquanto envia (nenhuma ação em paralelo; o botão de confirmar também fica desabilitado).
2. **Depois de qualquer gravação com sucesso e de qualquer erro de estado** (`SUPPLIER_ITEM_ALREADY_LINKED`, `SUPPLIER_ITEM_NOT_FOUND`, `SUPPLIER_NOT_FOUND`, `ITEM_SUPPLIER_LIMIT_REACHED`, `ITEM_INACTIVE`): `invalidateQueries({ queryKey: inventoryKeys.itemSuppliers(item.id) })` e aguarda a releitura (a lista mostra o que o servidor tem); no erro de insumo (`ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`) relê também o insumo (`useItemCache().refresh`).
3. `FORBIDDEN_ROLE` → `cache.lostTheRole()`; `true` devolve `{ outcome: null }`.
4. A confirmação de desvincular: título `Desvincular {fornecedor}?`; corpo `O insumo deixa de aparecer nas Entradas e nas compras deste fornecedor. O histórico de preços fica guardado.`; botão `Desvincular`, `tone: 'danger'` (texto proposto, aprovado em 2026-12-19). O erro do envio aparece no `BaseAlert` do diálogo (`dialogError`), como as embalagens.
5. Preço: o texto vai como está (`"24.5000"`), `null` limpa; nunca `Number`.

## 9. Componentes

### 9.1. `ItemSuppliersCard.vue`

`BaseCard size="lg" as="div"` com uma `<section aria-labelledby="item-suppliers-title">`. Props: `item: Item`, `canEdit: boolean` (sempre `true` no ramo onde é montado, mantida pelo padrão do `ItemPackagesList`). Evento: `notice: [message: string, tone: 'success' | 'danger']` (a página mostra o aviso flutuante). Monta `useItemSuppliers`, `useItemSupplierActions` e os três diálogos (§9.3, §9.4 e o `BaseConfirmDialog` da confirmação). Ordem: cabeçalho, linha "Fornecedores vinculados" + contador, estado (§3.1) ou lista de `ItemSupplierRow`, botão tracejado "Vincular fornecedor" (mesmas classes do "Adicionar embalagem"). Desabilita o botão quando: carregando, erro de carga, `busy`, insumo inativo (dica "Reative o insumo para vincular fornecedores.") ou 20 vínculos (dica "Limite de 20 fornecedores por insumo atingido."). A dica fica em texto `text-xs text-text-muted` sob o botão, ligada por `aria-describedby`.

### 9.2. `ItemSupplierRow.vue`

Props: `row: ItemSupplier`, `disabled: boolean`. Eventos: `edit`, `remove`. `<li data-part="supplier-line">` com as classes da linha das embalagens (`rounded-xl border border-border bg-surface p-4 flex flex-col gap-3 md:flex-row md:items-center`, `bg-surface-muted` se inativo). O preço usa `tabular-nums`. "Informar preço" é um `<button type="button">` de texto vermelho (`text-primary hover:underline`, como em `SupplierItemsTable`) que emite `edit`. Rótulos acessíveis só para leitor de tela: `Editar preço de {nome}` e `Desvincular {nome}` (`BaseIconButton`, ícones `Pencil` e `Trash2`).

### 9.3. `LinkSupplierDialog.vue`

`BaseDialog size="sm"`, título "Vincular fornecedor", descrição `{item.name}`. Corpo: `BaseField` "Fornecedor" com `BaseCombobox` em modo `search-only` (padrão do `ItemSearchField` da Purchasing 04: "Digite ao menos 2 letras.", "Nenhum fornecedor encontrado.", "Não foi possível buscar os fornecedores." no erro; a descrição de cada opção é o nome do vendedor principal); as opções dos fornecedores **já vinculados** (da lista do cartão, passada por prop `linkedIds`) aparecem desabilitadas com " · Já vinculado". Depois o campo de preço: `BaseField` `Preço por {unidade}` com `BaseDecimalInput` (`:places="4"`, `suffix="R$"`, `align-end`, `placeholder="0,00"`), dica "Opcional. É o preço na unidade de exibição do insumo ({unidade})." e o botão de texto "Limpar preço" quando há valor. Rodapé: "Cancelar" e "Vincular" (`loading` enquanto envia). Valida com `linkSupplierFormSchema`; erro do servidor de `price` sob o campo, demais no `BaseAlert` do diálogo; `SUPPLIER_INACTIVE` mantém o diálogo aberto com a mensagem e limpa a escolha. Reabrir começa vazio (sem erro antigo).

### 9.4. `SupplierPriceDialog.vue`

Cópia adaptada do diálogo da Purchasing 04 §9.4 (`SupplierPriceDialog`), sem o modo `link` e **sem** o texto "Só é gravado ao salvar o fornecedor" (aqui grava na hora). Título "Editar preço", descrição `{fornecedor} · {item.name}`, campo `Preço por {unidade}`, dica "Opcional. É o preço na unidade de exibição do insumo ({unidade}).", "Limpar preço", rodapé "Cancelar" e "Salvar". Sem mudança (mesmo valor, ou os dois nulos), "Salvar" só fecha, sem chamar a API. Valida com `supplierPriceFormSchema`.

### 9.5. `ItemDetailView.vue`

- Importa e monta `ItemSuppliersCard` **depois** do `BaseCard` das embalagens e antes do `BaseCard` do histórico, com `v-if="!isSemiPrepared"`; `@notice="say"`.
- Insumo produzido: a nota "Insumos produzidos não têm fornecedor." entra como segundo parágrafo no cartão `data-part="no-packages"` de hoje (que passa a ter dois parágrafos, `data-part="no-suppliers"` no novo), sem cartão extra.
- Nada mais muda na tela; o formulário do insumo e o "Salvar alterações" não participam (a gravação do cartão é independente, D3).
- O ramo do cozinheiro (`cookMode`) não monta o cartão.

## 10. Ações e erros

Tabela do §6.1. Acrescentos de comportamento:
- Depois de vincular, o diálogo fecha, a lista relê e o aviso "Fornecedor vinculado." aparece; o foco volta ao botão "Vincular fornecedor".
- Depois de salvar o preço, fecha, relê, aviso "Preço atualizado."; o foco volta ao lápis da mesma linha (se a linha ainda existir).
- Depois de desvincular, fecha a confirmação, relê, aviso "Fornecedor desvinculado."; o foco vai ao botão "Vincular fornecedor".
- Aviso de erro de estado (vínculo já feito, removido, limite): vermelho, no aviso flutuante da página (`say(message, 'danger')`).

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Service, schemas, chaves e rótulos de fornecedor **próprios da feature `inventory`**, copiados da `purchasing` (que já tem a leitura por insumo, Purchasing 06 D6) | `frontend-architecture.md` §3.3: features não importam uma da outra, e `shared/` não tem regra de negócio. Mover para `shared/` esconderia domínio num lugar transversal. A duplicação é pequena (um schema e cinco chamadas), fica registrada aqui e na Transactions 23, e a cópia da `purchasing` **não é tocada** |
| D2 | O cartão fica depois das embalagens e antes do histórico | Aprovado pelo usuário (2026-12-19): mesmo padrão e perto do que se compra |
| D3 | Cada ação grava na hora pelas rotas por par; o formulário do insumo e o "Salvar alterações" não participam | O pedido do usuário usa as rotas por par; é o padrão das embalagens; as duas gravações não dependem uma da outra |
| D4 | Desvincular pede confirmação | Aprovado pelo usuário (2026-12-19): ação imediata e sem volta fácil (refazer perde o preço digitado) |
| D5 | Depois de gravar, a tela **relê** `GET /items/{id}/suppliers` e não usa o corpo de `POST`/`PATCH` | O `SupplierItemOut` não traz o fornecedor nem o vendedor (a linha precisa dos dois); relê traz a ordem e o estado reais, e cobre a corrida com outra pessoa |
| D6 | `price_source` lido como texto, com rótulo "Alterado" para origem desconhecida | Aprendizado `purchasing/learn/2026-12-18-frame-fields-missing-from-api.md`: um `z.enum` fechado numa feature que lê API compartilhada derruba a tela quando o backend ganha um valor novo |
| D7 | I-05 na tela é só a **última** mudança (data e origem) | A API não tem rota de histórico (Inventory 53 §4); a lista e a análise de preços são da Onda 3. Registrado no resumo de Compras |
| D8 | Insumo produzido não lê a API e mostra a nota | `GET /items/{id}/suppliers` aceita, mas `link` recusa (`SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`); ler uma lista sempre vazia seria uma chamada inútil |
| D9 | Só fornecedor **ativo** na busca de vincular; fornecedor inativo já vinculado permanece na lista (editar preço e desvincular valem) | Inventory 53 §6.2: vincular exige fornecedor ativo, corrigir preço e desvincular não |
| D10 | `staleTime: 0` e `gcTime: 0` nas duas consultas | O vínculo muda também pelo Editar fornecedor e pela Entrada (preço); o padrão de 30 s mostraria preço velho |
| D11 | Papéis: o cartão só existe no ramo de quem edita (admin e estoquista), que também vê valores; o cozinheiro não tem a rota nem o cartão | `can_view_costs` esconde R$ do cozinheiro (decisão 16); `InventoryWriterContext` já recusa a leitura; o ramo `cookMode` da tela não monta o cartão |

## 12. Ajustes em outras specs e docs (ao concluir)

- `frontend/src/features/inventory/README.md`: `components/`, `composables/`, `schemas/` e `service.ts` ganham as entradas novas (AGENT §5).
- `docs/inventory/CHANGELOG.md` e `SUMMARY.md` (Inventory 56 pronta; fornecedor no detalhe do insumo); `docs/purchasing/SUMMARY.md`: tirar "Fornecedor no detalhe do insumo" das "Pendências conhecidas" e registrar a limitação do histórico (D7); `AGENT.md` §1: o `inventory` passa a "até Inventory 56".
- `specs/inventory/README.md`: situação da Inventory 56 (a linha já entra como Backlog nesta fase) e a tabela de dependências.
- `specs/purchasing/README.md`: nenhuma mudança de contrato; só a referência "fornecedor no detalhe do insumo: Inventory 56".
- Aprendizado `docs/purchasing/learn/` a escrever **se** a verificação achar algo (regra `session-learnings`).

## 13. Critérios de aceite

- [ ] O detalhe do insumo comprado mostra o cartão "Fornecedores" depois das embalagens e antes do histórico, para admin e estoquista; o cozinheiro **não** o vê e a rota de fornecedores do insumo nunca é chamada no ramo dele.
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
| 59 | Admin e estoquista, insumo comprado | O cartão aparece depois das embalagens e antes do histórico |
| 60 | Cozinheiro | Nenhum cartão; `listItemSuppliers` não é chamado |
| 61 | Insumo produzido | Sem cartão; a nota "Insumos produzidos não têm fornecedor."; `listItemSuppliers` não é chamado |
| 62 | Aviso do cartão | O aviso flutuante da página mostra "Preço atualizado." depois de editar |
| 63 | `ITEM_NOT_FOUND` ao gravar | A tela vira "Insumo não encontrado" |

> **Isolamento de tenant e papel:** não há regra de tenant no frontend (o `company_id` vem do JWT). Os casos de papel são os 28, 60 e a verificação no navegador (§13).
