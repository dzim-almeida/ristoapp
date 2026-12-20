# Inventory 58 — Fornecedores no cadastro do insumo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-20) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Inventory 57](./SPEC-57-ITEM-SUPPLIERS-ON-CREATE-INVENTORY.md) (`suppliers` no `POST /items`, atômico); [Inventory 56](./SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md) (`useSupplierSearch`, `searchSuppliers`, formatadores e o padrão visual do cartão de fornecedores, na mesma feature); a tela `AddItemView` de hoje |
| Bloqueia     | — |
| Referência   | [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) I-02; pedido do usuário em 2026-12-20; **sem frame no Figma** (desenho mínimo em §3, a aprovar com esta spec) |

> **Revisão 1 (2026-12-20) — implementação:** (1) A busca da seção usa o `BaseCombobox` em modo `search-only` (como a `ItemSearchField` da Purchasing 04), porque só nesse modo o campo volta a ficar vazio depois de escolher; a lista só aparece com 2 letras ou mais. (2) A lixeira da linha fica **dentro** do bloco `data-field="suppliers[i].supplierId"`: o foco de um erro do servidor cai nela, a caminho de remover o fornecedor (o foco só acha `input` ou `button` dentro do bloco). (3) O preço inválido (zero ou acima do teto) aparece sob o campo desde que é digitado e o envio é barrado com o foco na linha (caso 39). (4) Os casos 28 a 32 do componente e 33 a 40 da tela cobrem o desenho; a tela usa os eventos `add` e `price` da seção para montar a lista (a busca real é testada no componente, casos 22 a 25, e a falha da busca, no caso 40). (5) Verificado: Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint sem achados (ver o resumo); **navegador e pilha real: não verificado**.

## 1. Objetivo

No cadastro do insumo (`/estoque/novo`), o admin e o estoquista podem **escolher os fornecedores** do insumo, com o preço opcional de cada um, antes de salvar. Ao salvar, o insumo e os vínculos são gravados juntos (Inventory 57): se um fornecedor for recusado, nada é criado e a tela mostra o erro na linha dele.

## 2. Escopo

**Dentro do escopo**
- Seção "Fornecedores" no cadastro, depois das embalagens: busca de fornecedor ativo, lista dos escolhidos (até 20) com preço opcional e remover.
- Envio de `suppliers` no `POST /items`; erros por linha.
- Limpar a lista em "Cadastrar outro".

**Fora do escopo**
- Edição do insumo existente (cartão do detalhe: Inventory 56) e a troca de unidade base.
- Fornecedor na importação por planilha.
- Cadastrar fornecedor novo a partir daqui (o fornecedor se cadastra em Estoque › Fornecedores).
- Rota nova: nenhuma.

## 3. Desenho mínimo (sem frame; a aprovar)

Seção no fim do formulário, antes do rodapé "Salvar Insumo", no padrão da seção de embalagens:

| Bloco | Desenho |
|-------|---------|
| Cabeçalho | `BaseSectionHeader` com ícone `Store`: "Fornecedores" e "Opcional. Escolha os fornecedores deste insumo e, se quiser, o preço de cada um. Dá para fazer isso depois, no detalhe do insumo." (texto proposto) |
| Contador | "N de 20 fornecedores" |
| Busca | `BaseCombobox` "Buscar fornecedor por nome" (mínimo 2 letras, só ativos; os já escolhidos aparecem desabilitados com "Já adicionado"); a opção mostra o nome e o vendedor principal |
| Linha escolhida | Nome em negrito, "Vendedor: …" (se houver), campo "Preço por {unidade}" (`BaseDecimalInput`, 4 casas, "R$", opcional, "0,00") e a lixeira "Remover {nome}" |
| Sem unidade escolhida | O rótulo do preço é "Preço por unidade do insumo" e o campo fica desabilitado, com a dica "Escolha a unidade do insumo para informar o preço." |
| Vazio | "Nenhum fornecedor escolhido." |
| Erro por linha | A mensagem do servidor em vermelho sob o nome (`role="alert"`) |
| Erro da lista | `BaseAlert` danger acima da busca |
| Celular | A linha empilha: nome, preço, lixeira |

