# Transactions 23 — Fornecedor opcional na Nova movimentação (Entrada)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 54](../../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) (`supplier_id` na Entrada, preço do fornecedor atualizado na mesma transação, erros `SUPPLIER_*`; já implementada); [Inventory 53](../../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) (`GET /items/{item_id}/suppliers`); [Transactions 21](./SPEC-21-FRONT-MANUAL-MOVEMENTS-BACK-TRANSACTIONS.md) (a gaveta "Nova movimentação" de hoje) |
| Bloqueia     | — (a [Inventory 56](../../inventory/completed/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md) é a tela onde se vincula; **recomendado** entrar antes, senão nenhum insumo tem fornecedor para escolher, mas as duas não dependem uma da outra) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 7 e 9; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-03 e I-04; **sem frame no Figma**: desenho mínimo aprovado pelo usuário em 2026-12-19 (§3) |

> **Revisão 1 (2026-12-19) — implementação:** (1) O aviso de preço (§3.3, §8.2) arredonda o custo por unidade de exibição e o preço do fornecedor a 4 casas (`multiplyDecimal(x, '1', 4)`) antes de comparar, como o caso 19 pede. (2) `SUPPLIER_ID` e `entrySupplier()` entram em `fixtures.ts` (arquivo de apoio). (3) Os casos 25 e 26 são um teste só; o caso 27 (sucesso invalida `['inventory']`) já era o teste "sends the payload and reloads…" de `useCreateMovement.test.ts`; o caso 56 do desenho virou "o aviso aparece depois de escolher o fornecedor" (o formulário volta ao padrão ao fechar pelo `form.reset`, coberto pelo caso 4), porque o auxiliar `openDrawer` monta a gaveta sempre aberta. (4) A lista de fornecedores da gaveta usa a rota `estoque-insumo` por nome, como a spec manda; o teste do campo monta um roteador com ela. (5) Verificado: Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint sem achados (ver o resumo); **navegador e pilha real: não verificado** (critério de aceite do navegador fica para a verificação final, skill `verify`).

## 1. Objetivo

Na "Nova movimentação" do tipo **Entrada**, o admin e o estoquista podem informar o **fornecedor** (opcional), escolhido entre os fornecedores **ativos e vinculados ao insumo** (I-03). Quando o custo informado difere do preço que o fornecedor tem no insumo, a Entrada atualiza esse preço (regra do backend, Inventory 54; I-04): a tela **avisa isso de forma discreta**, sem bloquear.

## 2. Escopo

**Dentro do escopo**
- Campo "Fornecedor (opcional)" na Entrada, entre a Quantidade e o Custo de aquisição (decisão do usuário, 2026-12-19), com os estados de carregando, sem fornecedor ativo vinculado e erro de carga.
- Aviso de preço sob o custo, quando o custo, convertido para a unidade de exibição do insumo, difere do preço do fornecedor escolhido (ou o fornecedor não tem preço).
- `supplier_id` no corpo da Entrada; erros `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` no campo.
- Leitura própria da feature `movements` dos fornecedores do insumo (D1).

**Fora do escopo**
- Vincular fornecedor ou editar preço: [Inventory 56](../../inventory/completed/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md). A gaveta só leva até lá por um link.
- Mostrar o fornecedor na lista, no resumo ou no detalhe de Movimentações (`MovementOut.supplier` já vem do backend, mas nenhum pedido da V2 o usa; o schema `movement.schema.ts` o ignora e continua válido). Sugestão registrada: uma linha "Fornecedor" no detalhe da movimentação, numa spec própria se o usuário quiser.
- Preencher o custo com o preço do fornecedor: não faz (a pessoa digita o que pagou; o preço de referência já aparece no rótulo da opção).
- Estorno da Entrada de origem `purchasing` (só pela compra): já existe (Transactions 22), não se repete aqui.
- Saída, Perda e Ajuste: sem fornecedor (a API só aceita na Entrada). Importação por planilha: segue sem fornecedor (Inventory 54 D9).
- Cozinheiro e aparelho compartilhado: não têm Movimentações.
- Rota nova: nenhuma.

## 3. Inventário do Figma

**Não há frame** (decisão do usuário, 2026-12-19: mudança pequena que não altera o design do sistema). Desenho mínimo **aprovado pelo usuário** (posição do campo e do aviso) antes desta spec. Referências visuais já aprovadas: `BaseField` + `BaseSelect` dos filtros e do cadastro; aviso de preço longe da última compra da própria `MovementCostSection` (decisão 35); rótulo "Fornecedor — R$ preço/unidade" do rascunho de compra (Purchasing 06).

