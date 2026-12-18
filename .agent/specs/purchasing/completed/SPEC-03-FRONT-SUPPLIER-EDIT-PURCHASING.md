# Purchasing 03 — Editar fornecedor: dados, situação, vendedores e Salvar único (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) e [Purchasing 02](./SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) (campos de dados, editor de vendedores, schema do formulário, `useLeaveGuard`, `toFormField`); [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) Revisão 1 (`GET` e `PATCH /suppliers/{supplier_id}`) |
| Bloqueia     | [Purchasing 04](../SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) (entra como mais uma seção do mesmo formulário e do mesmo Salvar) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3, 7 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01 e F-02; [revisões pedidas pelo design](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §2 e §6; Figma Fornecedores 03 · Editar (`2085:1535`) ([links](../../../docs/purchasing/figma/LINKS.md), Rodada 0 decisões 3 a 5) |

> **Revisão 1 (2026-12-18) — Fornecedores no menu Estoque (decisão do usuário, ver [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Revisão 1):** a rota é `/estoque/fornecedores/:supplierId` (nome `estoque-fornecedor`) e o breadcrumb, "Início › Estoque › Fornecedores › Fornecedor". O resto da spec não muda.

> **Revisão 1 (2026-12-18) — implementação:** (1) `structuredClone` não copia os proxies reativos do Vue: os valores do formulário são copiados por `cloneEditValues` (em `utils.ts`); (2) `SupplierEditForm` recebe o `feedback` já no mount (`watch` com `immediate`) e o expõe `reseed`, `discard`, `baseline` e `isDirty`; a view decide a confirmação de inativar; (3) `SUPPLIER_INACTIVE` sem `field=is_active` vira alerta; (4) arquivo de apoio fora da lista: `features/inventory/route.test.ts` (rota de edição); (5) verificação no navegador com a API simulada (pilha real "não verificada").
>
> **Fidelidade — Editar fornecedor** (Figma `2085:1535`, 1280 / 768 / 390 px, sem a seção de insumos, que é da Purchasing 04): cabeçalho com nome e selo, cartões de dados e de vendedores, Situação em alternador com a dica, barra de ações com contagem e botões, tudo conforme o frame; breadcrumb "Fornecedor" (D1). Conflito (`SUPPLIER_CHANGED`) verificado: alerta com o botão de recarregar e dados digitados mantidos; o `PATCH` enviou só `expected_updated_at` e `name`. Em 390 px os campos empilham, a barra de ações fica fixa na base e empilha os botões, sem rolagem horizontal.

---

## 1. Objetivo

A página **Editar fornecedor** em `/estoque/fornecedores/:supplierId`: um **formulário único** com "Salvar alterações" e "Descartar alterações". Dados, situação e vendedores só gravam no Salvar, **tudo ou nada**, pela gravação única da Inventory 52 (`PATCH /suppliers/{supplier_id}`, Revisão 1), com o token de concorrência `expected_updated_at`. A seção "Insumos e preços" do frame entra na Purchasing 04, no mesmo formulário e no mesmo Salvar; esta spec deixa o ponto de encaixe pronto.

## 2. Escopo

**Dentro do escopo**
- Rota `:supplierId`, view, carga do fornecedor, estados de carregando, erro e "não encontrado".
- Cabeçalho com nome, selo de situação e "Cadastrado em … · Atualizado em …".
- Cartão "Dados do fornecedor" (nome, descrição, **Situação**) e cartão "Vendedores", reaproveitando as peças da Purchasing 02.
- Barra de ações com contagem de alterações pendentes, "Descartar alterações" e "Salvar alterações".
- Montagem do corpo do `PATCH` só com o que mudou, tratamento de `SUPPLIER_CHANGED`, de erro por campo e por linha, confirmação ao inativar, confirmação ao descartar e ao sair.
- O aviso de "fornecedor cadastrado" quando a tela abre vindo do Cadastrar.

**Fora do escopo**
- A seção "Insumos e preços", a busca de insumo, o diálogo de preço, o desvincular e a paginação dos vínculos: Purchasing 04. O corpo do `PATCH` desta spec aceita o bloco `items` (tipo e passagem), mas a tela só o preenche na 04.
- Histórico de preço por tela (Inventory 53 D9).
- Rotas por ação de vendedor e de situação: saíram da Inventory 52 (Revisão 1, Q2 e Q3).
- Excluir fornecedor: nunca (decisão 8); inativar é o caminho.
- Mudança no backend.

---

## 3. Inventário do Figma

Frame **Fornecedores 03 · Editar fornecedor** (`2085:1535`), 1280 × 2259 px, lido pelo Figma MCP em 2026-12-18.

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Breadcrumb | "Início › Compras › Fornecedores › Distribuidora Alvorada" | **Diverge:** "Início › Estoque › Fornecedores › Fornecedor" (Revisão 1; o último item é fixo, D1) |
| Voltar | "Voltar para Fornecedores" | Igual |
| Cabeçalho | "Distribuidora Alvorada" com selo verde "Ativo"; abaixo "Cadastrado em 03/09/2026 · Atualizado em 15/12/2026" | Igual (nome e selo da situação **gravada**; datas de `created_at` e `updated_at`) |
| Cartão "Dados do fornecedor" | "Nome, observações e situação."; nome com a dica "De 2 a 120 caracteres."; descrição com "58/500"; "SITUAÇÃO" com o alternador **Ativo / Inativo** e a dica "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua." | Igual (`BaseSegmentedControl`) |
| Cartão "Vendedores" | "O vendedor principal aparece na lista de fornecedores."; "3 de 10 vendedores"; linhas com Nome, Telefone, rádio "Principal"/"Tornar principal" e lixeira; botão tracejado | O editor da Purchasing 02 |
| Cartão "Insumos e preços" | Busca, contador "12 insumos", tabela, paginação | Purchasing 04 |
| Barra de ações | "Nenhuma alteração para salvar" à esquerda; "Descartar alterações" e "Salvar alterações" (rosa, desabilitados) à direita | Igual; com alterações, "N alterações pendentes" e os botões ativos (§9.3) |

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Último item do breadcrumb | Nome do fornecedor | `Fornecedor`, texto fixo do `meta.title`: o contrato de navegação só lê título estático (Inventory 48 D5). O nome vai no `h1` (D1) |
| Dados de exemplo | Fictícios; "12 insumos" aqui contra "28" na lista para a mesma Distribuidora Alvorada ([revisões](../../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) §7) | Só incoerência dos dados de exemplo; a tela mostra `item_count` da API |
| Barra de ações | No fim do conteúdo | Fixa na base da janela enquanto a página for mais alta que a tela (D5) |

**Sem frame (desenho mínimo, a aprovar):** §9.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── route.ts                                   # ALTERAR — acrescenta ':supplierId' (§5)
├── constants.ts                               # ALTERAR — textos dos avisos (§8.1)
├── types.ts                                   # ALTERAR — UpdateSupplierPayload, SupplierItemsBlock, SupplierEditValues
├── utils.ts                                   # ALTERAR — toEditValues, buildUpdatePayload, countChanges (§8.3)
├── utils.test.ts                              # CRIAR
├── service.ts                                 # ALTERAR — getSupplier, updateSupplier (§8.2)
├── service.test.ts                            # ALTERAR
├── schemas/
│   └── supplier-form.schema.ts                # ALTERAR — supplierEditSchema (§7)
├── composables/
│   ├── useSupplier.ts                         # CRIAR — o fornecedor da página (§8.4)
│   ├── useSupplierEditForm.ts                 # CRIAR — formulário, sujo, descartar (§8.5)
│   ├── useSaveSupplier.ts                     # CRIAR — Salvar único e erros (§8.6)
│   ├── useSaveSupplier.test.ts                # CRIAR
│   └── useNotice.ts                           # CRIAR — aviso flutuante que some sozinho (§8.7)
├── components/
│   ├── SupplierEditForm.vue                   # CRIAR — cartões e barra (§9.1)
│   ├── SupplierEditForm.test.ts               # CRIAR
│   ├── SupplierStatusField.vue                # CRIAR — situação e a dica (§9.2)
│   ├── SupplierSaveBar.vue                    # CRIAR — barra de ações (§9.3)
│   └── SupplierSaveBar.test.ts                # CRIAR
└── views/
    ├── SupplierEditView.vue                   # CRIAR (§9.4)
    └── SupplierEditView.test.ts               # CRIAR
```

`SupplierDataFields.vue`, `SupplierVendorsEditor.vue` e `useLeaveGuard.ts` são da Purchasing 02 e só ganham o que o §9 aponta (o slot `#extra` já existe).

---

## 5. Rota e navegação

```ts
// inside 'fornecedores' → children, after 'novo'
{
  path: ':supplierId',
  name: SUPPLIER_EDIT_ROUTE_NAME,
  component: () => import('./views/SupplierEditView.vue'),
  props: true,
  // Static title: the navigation contract reads no dynamic title (Inventory 48 D5)
  meta: { title: 'Fornecedor' },
},
```

Papéis herdados da rota `fornecedores` (Purchasing 01 §5). Id fora do formato de UUID: o `GET` responde `422` ou `404`; a tela trata os dois como "não encontrado" (§9.4).

---

## 6. Contrato consumido

| Chamada | Corpo | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `GET /inventory/suppliers/{supplier_id}` | — | `SuccessResponse[SupplierOut]` | `SUPPLIER_NOT_FOUND` (404), `FORBIDDEN_ROLE`, rede, 5xx |
| `PATCH /inventory/suppliers/{supplier_id}` | `UpdateSupplierRequest` (abaixo) | `200` `SuccessResponse[SupplierOut]` já alterado | `SUPPLIER_CHANGED` (409), `SUPPLIER_ALREADY_EXISTS` (409, `field=name`), `VENDOR_NOT_FOUND` (404, `field=vendors.{i}.id`), `SUPPLIER_NOT_FOUND` (404), `SUPPLIER_INACTIVE` (409), `VALIDATION_ERROR` (422), `FORBIDDEN_ROLE` (403), rede, 5xx |

Corpo (Inventory 52 §4.1; só os campos que mudaram, `expected_updated_at` sempre):

```ts
interface UpdateSupplierPayload {
  expected_updated_at: string // the updated_at the form loaded (Q1)
  name?: string
  description?: string | null // null clears it
  is_active?: boolean
  vendors?: Array<{ id?: string; name: string; phone: string; is_primary: boolean }> // the whole list
  items?: SupplierItemsBlock // Purchasing 04; Inventory 53 §4.1
}
interface SupplierItemsBlock {
  link: Array<{ item_id: string; price?: string | null }>
  set_price: Array<{ item_id: string; price: string | null }> // the key is required: null clears
  unlink: string[]
}
```

- `vendors` vai como **lista completa** sempre que algo nos vendedores mudou: linha com `id` atualiza, sem `id` cria, vendedor que saiu da lista é removido pelo backend. A ordem é a da tela. Telefone só com dígitos.
- Corpo sem nenhuma mudança: a tela nem envia (o botão fica desabilitado, §9.3); se enviasse, o backend responde `200` sem gravar.
- Erro de negócio traz **o primeiro** e o caminho em `field` (`vendors.{i}.id`, `items.link.{i}.item_id`, `is_active`); o `ApiError.fields` já junta `field` e `details` (`api-contract.md` §5.4).

---

## 7. Schemas

`supplierEditSchema` em `schemas/supplier-form.schema.ts`: o mesmo `supplierFormSchema` da Purchasing 02 mais `is_active: z.boolean()`. Valores do formulário:

```ts
interface SupplierEditValues {
  name: string
  description: string
  is_active: boolean
  vendors: VendorFormRow[] // key (local), id (the vendor's, null for a new row), name, phone (masked text), is_primary
}
```

- `toEditValues(supplier: Supplier): SupplierEditValues`: `description` `null` → `''`; telefone dos vendedores com `formatPhone`; `key` novo por linha; vendedores na ordem da API (principal primeiro, depois por nome).
- `normalizeEditValues(values)`: nome e descrição aparados, vendedores sem `key` e com telefone em dígitos. É a forma usada para comparar e para montar o corpo.

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const SUPPLIER_SAVED_NOTICE = 'Alterações salvas.'
export const NOTICE_MS = 6000
```

(`SUPPLIER_CREATED_NOTICE` é da 02.)

### 8.2. `service.ts`

```ts
async getSupplier(supplierId: string): Promise<Supplier>
// http.get(`/inventory/suppliers/${encodeURIComponent(supplierId)}`), successEnvelope(supplierSchema)
async updateSupplier(supplierId: string, payload: UpdateSupplierPayload): Promise<Supplier>
// http.patch(same url, payload), successEnvelope(supplierSchema)
```

### 8.3. `utils.ts`

`buildUpdatePayload(baseline: SupplierEditValues, current: SupplierEditValues, expectedUpdatedAt: string, items?: SupplierItemsBlock): UpdateSupplierPayload`, sobre os valores normalizados:

- `name` só se mudou; `description` só se mudou (`''` vira `null`, que limpa); `is_active` só se mudou;
- `vendors` só se a lista mudou (linha adicionada, removida, reordenada de principal, nome ou telefone diferente); vai a lista completa;
- `items` só se tem alguma operação;
- `expected_updated_at` sempre.

`countChanges(baseline, current, itemOperations = 0): number`: nome, descrição e situação mudados contam 1 cada; cada vendedor adicionado, removido ou com nome, telefone ou principal diferente conta 1; soma `itemOperations` (a 04 passa a contagem de vínculos novos, preços corrigidos e desvínculos). Zero = formulário limpo.

`hasChanges = countChanges(...) > 0` é o único critério de "sujo" (D4).

### 8.4. `useSupplier(supplierId)`

`useQuery` com `purchasingKeys.supplier(id)` e `queryFn: supplierService.getSupplier`. `refetchOnWindowFocus: false` e `staleTime: Infinity`: o formulário parte de uma fotografia (o `updated_at` dela é o token) e nada pode trocá-la por baixo do que o usuário digita; ela só é refeita no "Recarregar" (§9.1) e após o Salvar. `retry: false` para `SUPPLIER_NOT_FOUND`.

### 8.5. `useSupplierEditForm(supplier)`

Cria o `useForm` do TanStack (padrão `useItemForm`): `defaultValues: toEditValues(supplier)`, `validators: { onChange: supplierEditSchema, onSubmit: supplierEditSchema }`. Expõe:

- `form`; `values` (store reativa); `baseline` (ref dos valores carregados);
- `changeCount` e `isDirty` (de `countChanges`, mais as operações da 04 quando houver);
- `reseed(supplier)`: `form.reset(toEditValues(supplier))` e novo `baseline` (usado depois do Salvar e do "Recarregar");
- `discard()`: `form.reset(baseline)`.

### 8.6. `useSaveSupplier(supplierId)`

`useMutation` de `supplierService.updateSupplier`. `save(values, baseline, expectedUpdatedAt, items?): Promise<SaveFeedback | null>`:

- Sucesso: `queryClient.setQueryData(purchasingKeys.supplier(id), result)`, `invalidateQueries(purchasingKeys.all)` e devolve `null`; quem chamou faz `reseed(result)` e o aviso `SUPPLIER_SAVED_NOTICE`.
- Erro: `SaveFeedback = { alert: string | null; fields: Record<string, string>; stale: boolean; notFound: boolean; focus: string | null }`, pelo **`code`**:

| `code` | Feedback |
|--------|----------|
| `SUPPLIER_CHANGED` | `stale: true`, `alert` = mensagem do servidor ("Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças.") |
| `VENDOR_NOT_FOUND` | `stale: true` (o vendedor que a tela tem já não existe: dados velhos), `alert` = mensagem do servidor |
| `SUPPLIER_NOT_FOUND` | `notFound: true` |
| `SUPPLIER_ALREADY_EXISTS` | `fields.name` = mensagem do servidor; foco no nome |
| `SUPPLIER_INACTIVE` | `fields.is_active` quando `field=is_active` (a gravação inativa e vincula juntas; a 04 mostra a mensagem junto da Situação); sem campo, `alert` |
| `VALIDATION_ERROR` | `fields` traduzidos por `toFormField` (`vendors.{i}.name|phone` → `vendors[{i}].name|phone`; `items.*` é da 04) |
| `FORBIDDEN_ROLE`, rede, 5xx, outros | `alert` com a mensagem do `ApiError` |

Os dados digitados **não** se perdem em nenhum erro.

### 8.7. `useNotice()`

O aviso flutuante da Team 04 §10.3 / `inventory/composables/useNotice.ts`: `notice`, `noticeTone`, `announce(message, tone)`, some depois de `NOTICE_MS` e limpa o timer ao sair (`onScopeDispose`). Copiado para a feature (uma feature não importa outra).

---

## 9. Componentes

### 9.1. `SupplierEditForm.vue`

Recebe `supplier: Supplier`, `feedback`, `saving`. Dono do `useSupplierEditForm`. Estrutura:

1. `BaseAlert tone="danger" live` com `feedback.alert`; quando `feedback.stale`, o alerta traz o botão **"Recarregar e descartar minhas alterações"**, que emite `reload` (a view refaz o `GET`, chama `reseed` e limpa o feedback; sem confirmação, o rótulo já diz o efeito).
2. Cartão "Dados do fornecedor" (`Truck`; "Nome, observações e situação."): `SupplierDataFields` com `SupplierStatusField` no slot `#extra`.
3. Cartão "Vendedores" (`Users`): `SupplierVendorsEditor`, com `errors` vindos de `feedback.fields` (`vendors[i].name|phone`).
4. Ponto de encaixe da Purchasing 04: o cartão "Insumos e preços" entra aqui, depois dos vendedores. Esta spec não desenha nada nesse lugar.
5. `SupplierSaveBar`.

Foco depois de um erro: o primeiro campo com erro, na ordem `SUPPLIER_FORM_FIELD_ORDER` (e a linha do vendedor, se for dela). Erro de servidor some quando o usuário edita aquele campo (como na 02).

### 9.2. `SupplierStatusField.vue`

`BaseSegmentedControl` (`legend` "Situação", opções "Ativo" e "Inativo", `v-model` do `is_active` convertido em `'active'`/`'inactive'`) e a dica "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua." Com `fields.is_active`, a mensagem do servidor aparece abaixo, em erro.

### 9.3. `SupplierSaveBar.vue`

Cartão fixo na base da janela (`sticky bottom-4 z-10`, com sombra), no fim do conteúdo da página. Props: `changeCount`, `saving`. Emite `discard` e `save`.

| Estado | Texto à esquerda | Botões |
|--------|------------------|--------|
| Sem alterações | "Nenhuma alteração para salvar" | "Descartar alterações" (secundário) e "Salvar alterações" (primário, `Save`), **desabilitados** |
| Com alterações | "1 alteração pendente" / "N alterações pendentes" (`aria-live="polite"`) | Ativos |
| Salvando | Mantém o texto | "Salvar alterações" com `loading`; os dois desabilitados |

No celular os botões ocupam a largura toda, empilhados com o primário primeiro.

### 9.4. `SupplierEditView.vue`

`<section aria-labelledby="supplier-edit-title" class="mx-auto flex max-w-4xl flex-col gap-6 pb-4">`:

- Botão "Voltar para Fornecedores" (passa pelo guarda de saída).
- Cabeçalho: `h1` com o nome **gravado**, `BaseBadge` "Ativo" (verde) ou "Inativo" (neutro), e a linha "Cadastrado em {formatDate(created_at)} · Atualizado em {formatDate(updated_at)}".
- `SupplierEditForm`.
- `useLeaveGuard(isDirty)` (Purchasing 02 §8.4) com a confirmação de saída (§10).
- `BaseConfirmDialog` de **descartar** e o de **inativar** (§10).
- Aviso flutuante (`useNotice`) no rodapé da tela, como `GroupsView` (`pointer-events-none fixed inset-x-4 bottom-4`, `BaseAlert` com `live`).

Estados da página, sem frame (desenho mínimo, a aprovar):

| Estado | Mostra |
|--------|--------|
| Carregando | Voltar visível; `BaseSkeleton` no título e nos cartões |
| Erro de carga | `BaseAlert danger` com a mensagem do servidor e "Tentar novamente" |
| Não encontrado (`SUPPLIER_NOT_FOUND` ou id inválido) | `BaseEmptyState` título "Fornecedor não encontrado", texto "Ele pode ter sido removido ou não pertencer a esta empresa.", botão "Voltar para Fornecedores" |
| Fornecedor inativo | Selo "Inativo" no cabeçalho e "Inativo" marcado na Situação; todo o resto continua editável (Inventory 52 §6.2.3) |
| Veio do Cadastrar (`history.state.created`) | Aviso flutuante `SUPPLIER_CREATED_NOTICE`, uma vez (a leitura limpa o estado com `history.replaceState`) |

### 9.5. Fluxos

- **Salvar:** com formulário válido e sujo, abre o `useSaveSupplier`. Se `is_active` passou de `true` para `false`, pergunta antes (§10). Sucesso: `reseed`, aviso "Alterações salvas.", `h1`, selo e datas passam a mostrar o que veio do servidor.
- **Descartar:** confirma e `discard()`.
- **Recarregar** (§9.1): `refetch` do fornecedor, `reseed`, limpa o feedback.

---

## 10. Ações e erros

| Ação | Confirmação | Texto |
|------|-------------|-------|
| Inativar (ao Salvar, `is_active` de ativo para inativo) | `BaseConfirmDialog` `tone="danger"` | Título "Inativar {nome}?"; texto "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua."; confirmar "Inativar e salvar"; cancelar "Cancelar". Reativar não pergunta |
| Descartar alterações | `BaseConfirmDialog` `tone="neutral"` | "Descartar as alterações?" · "Os dados voltam ao último estado salvo." · "Descartar" |
| Sair com alterações | `BaseConfirmDialog` `tone="neutral"` | "Sair sem salvar?" · "Há alterações deste fornecedor que ainda não foram salvas. Se sair agora, elas serão perdidas." · confirmar "Sair sem salvar" · cancelar "Continuar editando" |

Erros do §8.6. O corpo de erro nunca é lido por `status`; sempre pelo `code`.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Último item do breadcrumb: "Fornecedor" (fixo); o nome vai no `h1` | A navegação lê só `meta.title` estático (Inventory 48 D5); o frame mostra o nome, a spec vence |
| D2 | A tela só envia o que mudou; `vendors` vai como lista completa | A semântica da Inventory 52 §4.1: o que não vai, não muda; vendedor ausente da lista é removido |
| D3 | O `expected_updated_at` é o `updated_at` da última fotografia lida (carga, Salvar ou "Recarregar"); sem refetch ao voltar o foco | Um refetch por baixo do formulário trocaria o token sem trazer as edições do outro usuário |
| D4 | "Sujo" = `countChanges > 0` sobre valores normalizados | Voltar ao valor original deixa de contar como alteração, sem depender do `isDirty` da biblioteca; a mesma conta alimenta a barra |
| D5 | Barra de ações fixa na base da janela | O Editar com 10 vendedores e a tabela de insumos passa de uma tela; sem isso o Salvar some |
| D6 | `SUPPLIER_CHANGED` e `VENDOR_NOT_FOUND` levam ao mesmo alerta com "Recarregar e descartar minhas alterações" | Em ambos a fotografia ficou velha; recarregar é o único caminho seguro (Q1 do design) |
| D7 | Inativar pergunta ao Salvar, não ao mexer na Situação | A situação só grava no Salvar (Rodada 0 decisão 3); perguntar antes seria cedo e perguntar depois, tarde |
| D8 | Descartar pede confirmação | Pode apagar muitas edições, incluindo vínculos e preços (04) |
| D9 | Ponto de encaixe da 04: o cartão "Insumos e preços" e o bloco `items` do corpo | Cada spec é uma entrega testável; o Salvar único já nasce com o campo `items` no tipo e no `buildUpdatePayload` |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/CHANGELOG.md`; `SUMMARY.md` ao fim da série.
- `frontend/src/features/purchasing/README.md`.
- Aprendizados da implementação em `docs/purchasing/learn/` (regra `session-learnings`).

---

## 13. Critérios de aceite

- [x] `/estoque/fornecedores/:supplierId` mostra o cabeçalho (nome, selo, datas), os cartões de dados e de vendedores e a barra, como o frame 03.
- [x] A Situação é um alternador Ativo/Inativo com a dica do frame; inativar pede confirmação ao Salvar.
- [x] Nada grava antes do Salvar; "Salvar alterações" faz **uma** chamada `PATCH` com `expected_updated_at` e só o que mudou.
- [x] Barra: "Nenhuma alteração para salvar" com botões desabilitados; "N alterações pendentes" com botões ativos.
- [x] "Descartar alterações" confirma e volta ao último estado salvo; sair sem salvar confirma.
- [x] `SUPPLIER_CHANGED` mostra o alerta com "Recarregar e descartar minhas alterações"; os dados digitados ficam até o usuário recarregar.
- [x] Erro de nome repetido aparece no campo; erro de telefone aparece na linha do vendedor certa.
- [x] Depois do Salvar, o cabeçalho e "Atualizado em" mostram o retorno do servidor e a barra volta a "Nenhuma alteração".
- [x] Vindo do Cadastrar, o aviso "Fornecedor cadastrado…" aparece uma vez.
- [x] Fornecedor inexistente mostra "Fornecedor não encontrado".
- [x] Tablet e celular sem rolagem horizontal (390 px); barra fixa não cobre o último campo (`pb` na página).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` passam.
- [x] Verificação visual contra o frame `2085:1535` em 1280, 768 e 390 px (skill `verify`; API simulada se preciso, "não verificado" para a pilha real).

## 14. Casos de teste

**`utils.test.ts`**
1. `toEditValues`: `description: null` vira `''`; telefone formatado; um `key` distinto por linha.
2. `buildUpdatePayload` sem mudança: só `expected_updated_at`.
3. Só o nome mudou: `name` e o token, nada mais.
4. Descrição apagada → `description: null`; descrição igual → ausente.
5. Situação mudada → `is_active`.
6. Vendedor novo, editado e removido: `vendors` com a lista completa, linhas existentes com `id`, a nova sem, o removido ausente; telefone só com dígitos.
7. Trocar o principal muda `vendors`.
8. `items` entra no corpo só quando tem operação.
9. `countChanges`: nome + descrição + situação = 3; um vendedor adicionado + um removido = 2; soma `itemOperations`; zero quando tudo igual (inclusive ao desfazer a edição).

**`composables/useSaveSupplier.test.ts`**
10. Sucesso: guarda o retorno em `purchasingKeys.supplier(id)`, invalida `purchasingKeys.all`, devolve `null`.
11. `SUPPLIER_CHANGED` → `stale: true` com a mensagem do servidor.
12. `VENDOR_NOT_FOUND` com `field=vendors.1.id` → `stale: true`.
13. `SUPPLIER_NOT_FOUND` → `notFound: true`.
14. `SUPPLIER_ALREADY_EXISTS` → `fields.name`, `focus: 'name'`.
15. `SUPPLIER_INACTIVE` com `field=is_active` → `fields.is_active`.
16. `VALIDATION_ERROR` com `vendors.0.phone` → `fields['vendors[0].phone']`.
17. `FORBIDDEN_ROLE` e erro de rede → `alert`; nenhum dado digitado se perde.

**`components/SupplierSaveBar.test.ts`**
18. Sem alterações: texto "Nenhuma alteração para salvar" e os dois botões desabilitados.
19. `changeCount` 1 → "1 alteração pendente"; 3 → "3 alterações pendentes"; botões ativos emitem `discard` e `save`.
20. `saving` desabilita os dois e põe `loading` no salvar.

**`components/SupplierEditForm.test.ts`**
21. Mostra nome, descrição, situação e vendedores do fornecedor.
22. Editar o nome liga a barra ("1 alteração pendente"); voltar ao texto original a desliga.
23. Marcar "Inativo" mostra a dica e conta como alteração.
24. `feedback.stale` mostra o botão "Recarregar e descartar minhas alterações", que emite `reload`.
25. `feedback.fields['vendors[1].phone']` marca a segunda linha.
26. Erro do servidor no nome some ao editar o campo.

**`views/SupplierEditView.test.ts`**
27. Carrega, mostra `h1` com o nome, selo "Ativo" e as datas formatadas.
28. Fornecedor inativo mostra o selo "Inativo".
29. `SUPPLIER_NOT_FOUND` mostra "Fornecedor não encontrado" e o botão volta à lista.
30. Erro de carga mostra "Tentar novamente".
31. Salvar sem inativar chama o service uma vez, com só o que mudou, e mostra "Alterações salvas.".
32. Salvar com ativo → inativo abre "Inativar {nome}?"; "Cancelar" não chama o service; "Inativar e salvar" chama com `is_active: false`.
33. "Descartar alterações" confirma e restaura os valores.
34. Sair com alterações abre "Sair sem salvar?"; "Continuar editando" fica; "Sair sem salvar" sai; depois de salvar, sair não pergunta.
35. `history.state.created` mostra o aviso de cadastro uma vez.
36. Duas pessoas: `SUPPLIER_CHANGED` mantém os campos digitados, mostra o alerta; "Recarregar…" refaz o `GET`, restaura os campos com a versão nova e limpa o alerta.
37. O `expected_updated_at` enviado é o do último `GET` (e o novo, depois de um Salvar).
