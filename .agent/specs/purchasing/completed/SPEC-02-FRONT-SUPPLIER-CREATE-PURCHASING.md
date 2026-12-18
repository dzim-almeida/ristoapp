# Purchasing 02 — Cadastrar fornecedor (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-18) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) (rota, service, constantes, schemas de resposta); [Inventory 52](../../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) (`POST /suppliers`) |
| Bloqueia     | [Purchasing 03](../SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) (reaproveita os campos de dados, o editor de vendedores e o schema do formulário) |
| Referência   | [Acordo de Compras](../../../docs/purchasing/ACORDO.md) decisões 3 e 8; [V2](../../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md) F-01 e F-02; Figma Fornecedores 02 · Cadastrar (`2085:1297`) ([links](../../../docs/purchasing/figma/LINKS.md), Rodada 0 decisão 2 e Rodada 1 ajuste 1) |

> **Revisão 1 (2026-12-18) — Fornecedores no menu Estoque (decisão do usuário, ver [Purchasing 01](./SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) Revisão 1):** a rota é `/estoque/fornecedores/novo` (nome `estoque-fornecedor-novo`) e o breadcrumb, "Início › Estoque › Fornecedores › Cadastrar fornecedor". O resto da spec não muda.

> **Revisão 2 (2026-12-18) — rádio nativo, sem `reka-ui` (achado ao escrever o roteiro; segue a regra de lint, sem mudar comportamento nem visual):** o `VendorPrimaryRadio` sobre `RadioGroupRoot`/`RadioGroupItem` violaria o `no-restricted-imports` do `frontend/eslint.config.js` (só `src/shared/components/**` importa `reka-ui`, UI-02 R2). Sem tocar em `shared/` (D2: um `BaseRadio` seria spec da série UI), o rádio usa `<input type="radio">` nativo e o grupo vira `role="radiogroup"`. Os casos de teste do rádio continuam valendo (clicar no rótulo marca e desmarca os outros).

> **Revisão 3 (2026-12-18) — implementação:** (1) `vendorRowSchema` leva o campo `key` (id local da linha), exigido pelo tipo do TanStack Form (`SupplierFormValues`); (2) a lixeira desabilitada usa `aria-disabled` (o `BaseIconButton` não usa o atributo nativo); (3) o cabeçalho "PRINCIPAL" da coluna do rádio aparece só a partir de `md`, como no frame; (4) o asterisco de obrigatório do frame não aparece: o `BaseField` do sistema só marca `required` para leitores de tela; (5) a verificação no navegador usou a API simulada e uma rota de edição provisória só para a verificação (removida); a pilha real fica "não verificada"; (6) arquivo de apoio fora da lista: `features/inventory/route.test.ts` (caso 26).
>
> **Fidelidade — Cadastrar fornecedor** (Figma `2085:1297`, 1280 / 768 / 390 px): voltar, título, cartões de dados e vendedores, linhas com nome, telefone, "Principal / Tornar principal" e lixeira, botão tracejado, aviso azul e barra de ações batem com o frame; breadcrumb "Estoque" (Revisão 1). Em 390 px os campos empilham e a barra de ações põe o primário primeiro, sem rolagem horizontal. Erro `SUPPLIER_ALREADY_EXISTS` verificado no campo Nome; o envio válido mandou telefone só com dígitos e o primeiro vendedor como principal.

---

## 1. Objetivo

A tela **Cadastrar fornecedor** em `/estoque/fornecedores/novo`: dados (nome e descrição) e vendedores (nome, telefone e um principal) num só envio. Insumos e preços entram depois, no Editar (decisão 2 da Rodada 0 do design; o `POST /suppliers` não aceita insumos). Esta spec também cria as duas peças que o Editar reaproveita: os **campos de dados** e o **editor de vendedores**.

## 2. Escopo