### 3.1. O campo

| Item | Desenho |
|------|---------|
| Onde | Seção própria entre o `MovementQuantityField` e a seção de custo; só quando o tipo é Entrada **e** há insumo escolhido **e** o insumo não é produzido |
| Rótulo | "Fornecedor (opcional)" (`BaseField`, sem asterisco) |
| Controle | `BaseSelect`; primeira opção "Sem fornecedor" (`value: null`, a escolha padrão); depois os fornecedores **ativos e vinculados**, na ordem da API, com o rótulo `{nome} — R$ 5,20 / kg` ou `{nome} — sem preço` (`formatUnitCost`, a unidade é a de exibição do insumo) |
| Desabilitado | Junto com a quantidade e o custo quando a Entrada está bloqueada (`blocked`) |

### 3.2. Estados (desenho mínimo)

| Estado | Mostra |
|--------|--------|
| Sem insumo escolhido | O campo não aparece |
| Carregando | Select desabilitado com o texto "Carregando fornecedores…" |
| Erro ao carregar | Select desabilitado em "Sem fornecedor"; sob ele "Não foi possível carregar os fornecedores. Você pode registrar sem fornecedor." e o botão de texto "Tentar novamente". **Não bloqueia** a Entrada |
| Nenhum fornecedor ativo vinculado | Select desabilitado em "Sem fornecedor"; sob ele "Nenhum fornecedor ativo vinculado a este insumo." e o link "Vincular no detalhe do insumo" (leva a `estoque-insumo` com o `itemId`) |
| Com fornecedores | Select habilitado |
| Fornecedor escolhido | O rótulo da opção (nome e preço) fica no controle |
| Erro de envio | A mensagem sob o campo (§10); a escolha é limpa e a lista é relida |
| Trocar de insumo ou de tipo | A escolha de fornecedor volta para "Sem fornecedor" |

### 3.3. O aviso de preço

Uma linha discreta sob o custo (`data-part="supplier-price-notice"`, `role="status"`, ícone `Info`, `text-xs text-text-muted`; **não** é o vermelho do aviso de desvio da última compra). Aparece só na Entrada, com fornecedor escolhido, quando o custo é válido e o preço por unidade de exibição calculado (§8.2) difere do preço atual do fornecedor (comparado em 4 casas):