**Unidade mudou:** o preço vale por unidade de exibição, então ao trocar a unidade para outra grandeza **ou** de kg para g, de L para ml etc., os preços digitados são **limpos** e a seção mostra, em `role="status"`, "A unidade mudou: informe os preços de novo." (texto proposto). A lista de fornecedores permanece.

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/inventory/types.ts` | alterar | `NewItemSupplier` e `suppliers?` no `CreateItemPayload` (§7) |
| `frontend/src/features/inventory/constants.ts` | alterar | `'suppliers'` em `ITEM_FORM_FIELD_ORDER`; textos da seção (§8) |
| `frontend/src/features/inventory/schemas/item-form.schema.ts` | alterar | `toSuppliersPayload(rows)` e a validação do preço (§7) |
| `frontend/src/features/inventory/composables/useNewItemSuppliers.ts` | criar | A lista escolhida, em estado local (§8.1) |
| `frontend/src/features/inventory/composables/useCreateItem.ts` | alterar | `submit(values, suppliers)`, mapa dos campos `suppliers.*`, `screenOrder` (§8.2) |
| `frontend/src/features/inventory/components/NewItemSuppliersSection.vue` | criar | A seção (§9.1) |
| `frontend/src/features/inventory/views/AddItemView.vue` | alterar | Monta a seção, passa a lista ao `submit`, limpa em "Cadastrar outro", limpa os preços ao mudar a unidade (§9.2) |
| `frontend/src/features/inventory/README.md` | alterar | Linhas de `components/` e `composables/` |
| `frontend/src/features/inventory/schemas/item-form.schema.test.ts` | alterar | Casos 1 a 4 |
| `frontend/src/features/inventory/composables/useNewItemSuppliers.test.ts` | criar | Casos 5 a 12 |
| `frontend/src/features/inventory/composables/useCreateItem.test.ts` | alterar | Casos 13 a 19 |
| `frontend/src/features/inventory/components/NewItemSuppliersSection.test.ts` | criar | Casos 20 a 32 |
| `frontend/src/features/inventory/views/AddItemView.test.ts` | alterar | Casos 33 a 40 |

Nenhum arquivo fora do `inventory`; `backend/` não muda (é a Inventory 57). `ItemFormValues` **não** muda (D2), então a edição do insumo e a troca de unidade base não são tocadas.

**Testes existentes a conferir:** `useCreateItem.test.ts` (o `toFeedback` e o mapa de campos ganham chaves; os testes de hoje seguem iguais), `item-form.schema.test.ts` (`toCreateItemPayload(milho())` com `toEqual`: **não** muda, o corpo de hoje sai sem `suppliers`, pois quem junta a lista é `useCreateItem`), `AddItemView.test.ts` (a seção só consulta a API depois de 2 letras digitadas: nenhum spy novo é preciso) e `BaseUnitChangeView.test.ts` (usa `ITEM_FORM_FIELD_ORDER`, que ganha `'suppliers'` no fim: o filtro por chave segue igual).

## 5. Rota e navegação

Nenhuma. Depois de salvar vale o fluxo de hoje (diálogo "Insumo cadastrado": "Cadastrar outro" ou voltar à lista).

## 6. Contrato consumido

| Chamada | Corpo | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `POST /inventory/items` | o de hoje + `suppliers: [{ supplier_id, price }]` (só quando há fornecedor escolhido; `price` texto de ponto fixo ou `null`) | `201`, `ItemOut` | os de hoje + `SUPPLIER_NOT_FOUND` (`404`, `suppliers.{i}.supplier_id`), `SUPPLIER_INACTIVE` (`409`, idem), `VALIDATION_ERROR` (`suppliers`, `suppliers.{i}.price`, `suppliers.{i}.supplier_id`) |
| `GET /inventory/suppliers` | `search`, `status=active`, `page_size=20` | `PaginatedResponse[SupplierListOut]` | rede e 5xx (a busca mostra "Não foi possível buscar os fornecedores.") |

Tudo ou nada: com qualquer erro nenhum insumo existe.

## 7. Schemas e tipos

```ts
// types.ts
/** A supplier chosen on the registration form; the price is per display unit of the item. */
export interface NewItemSupplier {
  supplierId: string
  name: string
  vendorName: string | null
  price: string | null
}
// CreateItemPayload gains: suppliers?: { supplier_id: string; price: string | null }[]
```

`schemas/item-form.schema.ts`:

```ts
/** The suppliers of the body; empty list = no key at all (the body of today). */
export function toSuppliersPayload(rows: NewItemSupplier[]): CreateItemPayload['suppliers'] {
  return rows.length ? rows.map((row) => ({ supplier_id: row.supplierId, price: row.price })) : undefined
}