**Dentro do escopo**
- Rota `novo`, view, formulário com TanStack Form e zod, envio, erros por campo e na linha do vendedor.
- Editor de vendedores no padrão das "Embalagens de compra" (`ItemPackagesList`): linhas com borda, Nome do vendedor, Telefone, escolha "Principal", lixeira, botão tracejado "Adicionar vendedor" e o contador "N de 10 vendedores".
- Aviso "Insumos e preços" e a saída com confirmação de descarte.
- Depois de salvar, abre o Editar do fornecedor criado, com um aviso.

**Fora do escopo**
- Vincular insumos e preços no cadastro: vão no Editar (Purchasing 04).
- Aviso de "nome semelhante": o design o tirou; o backend recusa só o nome igual (Inventory 52 D4).
- Importação de fornecedores.
- Mudança no backend.

---

## 3. Inventário do Figma

Frame **Fornecedores 02 · Cadastrar fornecedor** (`2085:1297`), 1280 × 1294 px, lido pelo Figma MCP em 2026-12-18.

| Bloco | Frame | Esta spec |
|-------|-------|-----------|
| Breadcrumb | "Início › Compras › Fornecedores › Cadastrar fornecedor" | **Diverge:** "Início › Estoque › Fornecedores › Cadastrar fornecedor" (Revisão 1); `meta.title` "Cadastrar fornecedor" |
| Voltar | Botão secundário com seta "Voltar para Fornecedores" | Igual (`RouterLink custom` + `BaseButton`) |
| Título e subtítulo | "Cadastrar fornecedor" · "Informe os dados do fornecedor e os vendedores. Os insumos e os preços são vinculados depois de salvar." | Igual |
| Cartão "Dados do fornecedor" | Ícone, "Nome e observações para a equipe."; "NOME DO FORNECEDOR \*" com a dica "De 2 a 120 caracteres."; "DESCRIÇÃO (opcional)" com contador "66/500" | Igual (`BaseSectionHeader` com `Truck`; `BaseField`; `BaseTextarea counter`) |
| Cartão "Vendedores" | Ícone, "O vendedor principal aparece na lista de fornecedores."; "VENDEDORES DO FORNECEDOR" e "2 de 10 vendedores" à direita | Igual (`Users`) |
| Linha de vendedor | Borda; "NOME DO VENDEDOR", "TELEFONE", "PRINCIPAL" com rádio ("Principal" marcado, "Tornar principal" desmarcado) e lixeira | Igual |
| Botão tracejado | "+ Adicionar vendedor" | Igual (o padrão de `ItemPackagesList`) |
| Aviso | Caixa azul "Insumos e preços" · "Depois de cadastrar, você vincula os insumos que este fornecedor vende e informa o preço de cada um." | `BaseAlert tone="info"` |
| Barra de ações | Cartão com "Cancelar" (secundário) à esquerda e "Cadastrar fornecedor" (primário, ícone de disquete) à direita | Igual (`Save`) |

**Sobras e diferenças do desenho** (a spec e a UI-01 vencem):

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Dados de exemplo (nomes, telefones, descrição) | Fictícios | Só nos testes e nas stories |
| Rádio "Principal" | Círculo com miolo vermelho | Componente da feature, `VendorPrimaryRadio` (D2): `shared/` não tem `BaseRadio` |
| Rótulos dos campos em caixa alta | "NOME DO FORNECEDOR" | O estilo do `BaseField` do projeto (a mesma aparência já usada nas demais telas) |

**Sem frame (desenho mínimo, a aprovar):** §9.

---

## 4. Estrutura de arquivos