| Situação | Texto (texto proposto, aprovado) |
|----------|----------------------------------|
| O fornecedor tem preço e o custo é diferente | `O preço de {fornecedor} passa de R$ 5,20 / kg para R$ 5,80 / kg.` |
| O fornecedor não tem preço | `Esta entrada define o preço de {fornecedor}: R$ 5,80 / kg.` |
| Custo vazio, inválido ou igual ao preço atual | Nenhuma linha |

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/movements/schemas/item-supplier.schema.ts` | criar | Resposta da leitura dos fornecedores do insumo (§7.1) |
| `frontend/src/features/movements/schemas/movement-form.schema.ts` | alterar | `supplierId` nos valores, nos defaults e no corpo da Entrada (§7.2) |
| `frontend/src/features/movements/types.ts` | alterar | `EntrySupplier` e `supplier_id?` no corpo da Entrada |
| `frontend/src/features/movements/constants.ts` | alterar | `movementsKeys.itemSuppliers`, textos e rótulo da opção "sem fornecedor" (§8.1) |
| `frontend/src/features/movements/service.ts` | alterar | `movementsService.listItemSuppliers` (§8.1) |
| `frontend/src/features/movements/utils.ts` | alterar | `supplierOptionLabel` e `supplierPriceChange` (§8.2) |
| `frontend/src/features/movements/fixtures.ts` | alterar | `entrySupplier()` e `SUPPLIER_ID` para os testes |
| `frontend/src/features/movements/composables/useItemSuppliers.ts` | criar | Consulta dos fornecedores ativos do insumo (§8.3) |
| `frontend/src/features/movements/composables/useCreateMovement.ts` | alterar | Campo `supplier_id`, três códigos novos e `dropSupplier`/`reloadSuppliers` no `MovementFeedback` (§10) |
| `frontend/src/features/movements/components/MovementSupplierField.vue` | criar | O campo e seus estados (§9.1) |
| `frontend/src/features/movements/components/MovementCostSection.vue` | alterar | Prop `supplier` e a linha do aviso de preço (§9.2) |
| `frontend/src/features/movements/components/MovementDrawer.vue` | alterar | Monta o campo, guarda e limpa o fornecedor, trata os erros (§9.3) |
| `frontend/src/features/movements/README.md` | alterar | `components/`, `composables/`, `schemas/` (AGENT §5) |
| `frontend/src/features/movements/schemas/item-supplier.schema.test.ts` | criar | Casos 1 a 3 |
| `frontend/src/features/movements/schemas/movement-form.schema.test.ts` | alterar | Casos 4 a 8 |
| `frontend/src/features/movements/utils.test.ts` | alterar | Casos 9 a 20 |
| `frontend/src/features/movements/composables/useCreateMovement.test.ts` | alterar | Casos 21 a 27 |
| `frontend/src/features/movements/components/MovementSupplierField.test.ts` | criar | Casos 28 a 38 |
| `frontend/src/features/movements/components/MovementCostSection.test.ts` | alterar | Casos 39 a 44 |
| `frontend/src/features/movements/components/MovementDrawer.test.ts` | alterar | Casos 45 a 56; o `beforeEach` ganha o spy de `listItemSuppliers` |

**Código de produção fora desta lista: nenhum** (nada em `backend/`, `shared/`, `inventory` nem `purchasing`).

**Testes existentes que a mudança quebra** (conferidos com `grep` em `movements/`):
- `MovementDrawer.test.ts` (spies de `searchItems` e `getItem` na linha ~63): sem `vi.spyOn(movementsService, 'listItemSuppliers').mockResolvedValue([])` no `beforeEach`, escolher um insumo na Entrada chama a rede e o campo cai no estado de erro, com um texto novo na tela. **O que fazer:** o spy no `beforeEach`; os testes de corpo (`create` com `toHaveBeenCalledWith`) continuam iguais, porque sem fornecedor o corpo **não** leva `supplier_id` (caso 6).
- `movement-form.schema.test.ts`: o auxiliar `...movementFormDefaults()` ganha `supplierId: null`; testes que comparam o objeto de defaults inteiro (`toEqual`) precisam do campo novo.
- `useCreateMovement.test.ts`: o objeto `MovementFeedback` esperado por `toEqual` ganha `dropSupplier: false` e `reloadSuppliers: false`.
- `MovementCostSection.test.ts`: a prop nova é opcional (`supplier = null`): nenhum teste quebra.

## 5. Rota e navegação

Nenhuma rota nova. O link "Vincular no detalhe do insumo" usa o nome da rota `estoque-insumo` (parâmetro `itemId`) **por string**, como a gaveta já faz com `producao-lotes` ([`frontend-architecture.md`](../../../rules/frontend-architecture.md) §3.3: features não importam arquivos uma da outra, mas navegam por nome de rota). Ao seguir o link a gaveta fecha (a descrição da gaveta já diz que fechar descarta o que foi digitado, D2 da Transactions 21).

## 6. Contrato consumido

Prefixo `/api/v1/inventory`; admin e estoquista (a rota de Movimentações já é só deles).

| Chamada | Corpo | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /items/{item_id}/suppliers` | — | `SuccessResponse[list[ItemSupplierOut]]` (até 20; ativos primeiro) | `ITEM_NOT_FOUND`, `FORBIDDEN_ROLE`, rede, 5xx: só mostram o estado "erro ao carregar" |
| `POST /movements` (Entrada) | o corpo de hoje + `supplier_id` (UUID, opcional; ausente = sem fornecedor) | `201`, `MovementOut` (que agora traz `supplier`, ignorado pelo schema) | os de hoje + `SUPPLIER_NOT_FOUND` (`404`, `field: supplier_id`), `SUPPLIER_INACTIVE` (`409`, `field: supplier_id`), `SUPPLIER_NOT_LINKED` (`422`, `field: supplier_id`) |

Ordem das recusas da API (Inventory 54 §4.1): as de hoje até a unidade e a embalagem; depois o fornecedor; depois o livro. Por isso um erro de fornecedor só aparece quando o resto do corpo é válido.

## 7. Schemas

### 7.1. `schemas/item-supplier.schema.ts` (só o que a gaveta lê)

```ts
// The suppliers of an item, as the Entrada needs them (Transactions 23 §7.1)
import { z } from 'zod'

import { unitSchema } from './movement.schema' // the display unit of the feature

export const entrySupplierSchema = z.object({
  price: z.string().nullable(), // R$ per display unit of the item, 4 places
  unit: unitSchema,
  supplier: z.object({ id: z.uuid(), name: z.string().min(1), is_active: z.boolean() }),
})
```