/** Message of a price that the API would refuse: zero or above the ceiling (as the supplier dialogs). */
export function supplierPriceMessage(price: string | null): string | null { /* uses supplierPriceFormSchema */ }
```

`supplierPriceMessage` usa o `supplierPriceFormSchema` da Inventory 56 (`item-supplier-form.schema.ts`, mesma feature).

## 8. Dados

### 8.1. `useNewItemSuppliers()`

Estado local da tela (não vai para o TanStack Form: a lista de objetos com busca não cabe nos valores do formulário, D2):

| Item | Regra |
|------|-------|
| `rows` | `ref<NewItemSupplier[]>([])`, na ordem em que foram escolhidos |
| `add(option)` | Acrescenta (nome, vendedor principal, `price: null`); recusa o repetido e o 21º (`atLimit`) |
| `remove(supplierId)` | Tira da lista |
| `setPrice(supplierId, price)` | Troca o preço |
| `clearPrices()` | Zera os preços (mudança de unidade); devolve `true` se algum tinha valor |
| `clear()` | Esvazia (Cadastrar outro) |
| `atLimit` | `rows.length >= SUPPLIERS_PER_ITEM_MAX` |

### 8.2. `useCreateItem`

- `submit(values, suppliers)` envia `{ ...toCreateItemPayload(values), suppliers: toSuppliersPayload(suppliers) }` (a chave só existe quando há fornecedor).
- `toFormField`: `suppliers` → `suppliers`; `suppliers.{i}.supplier_id` → `suppliers[{i}].supplierId`; `suppliers.{i}.price` → `suppliers[{i}].price`.
- `screenOrder` põe `suppliers` depois de `packages` (por linha, como as embalagens).
- `SUPPLIER_NOT_FOUND` e `SUPPLIER_INACTIVE` chegam como erro da linha (pelo `field`); sem `field` cairiam no alerta geral.
- Depois do sucesso a lista é limpa pela tela (§9.2), não pelo composable.

### 8.3. `constants.ts`

```ts
export const NEW_ITEM_SUPPLIERS_HINT = 'Opcional. Escolha os fornecedores deste insumo e, se quiser, o preço de cada um. Dá para fazer isso depois, no detalhe do insumo.'
export const NEW_ITEM_SUPPLIERS_EMPTY = 'Nenhum fornecedor escolhido.'
export const NEW_ITEM_PRICE_NEEDS_UNIT = 'Escolha a unidade do insumo para informar o preço.'
export const NEW_ITEM_UNIT_CHANGED = 'A unidade mudou: informe os preços de novo.'
// ITEM_FORM_FIELD_ORDER gains 'suppliers' after 'packages'
```

(`SUPPLIERS_PER_ITEM_MAX`, `SUPPLIER_SEARCH_*` e `useSupplierSearch` já existem desde a Inventory 56.)

## 9. Componentes

### 9.1. `NewItemSuppliersSection.vue`

Props: `rows: NewItemSupplier[]`, `unit: Unit | null`, `errors: ItemFieldErrors` (os erros do servidor da seção, chaves `suppliers`, `suppliers[i].supplierId`, `suppliers[i].price`), `atLimit: boolean`, `unitChanged: boolean`. Eventos: `add(option: SupplierOption)`, `remove(supplierId)`, `price(supplierId, value)`, `edited(field)` (limpa o erro do campo, como as outras seções). Usa `useSupplierSearch` (Inventory 56). A linha leva `data-field="suppliers[i].supplierId"` e a lixeira recebe o foco quando a tela pede foco na linha com erro. Preço com erro de cliente (`supplierPriceMessage`) aparece sob o campo logo que o valor sai de foco ou no envio.

### 9.2. `AddItemView.vue`

- Monta a seção depois de `ItemPackagesSection`; `useNewItemSuppliers()` mora na tela.
- `onSubmit`: antes de enviar, se algum preço tem mensagem de `supplierPriceMessage`, não envia e leva o foco à linha.
- `submit(values, rows.value)`; em sucesso, a lista só é limpa em "Cadastrar outro" (`registerAnother` chama `clear()`); ao voltar à lista a tela é desmontada.
- `watch(unit)`: quando a unidade muda (qualquer troca, inclusive kg↔g, porque o preço é por unidade de exibição), chama `clearPrices()` e, se algum preço foi limpo, liga `unitChanged` (some quando o usuário digita um preço ou remove todos).
- Com erro de fornecedor, o foco vai à linha (`focusField('suppliers[i].supplierId')`).

## 10. Ações e erros

| Situação | `code` | Tela |
|----------|--------|------|
| Fornecedor apagado ou de outra empresa | `SUPPLIER_NOT_FOUND` (`suppliers.{i}.supplier_id`) | Mensagem do servidor na linha; o usuário a remove; nada foi criado |
| Fornecedor inativado depois da busca | `SUPPLIER_INACTIVE` (idem) | Mensagem do servidor na linha |
| Preço recusado | `VALIDATION_ERROR` (`suppliers.{i}.price`) | Sob o campo de preço da linha |
| Repetido ou mais de 20 (a tela não deixa) | `VALIDATION_ERROR` (`suppliers`) | `BaseAlert` da seção |
| Demais erros do cadastro | os de hoje | Os de hoje |

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Uma chamada só (`POST /items` com `suppliers`) | A abordagem atômica escolhida pelo usuário (2026-12-20), Inventory 57 |
| D2 | A lista escolhida fica em estado local da tela, fora do TanStack Form e de `ItemFormValues` | `ItemFormValues` serve também à edição e à troca de unidade base; um array de objetos com busca não é campo de formulário e não se valida por `onChange` do schema |
| D3 | Mudar a unidade limpa os preços (com aviso), mas mantém os fornecedores | O preço é por unidade de exibição: 24 por kg não é 24 por g; manter o número calado gravaria um preço errado |
| D4 | Só fornecedor ativo na busca; erro de servidor por linha, sem apagar a escolha | Mesma regra da Inventory 56 (D9); a pessoa decide remover |
| D5 | Sem "cadastrar fornecedor" aqui | Fora do pedido; o fornecedor tem tela própria |

## 12. Ajustes em outras specs e docs (ao concluir)

`frontend/src/features/inventory/README.md`; `docs/inventory/CHANGELOG.md` e `SUMMARY.md`; `AGENT.md` §1 (`inventory` até Inventory 58); `docs/purchasing/SUMMARY.md` (menção). Nota de revisão na [Inventory 56](./SPEC-56-FRONT-ITEM-SUPPLIERS-INVENTORY.md): "o cadastro também escolhe fornecedores (Inventory 58)".

## 13. Critérios de aceite

- [ ] O cadastro mostra "Fornecedores" depois das embalagens; escolher, remover e informar o preço funcionam.
- [ ] A busca mostra só fornecedores ativos, com "Já adicionado" nos escolhidos; o 21º não entra.
- [ ] Salvar envia `suppliers` só quando há fornecedor; o corpo sem fornecedor é o de hoje.
- [ ] Depois de salvar, o insumo mostra os fornecedores e os preços no detalhe (Inventory 56).
- [ ] Erro de fornecedor mostra a mensagem na linha, leva o foco a ela e não cria o insumo.
- [ ] Trocar a unidade limpa os preços e avisa; "Cadastrar outro" limpa a seção.
- [ ] `vue-tsc -p tsconfig.app.json`, lint e `npm run test` inteiro sem falhas.
- [ ] **Navegador (skill `verify`, 1280 e 390 px, com o backend da Inventory 57):** cadastrar com dois fornecedores (um com preço), com fornecedor inativado em outra aba entre a busca e o envio, e conferir o detalhe do insumo criado.

## 14. Casos de teste (Vitest; dados fictícios)

### `item-form.schema.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 1 | `toSuppliersPayload([])` | `undefined` (nenhuma chave) |
| 2 | Duas linhas, uma com preço | `[{ supplier_id, price: '24.5000' }, { supplier_id, price: null }]` |
| 3 | `supplierPriceMessage` com `null`, `'0'`, `'100000'`, `'24.5'` | `null`, "Informe um preço maior que zero.", "O preço pode ir até R$ 99.999,9999.", `null` |
| 4 | `toCreateItemPayload(milho())` | Sem a chave `suppliers` |