```
frontend/src/features/purchasing/
├── route.ts                                   # ALTERAR — acrescenta 'novo' (§5)
├── constants.ts                               # ALTERAR — ordem dos campos, avisos (§8.1)
├── types.ts                                   # ALTERAR — SupplierFormValues, VendorFormRow, CreateSupplierPayload
├── utils.ts                                   # ALTERAR — newVendorRow, toVendorPayload
├── service.ts                                 # ALTERAR — createSupplier (§8.2)
├── service.test.ts                            # ALTERAR
├── schemas/
│   ├── supplier-form.schema.ts                # CRIAR — formulário, linha de vendedor, erros por linha (§7)
│   └── supplier-form.schema.test.ts           # CRIAR
├── composables/
│   ├── useCreateSupplier.ts                   # CRIAR — envio, erros da API, navegação (§8.3)
│   ├── useCreateSupplier.test.ts              # CRIAR
│   └── useLeaveGuard.ts                       # CRIAR — confirmação de sair com alterações (§8.4)
├── components/
│   ├── SupplierDataFields.vue                 # CRIAR — nome e descrição (§9.1)
│   ├── SupplierVendorsEditor.vue              # CRIAR — linhas, principal, adicionar (§9.2)
│   ├── SupplierVendorsEditor.test.ts          # CRIAR
│   ├── VendorPrimaryRadio.vue                 # CRIAR — o rádio do frame (§9.3)
│   ├── SupplierCreateForm.vue                 # CRIAR — o formulário da tela (§9.4)
│   └── SupplierCreateForm.test.ts             # CRIAR
└── views/
    ├── SupplierCreateView.vue                 # CRIAR (§9.5)
    └── SupplierCreateView.test.ts             # CRIAR
```

Conferido no código (2026-12-18): `AddMemberView`/`AddMemberForm` (Team 05) e `GroupFormView` (stock-count) são os padrões de formulário de página com `onBeforeRouteLeave`; `BaseInput` aceita `mask` (maska) e `PHONE_MASK` está em `@/shared/utils/phone`; `BaseTextarea` tem `counter`; `BaseTooltip` existe. `reka-ui` já é dependência (usado por `BaseSegmentedControl`), mas **só `shared/components/` pode importá-la** (regra de lint `no-restricted-imports`, UI-02 R2; ver a Revisão 2): o rádio desta spec usa `<input type="radio">` nativo.

---

## 5. Rota e navegação

```ts
// inside 'fornecedores' → children, before ':supplierId' (Purchasing 03)
{
  path: 'novo',
  name: SUPPLIER_NEW_ROUTE_NAME,
  component: () => import('./views/SupplierCreateView.vue'),
  meta: { title: 'Cadastrar fornecedor' },
},
```

Papéis: herdados da rota `fornecedores` (admin e estoquista; Purchasing 01 §5). "Cancelar", "Voltar para Fornecedores" e o sucesso usam `router.push` com os nomes de rota da Purchasing 01.

---

## 6. Contrato consumido

| Chamada | Corpo | Resposta | Erros tratados |
|---------|-------|----------|----------------|
| `POST /inventory/suppliers` | `{ name, description?, vendors: [{ name, phone, is_primary }] }` | `201` `SuccessResponse[SupplierOut]` | `SUPPLIER_ALREADY_EXISTS` (409, `field=name`), `VALIDATION_ERROR` (422, campos com caminho: `name`, `description`, `vendors.1.phone`), `FORBIDDEN_ROLE` (403), rede, 5xx |

- `phone` vai só com dígitos (`normalizePhone`); `description` vai só quando preenchida (o backend trata vazio como "não informada").
- Com vendedores e nenhum principal, o backend marca o primeiro; a tela já garante um principal quando há vendedores (D3), então o envio sempre traz um `is_primary: true`.
- Mensagens do backend: "Já existe um fornecedor com este nome." (ativo) e "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro." (inativo); a tela mostra a `message` do servidor no campo.

---

## 7. Schemas (`schemas/supplier-form.schema.ts`)