Os campos que a gaveta não usa (`price_updated_at`, `price_source`, `primary_vendor_name`, `linked_at`) **não** entram: o `zod` os descarta, e uma origem de preço nova no backend não pode quebrar a Entrada (aprendizado `purchasing/learn/2026-12-18-frame-fields-missing-from-api.md`). `unitSchema` é o que `movement.schema.ts` já exporta (o `declared-loss.schema.ts` o importa de lá).

### 7.2. `movement-form.schema.ts`

- `MovementFormValues` ganha `supplierId: string | null` (o fornecedor da Entrada; qualquer outro tipo fica `null`).
- `movementFormDefaults()` põe `supplierId: null`.
- `movementFormSchema`: **nenhuma regra nova** (o campo é opcional; quem confere o vínculo é a API).
- `toCreateMovementPayload`: na Entrada, `...(values.supplierId ? { supplier_id: values.supplierId } : {})`, junto das demais chaves opcionais; nos outros tipos nunca vai `supplier_id`.

```ts
if (isPurchaseKind(values)) {
  return {
    movement_type: 'purchase',
    ...common,
    ...(values.packageId ? { package_id: values.packageId } : { unit: values.unit as Unit }),
    cost: values.costMode === 'total' ? { total_value: cost } : { unit_price: cost },
    ...(values.supplierId ? { supplier_id: values.supplierId } : {}),
    ...(reason ? { reason } : {}),
    received_at: (toInstant(values.receivedDate, values.receivedTime) ?? new Date()).toISOString(),
  }
}
```

### 7.3. `types.ts`

```ts
export type EntrySupplier = z.infer<typeof entrySupplierSchema>
// CreateMovementPayload, the 'purchase' branch, gains: supplier_id?: string
```

## 8. Dados

### 8.1. `constants.ts` e `service.ts`

```ts
// movementsKeys: under 'inventory' so a write of the stock reloads it too (D1 of Transactions 05)
itemSuppliers: (itemId: string) => ['inventory', 'movements', 'item-suppliers', itemId] as const,

export const NO_SUPPLIER_LABEL = 'Sem fornecedor'
export const SUPPLIER_LOADING_LABEL = 'Carregando fornecedores…'
export const SUPPLIERS_LOAD_ERROR = 'Não foi possível carregar os fornecedores. Você pode registrar sem fornecedor.'
export const NO_LINKED_SUPPLIER = 'Nenhum fornecedor ativo vinculado a este insumo.'
export const LINK_SUPPLIER_LABEL = 'Vincular no detalhe do insumo'
export const SUPPLIER_INACTIVE_MESSAGE = 'Este fornecedor está inativo. Escolha outro ou registre sem fornecedor.'
export const SUPPLIER_GONE_MESSAGE = 'Este fornecedor não existe mais. Escolha outro ou registre sem fornecedor.'
```

`movementsService.listItemSuppliers(itemId)`: `GET /inventory/items/{encodeURIComponent(itemId)}/suppliers` → `entrySupplierEnvelope.parse(data).data` (envelope `{ data: EntrySupplier[] }`, o formato das outras funções do arquivo).

### 8.2. `utils.ts` (funções puras)

| Função | Resultado |
|--------|-----------|
| `supplierOptionLabel(row)` | `"Hortifrúti São José — R$ 5,20 / kg"`; sem preço `"Hortifrúti São José — sem preço"` (`formatUnitCost(row.price, UNIT_LABELS[row.unit])`) |
| `supplierPriceChange({ price, perDisplay }, supplier)` | Recebe o preço do fornecedor (`string \| null`) e o custo da Entrada **por unidade de exibição** (`string \| null`, 4 casas). `null` se `perDisplay` for `null` ou for igual ao preço atual (`compareDecimal` em 4 casas); `{ from: price, to: perDisplay }` se o fornecedor tem preço diferente; `{ from: null, to: perDisplay }` se não tem preço |

O custo por unidade de exibição vem do `MovementCostSection`, que já calcula o preço por unidade ou embalagem digitada (`price`) e quantas unidades de exibição valem uma unidade ou embalagem digitada (`displayPerTyped`): `perDisplay = (Number(price) / Number(displayPerTyped)).toFixed(4)`, **a mesma conta** do "Equivale a …" que a seção já mostra (aviso só de leitura, D3 da Transactions 10; o valor gravado é o do backend). O aviso vale nos dois modos de custo (preço unitário e valor total): o `price` da seção já é "total ÷ quantidade" no modo total.