### `useNewItemSuppliers.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 5 | `add` | A linha entra com nome, vendedor e `price: null` |
| 6 | `add` do mesmo fornecedor | Não duplica |
| 7 | 20 adicionados, o 21º | Não entra; `atLimit` verdadeiro |
| 8 | `remove` | Tira só o escolhido |
| 9 | `setPrice` | Troca o preço da linha |
| 10 | `clearPrices` com e sem preço digitado | `true` e `false`; os fornecedores ficam |
| 11 | `clear` | Esvazia |
| 12 | Ordem | A da escolha |

### `useCreateItem.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 13 | `submit` com fornecedores | `createItem` recebe `suppliers` |
| 14 | `submit` sem fornecedores | O corpo de hoje, sem `suppliers` |
| 15 | `toFormField('suppliers.1.supplier_id')` | `suppliers[1].supplierId` |
| 16 | `toFormField('suppliers.0.price')` | `suppliers[0].price` |
| 17 | `toFormField('suppliers')` | `suppliers` |
| 18 | `SUPPLIER_INACTIVE` com `field` da linha | Erro no campo da linha; `focus` nele; sem alerta geral |
| 19 | O foco vai ao primeiro erro em ordem de tela (nome antes de fornecedor; fornecedor depois das embalagens) | A ordem certa |