```ts
import { normalizePhone, isValidPhone } from '@/shared/utils/phone'

export const vendorRowSchema = z.object({
  id: z.string().nullable(), // the vendor id when editing (Purchasing 03); null for a new row
  name: z.string().trim().min(2, 'Informe o nome do vendedor.').max(VENDOR_NAME_MAX, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z.string().refine((value) => isValidPhone(normalizePhone(value)), 'Telefone inválido. Informe DDD e número.'),
  is_primary: z.boolean(),
})

export const supplierFormSchema = z.object({
  name: z.string().trim()
    .min(1, 'Informe o nome do fornecedor.')
    .min(2, 'O nome deve ter de 2 a 120 caracteres.')
    .max(SUPPLIER_NAME_MAX, 'O nome deve ter de 2 a 120 caracteres.'),
  description: z.string().max(SUPPLIER_DESCRIPTION_MAX, 'A descrição pode ter no máximo 500 caracteres.'),
  vendors: z.array(vendorRowSchema).max(VENDORS_PER_SUPPLIER_MAX, 'Cada fornecedor pode ter até 10 vendedores.'),
})
```

- Valores do formulário: `SupplierFormValues = { name: string; description: string; vendors: VendorFormRow[] }`, com `VendorFormRow = { key: string; id: string | null; name: string; phone: string; is_primary: boolean }`. O `key` é um id local (`crypto.randomUUID()`) só para o `v-for`; `phone` guarda o texto mascarado digitado, e o envio usa `normalizePhone`. Tipado com `z.input<typeof supplierFormSchema>` mais o `key`, pois o schema usa `refine`.
- `vendorRowErrors(rows): Array<{ name?: string; phone?: string }>`: roda `vendorRowSchema.safeParse` linha a linha e devolve a primeira mensagem de cada campo. É a função que o editor usa para mostrar erro na linha (D4); o `supplierFormSchema` e ela compartilham o mesmo `vendorRowSchema`.
- `supplierFormDefaults = { name: '', description: '', vendors: [] }`.
- `toCreatePayload(values): CreateSupplierPayload` em `utils.ts`: `name` aparado, `description` só se não vazia, `vendors` com `phone` normalizado. A ordem das linhas é a da tela.
- Sem mensagem de "principal ausente": a tela mantém sempre um principal (D3).

---

## 8. Dados

### 8.1. `constants.ts` (acréscimos)

```ts
export const SUPPLIER_FORM_FIELD_ORDER = ['name', 'description', 'vendors'] as const // screen order, to focus the first error
export const SUPPLIER_CREATED_NOTICE = 'Fornecedor cadastrado. Agora vincule os insumos e informe o preço de cada um.'
```

### 8.2. `service.ts`

```ts
async createSupplier(payload: CreateSupplierPayload): Promise<Supplier> {
  const { data } = await http.post<unknown>('/inventory/suppliers', payload)
  return supplierEnvelope.parse(data).data // successEnvelope(supplierSchema)
}
```

### 8.3. `composables/useCreateSupplier.ts`

Orquestra o caso de uso (regra §2: a view e o componente não chamam o service):

- `useMutation` com `supplierService.createSupplier(toCreatePayload(values))`; `onSuccess` invalida `purchasingKeys.all`.
- `submit(values): Promise<SupplierFeedback | null>`: devolve `null` no sucesso (e navega) ou o feedback do erro, como `AddMemberFeedback` do Team 05: `{ alert: string | null, fields: Record<string, string>, focus: string | null }`.
- No sucesso: `router.push({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId }, state: { created: true } })`. O Editar lê `history.state.created` e mostra `SUPPLIER_CREATED_NOTICE` (Purchasing 03 §9.6).
- Erros, **sempre pelo `code`** (`api-contract.md` §5.4):

| `code` | O que a tela faz |
|--------|------------------|
| `SUPPLIER_ALREADY_EXISTS` | `fields.name` = `message` do servidor; foco no nome |
| `VALIDATION_ERROR` | Cada `error.fields` é traduzido por `toFormField`: `name`→`name`, `description`→`description`, `vendors.{i}.name`→`vendors[{i}].name`, `vendors.{i}.phone`→`vendors[{i}].phone`, `vendors`→ alerta no topo do cartão de vendedores. Foco no primeiro, na ordem da tela |
| `FORBIDDEN_ROLE` | `alert` com a mensagem do servidor |
| Qualquer outro, rede (`NETWORK_ERROR`), 5xx | `alert` com a mensagem do `ApiError` |