### 8.3. `useItemSuppliers(itemId, enabled)`

`useQuery` em `movementsKeys.itemSuppliers(id)`, `enabled` com o insumo escolhido e o tipo Entrada e o insumo comprado, `retry: false`, `staleTime: 0`, `gcTime: 0` (mesma razão de `useMovementItem`: um preço de uma abertura antiga nunca é mostrado). Devolve a consulta e `active` = a lista filtrada por `supplier.is_active`.

## 9. Componentes

### 9.1. `MovementSupplierField.vue`

Props: `itemId: string`, `suppliers: EntrySupplier[]` (só os ativos), `loading: boolean`, `failed: boolean`, `modelValue: string | null`, `disabled?: boolean`, `error?: string`. Eventos: `update:modelValue`, `retry`. Renderiza `BaseField` "Fornecedor (opcional)" + `BaseSelect` (opções de §3.1), o estado de §3.2 sob o controle (`text-xs text-text-muted`, ligado por `aria-describedby`), o botão de texto "Tentar novamente" (mesmas classes do "Limpar preço" da Purchasing 04) e o `RouterLink` "Vincular no detalhe do insumo" (`{ name: 'estoque-insumo', params: { itemId } }`). O erro do servidor chega por `error` (padrão do campo, `BaseField`). Se o valor atual não estiver mais na lista (o fornecedor sumiu ao reler), o componente emite `update:modelValue` com `null`.

### 9.2. `MovementCostSection.vue`

Prop nova opcional `supplier?: EntrySupplier | null` (padrão `null`). Só na Entrada, depois do aviso `price-warning`, uma linha `data-part="supplier-price-notice"` (`role="status"`, ícone `Info`, `text-xs text-text-muted`) com o texto de §3.3, usando `supplierPriceChange` e `itemUnitLabel`. Sem `supplier`, nada muda na seção.

### 9.3. `MovementDrawer.vue`

- Monta `useItemSuppliers` com o insumo escolhido e a Entrada; `MovementSupplierField` na seção própria (`v-if="purchase && itemId && !isSemiPrepared"`), entre a quantidade e o custo; passa `supplier` à `MovementCostSection` (o elemento da lista cujo `supplier.id` é `values.supplierId`, ou `null`).
- `chooseItem` e `chooseKind` zeram `supplierId` (`set('supplierId', null)`); fechar a gaveta já reinicia o formulário.
- Depois de um envio recusado: se `feedback.dropSupplier`, chama `set('supplierId', null)` **antes** de gravar `serverErrors` (um campo mudado apaga o próprio erro do servidor: o mesmo cuidado do `dropPackage`); se `feedback.reloadSuppliers`, `suppliersQuery.refetch()`.
- A Entrada em andamento (`isPending`) mantém o campo desabilitado.

## 10. Ações e erros

`toMovementFeedback` (`useCreateMovement.ts`) ganha, em `FIELDS`, `supplier_id: 'supplierId'`, e três códigos:

| Situação | `code` | Tela |
|----------|--------|------|
| Fornecedor sem vínculo com o insumo (desvinculado depois de abrir a gaveta) | `SUPPLIER_NOT_LINKED` (`422`) | Mensagem do servidor sob o campo ("Este fornecedor não está vinculado ao insumo. Vincule-o no detalhe do insumo ou no fornecedor."); escolha limpa; lista relida |
| Fornecedor inativado depois | `SUPPLIER_INACTIVE` (`409`) | "Este fornecedor está inativo. Escolha outro ou registre sem fornecedor." (texto proposto: o texto do servidor manda reativar, e daqui a pessoa não reativa); escolha limpa; lista relida |
| Fornecedor inexistente | `SUPPLIER_NOT_FOUND` (`404`) | "Este fornecedor não existe mais. Escolha outro ou registre sem fornecedor."; escolha limpa; lista relida |
| `VALIDATION_ERROR` com `supplier_id` (UUID inválido: só um bug) | `VALIDATION_ERROR` | Cai no mapa `FIELDS`: mensagem sob o campo |
| Demais | os de hoje | Os de hoje |