### `NewItemSuppliersSection.test.ts`

| # | Caso | Esperado |
|---|------|----------|
| 20 | Vazia | "Nenhum fornecedor escolhido." e "0 de 20 fornecedores" |
| 21 | Com 2 linhas | Nome, "Vendedor: …", campo de preço, lixeira e "2 de 20 fornecedores" |
| 22 | Menos de 2 letras | "Digite ao menos 2 letras." e nenhuma busca |
| 23 | Busca com resultado | Opções com nome e vendedor |
| 24 | Fornecedor já escolhido | Desabilitado com "Já adicionado" |
| 25 | Escolher uma opção | Emite `add` e limpa a busca |
| 26 | Digitar preço | Emite `price` com o texto de ponto fixo |
| 27 | Lixeira | Emite `remove`; rótulo "Remover {nome}" |
| 28 | Sem unidade | Preço desabilitado, com a dica; rótulo "Preço por unidade do insumo" |
| 29 | Com unidade `kg` | Rótulo "Preço por kg" |
| 30 | Erro de linha e de preço do servidor | Aparecem sob o nome e sob o campo, com `role="alert"` |
| 31 | `unitChanged` | Mostra "A unidade mudou: informe os preços de novo." |
| 32 | 20 escolhidos | A busca fica desabilitada com a dica do limite |

### `AddItemView.test.ts` (acrescentar)

| # | Caso | Esperado |
|---|------|----------|
| 33 | Cadastro sem fornecedor | O corpo é o de hoje |
| 34 | Cadastro com dois fornecedores | `createItem` recebe `suppliers` com os preços |
| 35 | `SUPPLIER_INACTIVE` na linha 1 | A mensagem na linha, o foco nela, o insumo não "criado" (sem diálogo de sucesso) |
| 36 | Trocar a unidade com preço digitado | Preços limpos, aviso visível, fornecedores mantidos |
| 37 | Trocar kg↔g | Também limpa (D3) |
| 38 | "Cadastrar outro" | A seção volta vazia |
| 39 | Preço `0` | Não envia; foco na linha |
| 40 | Busca de fornecedor com erro | "Não foi possível buscar os fornecedores." |

> **Isolamento de tenant e papel:** `company_id` e papel vêm do JWT; o cadastro já é só de admin e estoquista (rota e menu). A verificação no navegador cobre o fluxo com o backend real.