`toFormField(apiField): string | null` (puro, em `utils.ts`; reaproveitado na 03).

### 8.4. `composables/useLeaveGuard.ts`

`useLeaveGuard(isDirty: () => boolean)` → `{ confirmOpen, stay(), leave(), allowNextLeave() }`. Usa `onBeforeRouteLeave`: se `allowed` ou não está sujo, deixa; senão guarda `pendingRoute = to.fullPath`, abre a confirmação e cancela a navegação. `leave()` marca `allowed`, fecha e faz `router.push(pendingRoute)`; `stay()` só fecha. `allowNextLeave()` é chamado antes do `router.push` do sucesso. Mesmo desenho de `GroupFormView` (stock-count, "leaving with changes"); a 03 reaproveita.

Fecha também o fechamento da aba: `beforeunload` com `event.preventDefault()` enquanto sujo (o aviso do navegador é o dele, sem texto nosso).

---

## 9. Componentes

### 9.1. `SupplierDataFields.vue`

Props: `nameError?`, `descriptionError?`, `disabled?`, `idPrefix`. Os valores vêm por `v-model:name` e `v-model:description` (o formulário pai usa `form.Field`). Mostra:
- `BaseField` "Nome do fornecedor" `required` com `BaseInput` (`name="name"`, `maxlength` 120, `autocomplete="off"`, placeholder "Ex.: Distribuidora Alvorada") e, abaixo, a dica "De 2 a 120 caracteres." (`aria-describedby`); com erro, a mensagem substitui a dica.
- `BaseField` "Descrição" (rótulo com "(opcional)") com `BaseTextarea` (`rows` 3, `maxlength` 500, `counter`, placeholder "Ex.: Entregas às terças e sextas pela manhã.").
- Slot `#extra`, depois da descrição: a 03 coloca a "Situação" ali.

### 9.2. `SupplierVendorsEditor.vue`

Props: `vendors: VendorFormRow[]` (`v-model:vendors`), `errors: VendorRowErrors` (do servidor, por linha), `showErrors: boolean` (o formulário já tentou enviar), `disabled?`. Emite `update:vendors`.

- Cabeçalho da lista: rótulo "Vendedores do fornecedor" e, à direita, "N de 10 vendedores" (`aria-live="polite"`).
- Cada vendedor é um `<li>` com borda e raio (`rounded-xl border border-border bg-surface p-4`, como `ItemPackagesList`), com `data-part="vendor-line"`:
  - "Nome do vendedor" (`BaseInput`, `maxlength` 150, placeholder "Ex.: Mariana Souza"), `aria-label` "Nome do vendedor {n}";
  - "Telefone" (`BaseInput` com `:mask="PHONE_MASK"`, `inputmode="tel"`, placeholder "(11) 91234-5678"), `aria-label` "Telefone do vendedor {n}";
  - "Principal": `VendorPrimaryRadio` (rótulo "Principal" quando marcado; "Tornar principal" quando não);
  - lixeira (`BaseIconButton`, `Trash2`, rótulo "Remover vendedor {nome ou n}").