`MovementFeedback` ganha `dropSupplier: boolean` e `reloadSuppliers: boolean` (`false` nos demais casos). Os três códigos de fornecedor **não** derrubam o insumo nem a quantidade: o resto do formulário fica como está, e a pessoa escolhe outro fornecedor ou registra sem.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A leitura dos fornecedores do insumo é **própria da feature `movements`**: `entrySupplierSchema` com só três campos, `movementsService.listItemSuppliers`, chave de cache e rótulos próprios. Cópia de ideia da `purchasing` (Purchasing 06 D6) e da [Inventory 56](../../inventory/completed/SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md) §11 D1, **sem importá-las** | `frontend-architecture.md` §3.3 (features não se importam; `shared/` não tem regra de negócio). Aqui a cópia é de um schema de 3 campos e uma chamada; a duplicação fica registrada nas duas specs e a cópia da `purchasing` não é tocada |
| D2 | O campo fica entre a Quantidade e o Custo; o aviso, sob o custo | Aprovado pelo usuário (2026-12-19): o fornecedor vem antes do valor que ele afeta, e o aviso fica junto do custo que o motiva |
| D3 | O aviso usa a mesma conta de "Equivale a …" (`Number`, 4 casas) e é só de leitura | Já é o padrão da seção (D3 da Transactions 10). Se o preço gravado diferir só na oitava casa (a API guarda por unidade-base com 8 casas), a tela não avisa e o backend grava: sem efeito visível no preço mostrado (4 casas) |
| D4 | O aviso aparece mesmo com a data de recebimento no passado | O último valor gravado vence, mesmo com data no passado (Inventory 54 D3); esconder o aviso seria prometer o contrário |
| D5 | Só fornecedores **ativos** entram na lista | A API recusa fornecedor inativo (`SUPPLIER_INACTIVE`); oferecer o que será recusado só gera erro |
| D6 | Erro de carga **não bloqueia** a Entrada | O fornecedor é opcional; travar o registro de uma Entrada por causa de uma lista opcional seria pior que registrar sem ele |
| D7 | Os textos de `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` são da tela, não do servidor | Os do servidor mandam reativar; na gaveta a pessoa escolhe outro ou registra sem. `SUPPLIER_NOT_LINKED` usa o texto do servidor, que já indica onde vincular |
| D8 | Escolher fornecedor não preenche o custo | Preencher mudaria o que a pessoa vê como "o que paguei"; o preço de referência já está no rótulo da opção (premissa aprovada em 2026-12-19) |
| D9 | `staleTime: 0` e `gcTime: 0` | O vínculo e o preço mudam pelo detalhe do insumo, pelo Editar fornecedor e por outra Entrada: o padrão de 30 s mostraria preço velho no rótulo e no aviso |
| D10 | O fornecedor da Entrada não aparece ainda na lista de Movimentações | Fora do pedido (§2); sugestão registrada |

**Risco conhecido, sem ação nesta spec:** uma Entrada com fornecedor muda o preço dele, e a feature `purchasing` guarda os fornecedores de um insumo por 30 s (`['purchasing', 'item-suppliers', id]`, padrão do `QueryClient`). Uma linha de compra aberta logo depois pode mostrar o preço de referência antigo por até 30 s. `movements` não importa as chaves da `purchasing`; se o usuário quiser fechar isso, é uma spec à parte (por exemplo, `staleTime: 0` naquela consulta).

## 12. Ajustes em outras specs e docs (ao concluir)

- `frontend/src/features/movements/README.md`: `components/`, `composables/`, `schemas/`.
- `docs/transactions/CHANGELOG.md` e `SUMMARY.md` (Transactions 23; fornecedor na Entrada); `docs/purchasing/SUMMARY.md`: tirar "e na Nova movimentação (Inventory 54): sem tela ainda" das "Pendências conhecidas"; `AGENT.md` §1: `transactions` passa a "até Transactions 23".
- `specs/transactions/README.md`: linha da Transactions 23 e dependências (a linha entra como Backlog nesta fase).
- Nota de revisão na [Transactions 21](./SPEC-21-FRONT-MANUAL-MOVEMENTS-BACK-TRANSACTIONS.md) **só se** o texto da spec descrever a gaveta da Entrada como "sem fornecedor" (a conferir ao concluir): `> **Revisão N (YYYY-MM-DD):** a Entrada ganha o fornecedor opcional (Transactions 23).`
- Aprendizado em `docs/transactions/learn/` a escrever **se** a verificação achar algo (regra `session-learnings`).

## 13. Critérios de aceite

- [ ] Na Entrada, depois de escolher um insumo comprado, aparece "Fornecedor (opcional)" entre a Quantidade e o Custo; "Sem fornecedor" é o padrão; nas outras três movimentações e para insumo produzido o campo não existe.
- [ ] A lista traz só os fornecedores **ativos e vinculados** ao insumo, com nome e preço por unidade de exibição, na ordem da API.
- [ ] Sem fornecedor ativo vinculado: campo desabilitado, "Nenhum fornecedor ativo vinculado a este insumo." e o link "Vincular no detalhe do insumo".
- [ ] Erro ao carregar: o texto e "Tentar novamente"; a Entrada continua registrável sem fornecedor.
- [ ] Com fornecedor escolhido e custo diferente do preço dele, a linha "O preço de X passa de … para …" aparece sob o custo (nos modos preço unitário e valor total, por unidade e por embalagem); sem preço, "Esta entrada define o preço de X: …"; custo igual ao preço, vazio ou inválido: nada.
- [ ] O corpo da Entrada leva `supplier_id` só quando há fornecedor; sem fornecedor o corpo é o de hoje, sem a chave.
- [ ] Trocar de insumo ou de tipo volta o campo para "Sem fornecedor".
- [ ] `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` mostram a mensagem sob o campo, limpam a escolha, releem a lista e **mantêm** o resto do formulário.
- [ ] `vue-tsc -p tsconfig.app.json`, lint e a suíte inteira do frontend (`npm run test`) sem falhas.
- [ ] **Navegador (skill `verify`, 1280 e 390 px, sem rolagem horizontal; precisa de backend e Vite locais):** Entrada com fornecedor e custo igual, maior e menor que o preço (o preço novo aparece no detalhe do insumo da Inventory 56, ou em Editar fornecedor, se a 56 ainda não existir); fornecedor sem preço; insumo sem fornecedor (o link leva ao detalhe do insumo); fornecedor desvinculado ou inativado em outra aba entre abrir a gaveta e registrar; estorno da Entrada com fornecedor devolvendo o preço anterior (regra do backend; confere só o resultado).

## 14. Casos de teste (Vitest; dados fictícios, ex.: "Hortifrúti São José", "Laticínios Boa Vista", insumo "Filé mignon")

### `schemas/item-supplier.schema.test.ts` (novo)

| # | Caso | Esperado |
|---|------|----------|
| 1 | Linha com preço, unidade `kg`, fornecedor ativo | Aceita |
| 2 | Sem preço (`price: null`); campos extras (`price_source` desconhecido, `primary_vendor_name`) | Aceita; os extras são descartados |
| 3 | `supplier.id` que não é UUID; `unit` desconhecida | Recusa |

### `schemas/movement-form.schema.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 4 | `movementFormDefaults()` | `supplierId: null` |
| 5 | Entrada com `supplierId` | `toCreateMovementPayload` leva `supplier_id` |
| 6 | Entrada sem `supplierId` | O corpo é igual ao de hoje, **sem** a chave `supplier_id` |
| 7 | Saída, Perda e Ajuste com `supplierId` preenchido (estado velho) | O corpo nunca leva `supplier_id` |
| 8 | `movementFormSchema` com `supplierId` qualquer | Nenhum erro novo (a regra é da API) |

### `utils.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 9 | `supplierOptionLabel` com preço `5.2000`, unidade `kg` | `Hortifrúti São José — R$ 5,20 / kg` |
| 10 | `supplierOptionLabel` sem preço | `Hortifrúti São José — sem preço` |
| 11 | `supplierOptionLabel` com 4 casas (`0.0123`, `g`) | `… — R$ 0,0123 / g` |
| 12 | `supplierPriceChange`, preço do fornecedor `5.2000`, custo por unidade de exibição `5.8000` | `{ from: '5.2000', to: '5.8000' }` |
| 13 | Preço igual (`5.2000` e `5.2000`) | `null` |
| 14 | Preço igual em escritas diferentes (`5.2` e `5.2000`) | `null` |
| 15 | Fornecedor sem preço e custo `5.8000` | `{ from: null, to: '5.8000' }` |
| 16 | Custo `null` | `null` |
| 17 | Custo menor que o preço (`4.9000` contra `5.2000`) | `{ from: '5.2000', to: '4.9000' }` |
| 18 | Preço do fornecedor `0.0052` (em `g`), custo `0.0053` | `{ from: '0.0052', to: '0.0053' }` |
| 19 | Diferença só na 5ª casa (`5.20001` contra `5.2000`) | `null` (comparação em 4 casas) |
| 20 | Fornecedor sem preço e custo `null` | `null` |