- Erro por campo: a mensagem do `vendorRowErrors` aparece sob o campo depois de **sair do campo** (`blur` local) ou quando `showErrors`; o erro do servidor (`errors[i].name|phone`) vale até o usuário editar aquele campo.
- **Adicionar vendedor:** botão tracejado (mesmo markup de `ItemPackagesList`), ícone `Plus`. Acrescenta uma linha vazia, com `is_primary: true` se for a primeira (D3), e leva o foco ao "Nome do vendedor" dela. Desabilitado com 10 vendedores; nesse caso aparece, abaixo, "Limite de 10 vendedores atingido."
- **Principal:** os rádios formam um grupo (`<ul role="radiogroup" aria-label="Vendedor principal">`, todos com o mesmo `name`); marcar um desmarca os outros. Sempre há exatamente um principal enquanto houver vendedores.
- **Remover:** tira a linha e devolve o foco ao botão "Adicionar vendedor". A lixeira do **principal** fica desabilitada quando há mais de um vendedor, com a dica "Escolha outro vendedor principal antes de remover este." (`BaseTooltip` sobre um `span` que envolve o botão desabilitado). Com um vendedor só, a lixeira funciona e o fornecedor fica sem vendedores (D3).
- Sem vendedores: texto "Nenhum vendedor cadastrado." em `text-text-muted` e o botão tracejado.
- Celular: os campos empilham (nome, telefone, principal e lixeira em linha), sem rolagem horizontal.

### 9.3. `VendorPrimaryRadio.vue`

`<input type="radio">` nativo (classe `sr-only peer`) dentro de um `<label>`, com um círculo desenhado ao lado e o visual do frame (círculo com borda; marcado: borda e miolo `primary`, via `peer-checked:`). Props: `name`, `checked`, `label`; emite `select` no `change`. As setas do teclado entre rádios de mesmo `name` são do navegador. O foco fica no input oculto e o anel aparece no círculo (`peer-focus-visible:ring-4 ring-focus-ring`) ("Principal" ou "Tornar principal"). Só tokens de `style.css` (D2).

### 9.4. `SupplierCreateForm.vue`

`useForm` (TanStack Vue Form) com `defaultValues: supplierFormDefaults` e `validators: { onChange: supplierFormSchema, onSubmit: supplierFormSchema }` (regra §4: nunca `onBlur` no formulário). `<form novalidate>` com:

1. `BaseAlert tone="danger" live` com o `alert` do feedback (erro geral);
2. Cartão "Dados do fornecedor" (`BaseSectionHeader` `Truck`, "Nome e observações para a equipe.") com `SupplierDataFields`;
3. Cartão "Vendedores" (`BaseSectionHeader` `Users`, "O vendedor principal aparece na lista de fornecedores.") com `SupplierVendorsEditor`;
4. `BaseAlert tone="info" title="Insumos e preços"`: "Depois de cadastrar, você vincula os insumos que este fornecedor vende e informa o preço de cada um.";
5. Barra de ações: "Cancelar" (secundário) e "Cadastrar fornecedor" (primário, `Save`, `loading` durante o envio). No celular os dois ocupam a largura toda, o primário primeiro.

Mensagem do campo (nome e descrição): o erro do servidor vence enquanto o campo não é editado; o do cliente só aparece com `meta.isBlurred` ou depois de uma tentativa de envio (regra §4). `onSubmitInvalid` leva o foco ao primeiro campo inválido, na ordem `SUPPLIER_FORM_FIELD_ORDER`. O envio é bloqueado enquanto `isPending`.

Estado sujo (para o guarda): valores diferentes de `supplierFormDefaults` pela comparação dos valores **normalizados** (nome e descrição aparados, vendedores sem o `key`), não pelo `isDirty` da biblioteca (D5).

### 9.5. `SupplierCreateView.vue`

`<section aria-labelledby="supplier-create-title" class="mx-auto flex max-w-4xl flex-col gap-6">`: botão "Voltar para Fornecedores", `h1` "Cadastrar fornecedor", subtítulo e `SupplierCreateForm`. Usa `useCreateSupplier` e `useLeaveGuard`; "Cancelar" e "Voltar" passam pelo guarda. Diálogo de saída (`BaseConfirmDialog`, `tone="neutral"`): título "Descartar o cadastro?", texto "Você preencheu dados deste fornecedor. Se sair agora, eles serão perdidos.", confirmar "Descartar", cancelar "Continuar editando".