### `composables/useCreateMovement.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 21 | `SUPPLIER_NOT_LINKED` (`422`, `field: supplier_id`) | `fields.supplierId` com a mensagem do servidor; `dropSupplier` e `reloadSuppliers` verdadeiros; sem `dropItem` |
| 22 | `SUPPLIER_INACTIVE` (`409`) | `fields.supplierId` = `SUPPLIER_INACTIVE_MESSAGE`; `dropSupplier` e `reloadSuppliers` |
| 23 | `SUPPLIER_NOT_FOUND` (`404`) | `fields.supplierId` = `SUPPLIER_GONE_MESSAGE`; idem |
| 24 | `VALIDATION_ERROR` com `supplier_id` | `fields.supplierId` com a mensagem; sem `dropSupplier` |
| 25 | Os códigos de hoje (`ITEM_INACTIVE`, `PACKAGE_NOT_FOUND`...) | `dropSupplier` e `reloadSuppliers` falsos |
| 26 | Os outros três erros de fornecedor não derrubam o insumo | `dropItem` falso |
| 27 | Sucesso | Invalida `['inventory']` (inclui `itemSuppliers`) |

### `components/MovementSupplierField.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 28 | Com 2 fornecedores | "Sem fornecedor" selecionado e as duas opções com rótulo de preço |
| 29 | Escolher uma opção | Emite `update:modelValue` com o id |
| 30 | Voltar para "Sem fornecedor" | Emite `null` |
| 31 | Carregando | Desabilitado com "Carregando fornecedores…" |
| 32 | Erro de carga | Texto do erro e "Tentar novamente"; o botão emite `retry`; o campo fica em "Sem fornecedor" |
| 33 | Lista vazia | Desabilitado, "Nenhum fornecedor ativo vinculado a este insumo." e o link com o `itemId` na rota `estoque-insumo` |
| 34 | `error` do servidor | Aparece sob o campo |
| 35 | `disabled` | Select desabilitado |
| 36 | O valor escolhido some da lista (releitura) | Emite `null` |
| 37 | Rótulo acessível | "Fornecedor (opcional)" |
| 38 | Opção sem preço | "… — sem preço" |

### `components/MovementCostSection.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 39 | Entrada por kg, fornecedor a R$ 5,20 / kg, custo 5,80 | "O preço de Hortifrúti São José passa de R$ 5,20 / kg para R$ 5,80 / kg." (`role="status"`) |
| 40 | Fornecedor sem preço | "Esta entrada define o preço de Hortifrúti São José: R$ 5,80 / kg." |
| 41 | Custo igual ao preço; custo vazio | Sem linha |
| 42 | Por embalagem (Caixa 12 kg a R$ 72,00 → R$ 6,00 / kg) | A conta usa a embalagem: `para R$ 6,00 / kg` |
| 43 | Modo "Valor total" (R$ 60,00 por 10 kg) | `para R$ 6,00 / kg` |
| 44 | Sem fornecedor; Ajuste com aumento (com fornecedor, estado velho) | Nenhuma linha |

### `components/MovementDrawer.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 45 | Entrada sem insumo | O campo de fornecedor não aparece |
| 46 | Escolher insumo na Entrada | Chama `listItemSuppliers` e mostra o campo, entre a quantidade e o custo |
| 47 | Insumo com um fornecedor inativo e um ativo | Só o ativo na lista |
| 48 | Tipos Saída, Perda e Ajuste | Sem o campo; a consulta não é feita |
| 49 | Insumo produzido | Sem o campo |
| 50 | Registrar com fornecedor | `createMovement` recebe `supplier_id` |
| 51 | Registrar sem fornecedor | `createMovement` recebe o corpo de hoje, sem a chave |
| 52 | Trocar de insumo; trocar de tipo | O fornecedor volta para "Sem fornecedor" |
| 53 | `SUPPLIER_NOT_LINKED` | Mensagem sob o campo, escolha limpa, lista relida (`listItemSuppliers` de novo), quantidade e custo preservados |
| 54 | `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` | Mensagens da §10 |
| 55 | Erro ao carregar os fornecedores | A Entrada ainda registra sem fornecedor |
| 56 | Fechar e reabrir | O campo volta limpo (sem fornecedor, sem erro antigo) |

> **Isolamento de tenant e papel:** o `company_id` vem do JWT e a rota de Movimentações já é só de admin e estoquista; não há regra de tenant nem de papel nova no frontend. A verificação no navegador (§13) cobre o fluxo real.