---

## 10. Ações e erros

| Situação | `code` | Tela |
|----------|--------|------|
| Nome já existe (ativo ou inativo) | `SUPPLIER_ALREADY_EXISTS` | Mensagem do servidor no campo Nome, foco nele |
| Nome curto, telefone inválido, descrição longa, 11 vendedores | `VALIDATION_ERROR` | No campo ou na linha do vendedor (`vendors.{i}.phone`); o que o cliente já recusa nem chega à API |
| Vários vendedores marcados como principal ou limite (não acontece pela tela) | `VALIDATION_ERROR` com `field=vendors` | Alerta no topo do cartão de vendedores com a mensagem do servidor |
| Papel mudou com a tela aberta | `FORBIDDEN_ROLE` | Alerta geral com a mensagem do servidor |
| Sem conexão ou 5xx | `NETWORK_ERROR`, `INTERNAL_ERROR` | Alerta geral; os dados digitados ficam |
| Sucesso | — | Abre o Editar do fornecedor criado, com o aviso `SUPPLIER_CREATED_NOTICE` |
| Saída com dados preenchidos | — | Confirmação "Descartar o cadastro?" (§9.5) |

Estados sem frame desta tela (desenho mínimo, a aprovar): fornecedor sem vendedores (permitido, lista vazia com o texto do §9.2), limite de 10 (botão desabilitado e texto), remover o principal (lixeira desabilitada com dica), envio em andamento (botão com `loading`, campos desabilitados), falha ao enviar (alerta geral).

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Depois do cadastro, abre o **Editar** do fornecedor, com aviso, em vez de voltar para a lista | O próprio frame manda "vincular os insumos depois de salvar"; levar ao Editar encurta o caminho (a lista continua a um clique) |
| D2 | O rádio "Principal" é um componente da feature (`VendorPrimaryRadio`), sobre `<input type="radio">` nativo (Revisão 2) | `shared/` não tem `BaseRadio`; criar um é spec da série UI e esta é a única tela que usa. Se outra tela precisar, sobe para `shared/` |
| D3 | Sempre um principal quando há vendedores: o primeiro vira principal; a lixeira do principal fica desabilitada enquanto houver outros; com um vendedor só, pode remover e ficar sem | A Revisão 1 da Inventory 52 tirou `VENDOR_IS_PRIMARY`: o principal é regra do corpo; a tela evita o estado inválido (LINKS: "escolher outro antes") |
| D4 | Os erros de linha vêm de `vendorRowErrors`, que roda o mesmo `vendorRowSchema` do formulário | O erro de um campo de uma lista dinâmica não depende de como a biblioteca distribui erros por caminho |
| D5 | "Sujo" por comparação dos valores normalizados com os iniciais | Desfazer a edição volta a "limpo" e o resultado não depende do `isDirty` da biblioteca |
| D6 | Telefone mascarado na tela e só dígitos na API | `PHONE_MASK` e `normalizePhone` já existem; o backend guarda dígitos (Inventory 52 §6.1) |
| D7 | O guarda de saída é um composable (`useLeaveGuard`) reaproveitado pela 03 | Um caso de uso por arquivo (regra §4); o `GroupFormView` repete o código |

## 12. Ajustes em outras specs e docs (ao concluir)

- `docs/purchasing/CHANGELOG.md`; `SUMMARY.md` ao fim da série.
- `frontend/src/features/purchasing/README.md`: `components/`, `composables/`, `schemas/` (primeiro nível).
- Nota em `docs/purchasing/figma/LINKS.md`: o `node-id` do frame 02 fica citado nesta spec.

---

## 13. Critérios de aceite

- [x] `/estoque/fornecedores/novo` mostra o frame 02: voltar, título, cartões de dados e vendedores, aviso e barra de ações.
- [x] Nome obrigatório de 2 a 120 caracteres; descrição opcional com contador `N/500`.
- [x] Vendedor: nome de 2 a 150, telefone brasileiro com máscara; erro "Telefone inválido. Informe DDD e número." na linha; só um principal; o primeiro vendedor já nasce principal.
- [x] Máximo de 10 vendedores: botão desabilitado e "Limite de 10 vendedores atingido."
- [x] Cadastrar envia só dígitos no telefone e abre o Editar do novo fornecedor com o aviso.
- [x] `SUPPLIER_ALREADY_EXISTS` aparece no campo Nome, com a mensagem de ativo ou inativo.
- [x] Sair com dados preenchidos pede confirmação; sair vazio e o sucesso não pedem.
- [x] Tablet e celular sem rolagem horizontal (390 px).
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint` e `python3 .agent/tools/check_harness.py` passam.
- [x] Verificação visual contra o frame `2085:1297` em 1280, 768 e 390 px (skill `verify`; API simulada se o backend ainda não existir, e "não verificado" para a pilha real).

## 14. Casos de teste

**`schemas/supplier-form.schema.test.ts`**
1. Nome vazio → "Informe o nome do fornecedor."; 1 caractere → "O nome deve ter de 2 a 120 caracteres."; 121 → a mesma; espaços nas pontas são aparados.
2. Descrição de 501 caracteres → erro; vazia é válida.
3. Vendedor sem nome → "Informe o nome do vendedor."; telefone `(11) 1234` → "Telefone inválido. Informe DDD e número."; `(11) 91234-5678` e `(85) 3412-5678` válidos.
4. Mais de 10 vendedores → erro em `vendors`.
5. `vendorRowErrors` devolve a primeira mensagem de cada campo, por linha.
6. `toCreatePayload`: telefone só com dígitos, `description` omitida quando vazia, nome aparado.

**`composables/useCreateSupplier.test.ts`**
7. Sucesso: chama o service com o payload, invalida `purchasingKeys.all` e navega para o Editar com `state.created`.
8. `SUPPLIER_ALREADY_EXISTS` → `fields.name` com a mensagem do servidor e `focus: 'name'`.
9. `VALIDATION_ERROR` com `vendors.1.phone` → `fields['vendors[1].phone']`.
10. `FORBIDDEN_ROLE` e erro de rede → `alert`.
11. `toFormField`: `vendors.0.name`, `description`, campo desconhecido → `null`.

**`components/SupplierVendorsEditor.test.ts`**
12. Sem vendedores: "Nenhum vendedor cadastrado." e o botão tracejado.
13. Adicionar o primeiro vendedor o marca como principal; o segundo não.
14. Marcar "Tornar principal" em outra linha troca o principal.
15. A lixeira do principal fica desabilitada com 2 ou mais vendedores; com 1 funciona.
16. Remover uma linha mantém um principal.
17. Com 10 vendedores o botão fica desabilitado e o texto do limite aparece; o contador diz "10 de 10 vendedores".
18. Erro de telefone só aparece depois do `blur` ou com `showErrors`; o erro do servidor some ao editar o campo.

**`components/SupplierCreateForm.test.ts`**
19. Enviar vazio mostra o erro do nome, leva o foco a ele e não chama `submit`.
20. Enviar válido chama `submit` com os valores; o botão fica `loading` e desabilitado enquanto `isPending`.
21. O contador da descrição mostra `N/500`.
22. O alerta geral aparece com o `alert` do feedback; o erro do campo do servidor some ao editar.

**`views/SupplierCreateView.test.ts`**
23. "Voltar para Fornecedores" e "Cancelar" vão à lista quando o formulário está vazio.
24. Com dados, "Cancelar" abre "Descartar o cadastro?"; "Continuar editando" fica; "Descartar" sai.
25. Sucesso não abre a confirmação de saída.
26. Cozinheiro cai em `forbidden` (guarda de rota da Purchasing 01).
